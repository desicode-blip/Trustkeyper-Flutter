import 'direct_rent.dart';

/// One month can have several receivers (owners, and TrustKeyper for its own
/// part). The tenant sees one total and pays the parts one after the other.
enum RentPartState { sent, confirmed, problem, started, now, later, notReady }

class RentPart {
  const RentPart(this.invoice, this.paise, this.state);
  final RentData invoice;
  final int paise;
  final RentPartState state;

  bool get done =>
      state == RentPartState.sent ||
      state == RentPartState.confirmed ||
      state == RentPartState.problem;
}

class RentPlan {
  RentPlan._(this.parts, this.total);

  /// [limit] is the usual UPI limit for one day and [usedToday] what already
  /// went out today. A part that does not fit waits for tomorrow. It is only a
  /// suggestion, so [everythingNow] ignores the days.
  factory RentPlan.of(
    List<RentData> invoices, {
    int limit = 0,
    int usedToday = 0,
    bool everythingNow = false,
  }) {
    final rows = [...invoices]
      ..sort((a, b) {
        final kind = (_isFee(a) ? 1 : 0) - (_isFee(b) ? 1 : 0);
        return kind != 0 ? kind : a.text('id').compareTo(b.text('id'));
      });
    final done = <RentPart>[], open = <RentPart>[], later = <RentPart>[];
    final blocked = <RentPart>[];
    final room = <int>[limit > usedToday ? limit - usedToday : 0];
    for (final row in rows) {
      for (final attempt in row.rows('attempts').reversed) {
        final paise = attempt.amount('amountPaise');
        switch (attempt.text('state')) {
          case 'awaiting':
            done.add(RentPart(row, paise, RentPartState.sent));
          case 'confirmed':
            done.add(
              RentPart(
                row,
                attempt.amount('receivedPaise'),
                RentPartState.confirmed,
              ),
            );
          case 'disputed':
            done.add(RentPart(row, paise, RentPartState.problem));
          case 'initiated':
            open.insert(0, RentPart(row, paise, RentPartState.started));
        }
      }
      var left = rentToAsk(row);
      final bank = row.child('payTo').text('type') == 'bank';
      while (left > 0) {
        final piece = bank || limit <= 0 || left <= limit ? left : limit;
        left -= piece;
        if (!row.flag('payeeReady')) {
          blocked.add(RentPart(row, piece, RentPartState.notReady));
          continue;
        }
        var day = 0;
        if (!bank && limit > 0) {
          while (room[day] < piece) {
            if (++day == room.length) room.add(limit);
          }
          room[day] -= piece;
        }
        if (day == 0 || everythingNow) {
          open.add(RentPart(row, piece, RentPartState.now));
        } else {
          later.add(RentPart(row, piece, RentPartState.later));
        }
      }
    }
    return RentPlan._(
      [...done, ...open, ...later, ...blocked],
      rows.fold(0, (sum, row) => sum + row.amount('amountPaise')),
    );
  }

  final List<RentPart> parts;
  final int total;

  int get sent => parts.where((part) => part.done).length;

  /// The payment to do now, or -1.
  int get next => parts.indexWhere(
    (part) =>
        part.state == RentPartState.started || part.state == RentPartState.now,
  );
  int paise(RentPartState state) => parts
      .where((part) => part.state == state)
      .fold(0, (sum, part) => sum + part.paise);
}

bool _isFee(RentData row) => row.text('kind') == 'fee';

/// Not paid, not on its way and not started.
int rentToAsk(RentData invoice) {
  final started = invoice
      .rows('attempts')
      .where((row) => row.text('state') == 'initiated')
      .fold(0, (sum, row) => sum + row.amount('amountPaise'));
  final left =
      invoice.amount('amountPaise') -
      invoice.amount('confirmedPaise') -
      invoice.amount('awaitingPaise') -
      invoice.amount('disputedPaise') -
      started;
  return left > 0 ? left : 0;
}

/// What this person's UPI apps sent today, in India's day.
int rentUsedToday(Iterable<RentData> invoices, int nowMs) {
  int day(int ms) => (ms + 19800000) ~/ 86400000;
  final now = nowMs > 0 ? nowMs : DateTime.now().millisecondsSinceEpoch;
  return [
    for (final invoice in invoices)
      if (invoice.text('role') == 'tenant')
        for (final row in invoice.rows('attempts'))
          if (row.text('method') != 'bank' &&
              const [
                'initiated',
                'awaiting',
                'confirmed',
                'disputed',
              ].contains(row.text('state')) &&
              day(row.amount('createdAtMs')) == day(now))
            row.amount('amountPaise'),
  ].fold(0, (sum, paise) => sum + paise);
}

/// The tenant's rent, one row for each house and month.
List<RentData> rentMonths(Iterable<RentData> invoices) {
  final groups = <String, List<RentData>>{};
  for (final row in invoices) {
    groups
        .putIfAbsent('${row.text('leaseId')} ${row.text('month')}', () => [])
        .add(row);
  }
  return [for (final group in groups.values) _together(group)];
}

RentData _together(List<RentData> rows) {
  if (rows.length == 1) return rows.single;
  int sum(String key) => rows.fold(0, (sum, row) => sum + row.amount(key));
  bool every(String state) => rows.every((row) => row.text('state') == state);
  final left = rows.fold(0, (sum, row) => sum + rentToAsk(row));
  final attempts = [
    for (final row in rows)
      for (final attempt in row.rows('attempts')) attempt.data,
  ]..sort((a, b) => (b['createdAtMs'] as num? ?? 0).compareTo(a['createdAtMs'] as num? ?? 0));
  final started = rows.any((row) => row.text('state') == 'payment_initiated' ||
      row.rows('attempts').any((a) => a.text('state') == 'initiated'));
  final held =
      sum('confirmedPaise') + sum('awaitingPaise') + sum('disputedPaise');
  return RentData({
    ...rows.first.data,
    'together': rows.length,
    'amountPaise': sum('amountPaise'),
    'confirmedPaise': sum('confirmedPaise'),
    'awaitingPaise': sum('awaitingPaise'),
    'disputedPaise': sum('disputedPaise'),
    'leftPaise': left,
    'attempts': attempts,
    'payTo': const <String, dynamic>{},
    'lastResult': '',
    'overdue': rows.any((row) => row.flag('overdue')),
    'payeeReady': rows.any(
      (row) => row.text('state') != 'paid' && row.flag('payeeReady'),
    ),
    'verification':
        rows.any((row) => row.text('verification') == 'owner_told_office')
        ? 'owner_told_office'
        : 'everyone_confirmed',
    'state': every('paid')
        ? 'paid'
        : sum('disputedPaise') > 0
        ? 'disputed'
        : started
        ? 'payment_initiated'
        : left == 0
        ? 'awaiting_confirmation'
        : held > 0
        ? 'partly_paid'
        : 'due',
  });
}
