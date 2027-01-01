import 'tk2_manage.dart';
import 'tk2_store.dart';

// Plan (the bottom bar tab that used to be Visits): one calendar of
// everything the broker has to do. Most of it is made by the app from what
// he already entered (visits booked, managed houses' rent days, inspections,
// agreement ends, TDS quarters); he can add his own tasks too.
//
// Plain data, so the rules can be tested without screens.

/// A task the broker added himself.
class Tk2PlanTask {
  const Tk2PlanTask({
    required this.id,
    required this.title,
    required this.day,
    this.time = '',
    this.note = '',
    this.managedId = '',
    this.done = false,
    this.createdAt = 0,
  });
  final String id;
  final String title;

  /// yyyy-MM-dd
  final String day;

  /// "HH:mm" or '' (any time that day).
  final String time;
  final String note;

  /// The managed house it is about ('' = none).
  final String managedId;
  final bool done;
  final int createdAt;

  DateTime get date => tk2ParseDay(day) ?? DateTime.fromMillisecondsSinceEpoch(createdAt);

  /// Day and time (start of day when no time).
  DateTime get at {
    final d = date;
    final p = time.split(':');
    if (p.length != 2) return d;
    return DateTime(d.year, d.month, d.day, int.tryParse(p[0]) ?? 0, int.tryParse(p[1]) ?? 0);
  }

  Tk2PlanTask copyWith({String? title, String? day, String? time, String? note, String? managedId, bool? done}) => Tk2PlanTask(
    id: id,
    title: title ?? this.title,
    day: day ?? this.day,
    time: time ?? this.time,
    note: note ?? this.note,
    managedId: managedId ?? this.managedId,
    done: done ?? this.done,
    createdAt: createdAt,
  );

  Map<String, Object?> toJson() => {
    'id': id,
    'title': title,
    'day': day,
    if (time.isNotEmpty) 'time': time,
    if (note.isNotEmpty) 'note': note,
    if (managedId.isNotEmpty) 'managedId': managedId,
    'done': done,
    'createdAt': createdAt,
  };

  factory Tk2PlanTask.fromJson(Map<String, dynamic> j) => Tk2PlanTask(
    id: j['id'] as String? ?? '',
    title: j['title'] as String? ?? '',
    day: j['day'] as String? ?? '',
    time: j['time'] as String? ?? '',
    note: j['note'] as String? ?? '',
    managedId: j['managedId'] as String? ?? '',
    done: j['done'] as bool? ?? false,
    createdAt: (j['createdAt'] as num?)?.toInt() ?? 0,
  );
}

/// Profile → Notifications: what pings the broker's phone. All on unless
/// turned off.
class Tk2Notify {
  const Tk2Notify({this.off = const {}, this.hour = 9});

  final Set<String> off;

  /// Morning ping with the day's work, at this hour.
  final int hour;

  static const today = 'today';
  static const visits = 'visits';
  static const owners = 'owners';
  static const tasks = 'tasks';
  static const rent = 'rent';
  static const inspection = 'inspection';
  static const renewal = 'renewal';
  static const tds = 'tds';
  static const repairs = 'repairs';
  static const tenants = 'tenants';

  /// (kind, title, what pings)
  static const kinds = [
    (today, "Today's work every morning", 'A daily reminder to review your Plan'),
    (visits, 'Visits', 'New bookings, customer cancellations and an hour before a visit'),
    (owners, 'House details from owners', 'When an owner fills in the house from your link'),
    (tasks, 'My tasks', 'At the time you set on a task you added'),
    (rent, 'Rent and owner payments', 'When rent or your fee is not marked paid after the due day'),
    (inspection, 'Inspections', 'On the day a house inspection is due'),
    (renewal, 'Agreement renewals', 'When an agreement is about to end'),
    (tds, 'TDS certificates', 'Each quarter, for tenants who cut TDS'),
    (repairs, 'Repairs', 'When a repair needs you'),
    (tenants, 'Tenant call-backs', 'On the day you set to call a tenant back'),
  ];

  static const hours = [7, 8, 9, 10, 11];

  bool isOn(String kind) => !off.contains(kind);

  Tk2Notify turn(String kind, bool on) => Tk2Notify(off: on ? ({...off}..remove(kind)) : {...off, kind}, hour: hour);

  Tk2Notify withHour(int h) => Tk2Notify(off: off, hour: h);

  Map<String, Object?> toJson() => {'off': (off.toList()..sort()), 'hour': hour};

  factory Tk2Notify.fromJson(Map<String, dynamic> j) =>
      Tk2Notify(off: {for (final k in (j['off'] as List? ?? const [])) '$k'}, hour: ((j['hour'] as num?)?.toInt() ?? 9).clamp(5, 12));
}

/// One thing on the calendar.
class Tk2PlanItem {
  const Tk2PlanItem({
    required this.day,
    required this.kind,
    required this.title,
    this.detail = '',
    this.time,
    this.managedId = '',
    this.visitId = '',
    this.taskId = '',
    this.done = false,
  });

  /// Midnight of the day it is on.
  final DateTime day;

  /// visit · task · rent · fee · inspection · renewal · agreementEnd · tds
  final String kind;
  final String title;
  final String detail;

  /// Set when it has a time of day.
  final DateTime? time;
  final String managedId;
  final String visitId;
  final String taskId;
  final bool done;

  static String label(String kind) => switch (kind) {
    'visit' => 'Visit',
    'task' => 'My task',
    'rent' => 'Rent',
    'fee' => 'Owner payment',
    'inspection' => 'Inspection',
    'renewal' || 'agreementEnd' => 'Renewal',
    'tds' => 'TDS',
    _ => 'Task',
  };
}

DateTime _day(DateTime d) => DateTime(d.year, d.month, d.day);

/// Everything on the calendar from [from] to [to] (both days included),
/// sorted by day then time. Follows Profile → Reminders: a kind turned off
/// there is not on the calendar either.
List<Tk2PlanItem> tk2PlanItems(Tk2Store store, DateTime from, DateTime to, {DateTime? now}) {
  final start = _day(from), end = _day(to);
  bool inRange(DateTime d) => !_day(d).isBefore(start) && !_day(d).isAfter(end);
  final today = _day(now ?? DateTime.now());
  final r = store.reminders;
  final out = <Tk2PlanItem>[];

  for (final v in store.visits) {
    final at = DateTime.fromMillisecondsSinceEpoch(v.at);
    if (!inRange(at)) continue;
    final home = store.listing(v.listingId)?.publicTitle ?? '';
    final who = v.customerName.isEmpty ? v.customerPhone : v.customerName;
    out.add(
      Tk2PlanItem(day: _day(at), time: at, kind: 'visit', title: 'Visit · $who', detail: home, visitId: v.id, done: !store.upcoming.any((u) => u.id == v.id)),
    );
  }

  for (final t in store.planTasks) {
    if (!inRange(t.date)) continue;
    final house = store.managedHouse(t.managedId)?.title ?? '';
    out.add(
      Tk2PlanItem(
        day: _day(t.date),
        time: t.time.isEmpty ? null : t.at,
        kind: 'task',
        title: t.title,
        detail: [if (house.isNotEmpty) house, if (t.note.isNotEmpty) t.note].join(' · '),
        taskId: t.id,
        managedId: t.managedId,
        done: t.done,
      ),
    );
  }

  for (final m in store.managed) {
    final home = m.title.trim().isEmpty ? 'Managed house' : m.title.trim();
    final first = tk2MonthStart(m.firstMonth);
    final agreementEnd = m.endDate;
    // Monthly: rent from the tenant and the fee from the owner, on the rent day.
    for (var month = DateTime(start.year, start.month); !month.isAfter(end); month = DateTime(month.year, month.month + 1)) {
      if (month.isBefore(first)) continue;
      if (agreementEnd != null && month.isAfter(agreementEnd)) continue;
      final last = DateTime(month.year, month.month + 1, 0).day;
      final day = DateTime(month.year, month.month, m.rentDay.clamp(1, last));
      if (!inRange(day)) continue;
      final key = tk2MonthKey(month);
      if (r.isOn(Tk2Reminders.rent) && m.hasTenant && m.rent > 0) {
        out.add(
          Tk2PlanItem(
            day: day,
            kind: 'rent',
            title: 'Collect rent · ${Tk2Store.money(m.rent)}',
            detail: '${m.tenantLabel} · $home',
            managedId: m.id,
            done: m.paidFor(key, Tk2Paid.rent) != null,
          ),
        );
      }
      if (r.isOn(Tk2Reminders.ownerFee) && m.fee > 0) {
        out.add(
          Tk2PlanItem(
            day: day,
            kind: 'fee',
            title: 'Your fee · ${Tk2Store.money(m.fee)}',
            detail: '${m.ownerLabel} · $home',
            managedId: m.id,
            done: m.paidFor(key, Tk2Paid.fee) != null,
          ),
        );
      }
    }

    // Inspections: done ones from the work log, then the next ones from the
    // last one at the house's chosen gap.
    if (r.isOn(Tk2Reminders.checkup)) {
      for (final w in m.work) {
        if (w.kind != 'checkup') continue;
        final at = DateTime.fromMillisecondsSinceEpoch(w.at);
        if (inRange(at)) out.add(Tk2PlanItem(day: _day(at), kind: 'inspection', title: 'Inspection done', detail: home, managedId: m.id, done: true));
      }
      Tk2PlanItem item(DateTime d, {bool late = false}) => Tk2PlanItem(
        day: d,
        kind: 'inspection',
        title: late ? 'Inspection overdue' : 'Inspect the house',
        detail: m.reportToOwner ? '$home · send the report to the owner' : home,
        managedId: m.id,
      );
      var next = Tk2Inspect.next(_day(DateTime.fromMillisecondsSinceEpoch(m.lastCheckup)), m.inspectEvery);
      var guard = 0;
      if (next != null && next.isBefore(today)) {
        // Due and not done: it stays on today until it is marked done.
        if (inRange(today)) out.add(item(today, late: true));
        while (next != null && !next.isAfter(today) && guard++ < 600) {
          next = Tk2Inspect.next(next, m.inspectEvery);
        }
      }
      while (next != null && !next.isAfter(end) && guard++ < 600) {
        if (inRange(next)) out.add(item(next));
        next = Tk2Inspect.next(next, m.inspectEvery);
      }
    }

    if (r.isOn(Tk2Reminders.renewal) && agreementEnd != null && m.hasTenant) {
      final talk = _day(agreementEnd.subtract(Duration(days: r.renewDays)));
      if (inRange(talk)) {
        out.add(
          Tk2PlanItem(day: talk, kind: 'renewal', title: 'Talk about renewal', detail: '$home · agreement ends ${tk2LongDay(agreementEnd)}', managedId: m.id),
        );
      }
      if (inRange(agreementEnd)) {
        out.add(Tk2PlanItem(day: _day(agreementEnd), kind: 'agreementEnd', title: 'Rent agreement ends', detail: home, managedId: m.id));
      }
    }

    if (r.isOn(Tk2Reminders.tds) && m.tds && m.hasTenant) {
      for (final d in tk2TdsDates(start, end)) {
        final got = m.work.any((w) => w.kind == 'tds' && w.at >= d.millisecondsSinceEpoch);
        out.add(
          Tk2PlanItem(day: d, kind: 'tds', title: 'Collect TDS certificate', detail: '${m.tenantLabel} · $home · Form 16A or 16C', managedId: m.id, done: got),
        );
      }
    }
  }

  out.sort((a, b) {
    final c = a.day.compareTo(b.day);
    if (c != 0) return c;
    if (a.time == null && b.time == null) return 0;
    if (a.time == null) return 1;
    if (b.time == null) return -1;
    return a.time!.compareTo(b.time!);
  });
  return out;
}

/// Search the calendar a year back and a year ahead.
List<Tk2PlanItem> tk2PlanSearch(Tk2Store store, String query, {DateTime? now}) {
  final q = query.trim().toLowerCase();
  if (q.isEmpty) return const [];
  final n = now ?? DateTime.now();
  final words = q.split(RegExp(r'\s+'));
  return [
    for (final i in tk2PlanItems(store, DateTime(n.year - 1, n.month, n.day), DateTime(n.year + 1, n.month, n.day), now: n))
      if (words.every((w) => '${i.title} ${i.detail} ${Tk2PlanItem.label(i.kind)}'.toLowerCase().contains(w))) i,
  ];
}

/// The broker's own tasks for Today's work: due today, or earlier and not done.
List<Tk2PlanTask> tk2PlanTasksDue(Tk2Store store, DateTime now) {
  final end = DateTime(now.year, now.month, now.day + 1);
  return [
    for (final t in store.planTasks)
      if (!t.done && t.date.isBefore(end)) t,
  ]..sort((a, b) => a.at.compareTo(b.at));
}
