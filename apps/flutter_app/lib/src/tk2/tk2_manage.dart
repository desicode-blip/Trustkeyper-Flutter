import 'tk2_store.dart';

// Property management in TrustKeeper 2: houses whose owner signed the broker
// (TrustKeyper) as property manager ("My Properties"), the rent and fee each
// month, repairs, agreement renewals and the work log. Plus the broker's
// reminder settings (Profile → Reminders), which turn all of this into tasks
// in Today's work.
//
// Everything here is plain data so the rules can be tested without screens.
// It is kept on the phone and, with the server on, in tk2Brokers/{uid}.

/// "2026-12" for December 2026.
String tk2MonthKey(DateTime d) => '${d.year}-${d.month.toString().padLeft(2, '0')}';

/// "2026-12" → December 2026 (1st).
DateTime tk2MonthStart(String key) {
  final p = key.split('-');
  return DateTime(int.tryParse(p.first) ?? 2000, p.length > 1 ? int.tryParse(p[1]) ?? 1 : 1);
}

const _monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

/// "December" or "Dec".
String tk2MonthName(String key, {bool short = false}) {
  final m = _monthNames[tk2MonthStart(key).month - 1];
  return short ? m.substring(0, 3) : m;
}

/// "1st", "2nd", "5th".
String tk2Ordinal(int n) {
  if (n % 100 >= 11 && n % 100 <= 13) return '${n}th';
  return switch (n % 10) {
    1 => '${n}st',
    2 => '${n}nd',
    3 => '${n}rd',
    _ => '${n}th',
  };
}

/// "yyyy-MM-dd" → date, or null.
DateTime? tk2ParseDay(String iso) => iso.trim().isEmpty ? null : DateTime.tryParse(iso.trim());

String tk2IsoDay(DateTime d) => '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

/// "12 Feb 2027".
String tk2LongDay(DateTime d) => '${d.day} ${_monthNames[d.month - 1].substring(0, 3)} ${d.year}';

/// Same day [months] later, end of month when the day does not exist.
DateTime tk2AddMonths(DateTime d, int months) {
  final last = DateTime(d.year, d.month + months + 1, 0).day;
  return DateTime(d.year, d.month + months, d.day > last ? last : d.day);
}

/// Agreements here are 11 months (longer ones need registration).
DateTime tk2AgreementEnd(DateTime start) => tk2AddMonths(start, 11).subtract(const Duration(days: 1));

/// What the app reminds the broker about. All on unless turned off.
class Tk2Reminders {
  const Tk2Reminders({this.off = const {}, this.lateDay = 5, this.renewDays = 60});

  /// Kinds the broker turned off.
  final Set<String> off;

  /// Rent and fee not marked paid by this day of the month → a task.
  final int lateDay;

  /// Agreement renewal task this many days before it ends.
  final int renewDays;

  static const rent = 'rent';
  static const ownerFee = 'ownerFee';
  static const payout = 'payout';
  static const renewal = 'renewal';
  static const repairs = 'repairs';
  static const checkup = 'checkup';

  /// (kind, title, what happens). The order of the Reminders screen.
  static const kinds = [
    (rent, 'Rent collection from tenants', 'Mark rent paid any time. Not paid or not updated after the due day: a task in Today\'s work.'),
    (ownerFee, 'Payment collection from owners', 'Your management fee each month. Not marked received after the due day: a task.'),
    (payout, 'Rent to send to owners', 'When you collect rent for the owner: a task to send it on, less your fee.'),
    (renewal, 'Rent agreement renewal', 'A task before an agreement ends, to renew it or plan the move-out.'),
    (repairs, 'Repair and maintenance requests', 'Every open request stays in Today\'s work until it is fixed and closed.'),
    (checkup, 'House check-up every 6 months', 'A task to visit and check the house when 6 months pass without a check-up.'),
  ];

  static const lateDays = [1, 2, 3, 5, 7, 10, 15];
  static const renewChoices = [30, 60, 90];

  bool isOn(String kind) => !off.contains(kind);

  Tk2Reminders turn(String kind, bool on) => Tk2Reminders(off: on ? ({...off}..remove(kind)) : {...off, kind}, lateDay: lateDay, renewDays: renewDays);

  Tk2Reminders copyWith({int? lateDay, int? renewDays}) => Tk2Reminders(off: off, lateDay: lateDay ?? this.lateDay, renewDays: renewDays ?? this.renewDays);

  Map<String, Object?> toJson() => {'off': (off.toList()..sort()), 'lateDay': lateDay, 'renewDays': renewDays};

  factory Tk2Reminders.fromJson(Map<String, dynamic> j) => Tk2Reminders(
    off: {for (final k in (j['off'] as List? ?? const [])) '$k'},
    lateDay: ((j['lateDay'] as num?)?.toInt() ?? 5).clamp(1, 28),
    renewDays: ((j['renewDays'] as num?)?.toInt() ?? 60).clamp(7, 180),
  );
}

/// One payment marked for a month: rent from the tenant, fee from the owner,
/// or rent sent on to the owner.
class Tk2Paid {
  const Tk2Paid({required this.month, required this.kind, required this.at, required this.amount, this.note = ''});

  /// "2026-12"
  final String month;

  /// rent · fee · payout
  final String kind;

  /// When it was paid (ms).
  final int at;
  final int amount;
  final String note;

  static const rent = 'rent';
  static const fee = 'fee';
  static const payout = 'payout';

  Map<String, Object?> toJson() => {'month': month, 'kind': kind, 'at': at, 'amount': amount, if (note.isNotEmpty) 'note': note};

  factory Tk2Paid.fromJson(Map<String, dynamic> j) => Tk2Paid(
    month: j['month'] as String? ?? '',
    kind: j['kind'] as String? ?? rent,
    at: (j['at'] as num?)?.toInt() ?? 0,
    amount: (j['amount'] as num?)?.toInt() ?? 0,
    note: j['note'] as String? ?? '',
  );
}

/// A repair or maintenance request on a managed house. Same steps as the
/// TrustKeyper app's repairs: owner approves the quote, work is scheduled,
/// fixed with a bill, and closed once the tenant says it works.
class Tk2Repair {
  const Tk2Repair({
    required this.id,
    required this.title,
    this.category = 'Other',
    this.raisedBy = 'Tenant',
    this.note = '',
    this.status = newRequest,
    this.quote = 0,
    this.bill = 0,
    this.paidBy = '',
    this.scheduledAt = 0,
    this.createdAt = 0,
    this.updatedAt = 0,
    this.log = const [],
  });

  final String id;
  final String title;
  final String category;

  /// Tenant · Owner · Me
  final String raisedBy;
  final String note;
  final String status;

  /// Quote sent to the owner, and the final bill (₹).
  final int quote;
  final int bill;

  /// Owner · Tenant · From rent
  final String paidBy;

  /// When the work is planned (ms), 0 = not yet.
  final int scheduledAt;
  final int createdAt;
  final int updatedAt;

  /// What happened, oldest first: (at ms, text).
  final List<({int at, String text})> log;

  static const newRequest = 'new';
  static const waitingOwner = 'waitingOwner';
  static const approved = 'approved';
  static const scheduled = 'scheduled';
  static const fixed = 'fixed';
  static const closed = 'closed';

  static const categories = ['Plumbing', 'Electrical', 'Appliance', 'Carpentry', 'Painting', 'Pest control', 'Cleaning', 'Other'];
  static const raisers = ['Tenant', 'Owner', 'Me'];
  static const payers = ['Owner', 'Tenant', 'From rent'];

  bool get open => status != closed;

  String get statusLabel => switch (status) {
    waitingOwner => 'Waiting for owner approval',
    approved => 'Owner approved',
    scheduled => 'Work scheduled',
    fixed => 'Fixed · bill added',
    closed => 'Closed · working now',
    _ => 'New request',
  };

  /// What the broker does next (Today's work and the repair page).
  String get nextStep => switch (status) {
    waitingOwner => 'Get the owner\'s OK on the ${Tk2Store.money(quote)} quote',
    approved => 'Book the worker and set a time',
    scheduled => 'Work is due. Mark it fixed and add the bill',
    fixed => 'Check with the tenant that it works, then close',
    closed => 'Done',
    _ => 'Get a quote and send it to the owner',
  };

  /// Pill colour: ok · wait · need · mute
  String get pill => switch (status) {
    closed => 'ok',
    fixed => 'info',
    waitingOwner => 'wait',
    _ => 'need',
  };

  Tk2Repair copyWith({
    String? title,
    String? category,
    String? raisedBy,
    String? note,
    String? status,
    int? quote,
    int? bill,
    String? paidBy,
    int? scheduledAt,
    int? updatedAt,
    List<({int at, String text})>? log,
  }) => Tk2Repair(
    id: id,
    title: title ?? this.title,
    category: category ?? this.category,
    raisedBy: raisedBy ?? this.raisedBy,
    note: note ?? this.note,
    status: status ?? this.status,
    quote: quote ?? this.quote,
    bill: bill ?? this.bill,
    paidBy: paidBy ?? this.paidBy,
    scheduledAt: scheduledAt ?? this.scheduledAt,
    createdAt: createdAt,
    updatedAt: updatedAt ?? this.updatedAt,
    log: log ?? this.log,
  );

  /// Moves to [next] and writes what happened in the log.
  Tk2Repair step(String next, String text, DateTime now, {int? quote, int? bill, String? paidBy, int? scheduledAt}) {
    final ms = now.millisecondsSinceEpoch;
    return copyWith(status: next, quote: quote, bill: bill, paidBy: paidBy, scheduledAt: scheduledAt, updatedAt: ms, log: [...log, (at: ms, text: text)]);
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'title': title,
    'category': category,
    'raisedBy': raisedBy,
    'note': note,
    'status': status,
    'quote': quote,
    'bill': bill,
    'paidBy': paidBy,
    'scheduledAt': scheduledAt,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
    'log': [
      for (final l in log) {'at': l.at, 'text': l.text},
    ],
  };

  factory Tk2Repair.fromJson(Map<String, dynamic> j) => Tk2Repair(
    id: j['id'] as String? ?? '',
    title: j['title'] as String? ?? '',
    category: j['category'] as String? ?? 'Other',
    raisedBy: j['raisedBy'] as String? ?? 'Tenant',
    note: j['note'] as String? ?? '',
    status: j['status'] as String? ?? newRequest,
    quote: (j['quote'] as num?)?.toInt() ?? 0,
    bill: (j['bill'] as num?)?.toInt() ?? 0,
    paidBy: j['paidBy'] as String? ?? '',
    scheduledAt: (j['scheduledAt'] as num?)?.toInt() ?? 0,
    createdAt: (j['createdAt'] as num?)?.toInt() ?? 0,
    updatedAt: (j['updatedAt'] as num?)?.toInt() ?? 0,
    log: [
      for (final l in (j['log'] as List? ?? const []))
        if (l is Map) (at: (l['at'] as num?)?.toInt() ?? 0, text: l['text'] as String? ?? ''),
    ],
  );
}

/// One piece of management work: a check-up, an owner update, a document,
/// a key handover, a note.
class Tk2Work {
  const Tk2Work({required this.at, required this.kind, required this.text});
  final int at;

  /// note · checkup · owner · document · keys · renewal · moveout
  final String kind;
  final String text;

  static const kinds = [('checkup', 'House check-up'), ('owner', 'Owner update'), ('document', 'Document'), ('keys', 'Keys'), ('note', 'Note')];

  static String label(String kind) => switch (kind) {
    'renewal' => 'Agreement renewed',
    'moveout' => 'Move-out',
    'start' => 'Management started',
    final k => kinds.where((e) => e.$1 == k).firstOrNull?.$2 ?? 'Note',
  };

  Map<String, Object?> toJson() => {'at': at, 'kind': kind, 'text': text};

  factory Tk2Work.fromJson(Map<String, dynamic> j) =>
      Tk2Work(at: (j['at'] as num?)?.toInt() ?? 0, kind: j['kind'] as String? ?? 'note', text: j['text'] as String? ?? '');
}

/// A house the owner signed us to manage.
class Tk2Managed {
  const Tk2Managed({
    required this.id,
    this.listingId = '',
    this.title = '',
    this.address = '',
    this.ownerName = '',
    this.ownerPhone = '',
    this.tenantName = '',
    this.tenantPhone = '',
    this.rent = 0,
    this.rentDay = 1,
    this.feeKind = 'percent',
    this.feeValue = 0,
    this.collectsRent = false,
    this.agreementStart = '',
    this.agreementEnd = '',
    this.signedOn = '',
    this.createdAt = 0,
    this.paid = const [],
    this.repairs = const [],
    this.work = const [],
  });

  final String id;

  /// The broker's property it came from ('' = typed in here).
  final String listingId;
  final String title;
  final String address;

  // Confidential: never shared with tenants.
  final String ownerName;
  final String ownerPhone;

  final String tenantName;
  final String tenantPhone;

  /// Monthly rent (₹) and the day of the month it is due.
  final int rent;
  final int rentDay;

  /// Management fee: 'percent' of rent, 'fixed' ₹ a month, or 'none'.
  final String feeKind;
  final int feeValue;

  /// The broker collects rent and sends it on to the owner.
  final bool collectsRent;

  /// Rent agreement dates, yyyy-MM-dd ('' = not added).
  final String agreementStart;
  final String agreementEnd;

  /// When the owner signed the management agreement, yyyy-MM-dd.
  final String signedOn;
  final int createdAt;

  final List<Tk2Paid> paid;
  final List<Tk2Repair> repairs;
  final List<Tk2Work> work;

  bool get hasTenant => tenantName.trim().isNotEmpty || tenantPhone.trim().isNotEmpty;
  String get tenantLabel => tenantName.trim().isNotEmpty ? tenantName.trim() : tenantPhone.trim();
  String get ownerLabel => ownerName.trim().isNotEmpty ? ownerName.trim() : (ownerPhone.trim().isNotEmpty ? ownerPhone.trim() : 'Owner');

  /// Fee for one month (₹).
  int get fee => switch (feeKind) {
    'percent' => (rent * feeValue / 100).round(),
    'fixed' => feeValue,
    _ => 0,
  };

  String get feeText => switch (feeKind) {
    'percent' when feeValue > 0 => '$feeValue% of rent · ${Tk2Store.money(fee)} a month',
    'fixed' when feeValue > 0 => '${Tk2Store.money(feeValue)} a month',
    _ => 'No monthly fee',
  };

  /// What goes to the owner when we collect rent: rent less our fee.
  int get payoutAmount => collectsRent ? (rent - fee).clamp(0, rent) : 0;

  Tk2Paid? paidFor(String month, String kind) => paid.where((p) => p.month == month && p.kind == kind).firstOrNull;

  /// First month rent counts from: the rent agreement start, else the
  /// management start, else when it was added.
  String get firstMonth {
    final start = tk2ParseDay(agreementStart) ?? tk2ParseDay(signedOn) ?? DateTime.fromMillisecondsSinceEpoch(createdAt);
    return tk2MonthKey(start);
  }

  /// Months (oldest first) whose [kind] is due and not marked: earlier months
  /// always, this month once [lateDay] has passed. At most 12 back.
  List<String> overdue(String kind, DateTime now, int lateDay) {
    if (kind == Tk2Paid.rent && (!hasTenant || rent <= 0)) return const [];
    if (kind == Tk2Paid.fee && (fee <= 0)) return const [];
    final first = tk2MonthStart(firstMonth);
    final end = endDate;
    final out = <String>[];
    for (var i = 12; i >= 0; i--) {
      final m = DateTime(now.year, now.month - i);
      if (m.isBefore(first)) continue;
      if (end != null && m.isAfter(end)) continue;
      if (i == 0 && now.day <= lateDay) continue;
      final key = tk2MonthKey(m);
      if (paidFor(key, kind) == null) out.add(key);
    }
    return out;
  }

  DateTime? get endDate => tk2ParseDay(agreementEnd);

  /// Days until the rent agreement ends (negative = ended). Null = no date.
  int? daysToEnd(DateTime now) {
    final end = endDate;
    if (end == null) return null;
    return DateTime(end.year, end.month, end.day).difference(DateTime(now.year, now.month, now.day)).inDays;
  }

  /// Last check-up (ms), or when management started.
  int get lastCheckup {
    final checks = [
      for (final w in work)
        if (w.kind == 'checkup') w.at,
    ];
    if (checks.isNotEmpty) return checks.reduce((a, b) => a > b ? a : b);
    return tk2ParseDay(signedOn)?.millisecondsSinceEpoch ?? createdAt;
  }

  List<Tk2Repair> get openRepairs => [
    for (final r in repairs)
      if (r.open) r,
  ]..sort((a, b) => b.createdAt.compareTo(a.createdAt));

  Tk2Managed copyWith({
    String? listingId,
    String? title,
    String? address,
    String? ownerName,
    String? ownerPhone,
    String? tenantName,
    String? tenantPhone,
    int? rent,
    int? rentDay,
    String? feeKind,
    int? feeValue,
    bool? collectsRent,
    String? agreementStart,
    String? agreementEnd,
    String? signedOn,
    List<Tk2Paid>? paid,
    List<Tk2Repair>? repairs,
    List<Tk2Work>? work,
  }) => Tk2Managed(
    id: id,
    listingId: listingId ?? this.listingId,
    title: title ?? this.title,
    address: address ?? this.address,
    ownerName: ownerName ?? this.ownerName,
    ownerPhone: ownerPhone ?? this.ownerPhone,
    tenantName: tenantName ?? this.tenantName,
    tenantPhone: tenantPhone ?? this.tenantPhone,
    rent: rent ?? this.rent,
    rentDay: rentDay ?? this.rentDay,
    feeKind: feeKind ?? this.feeKind,
    feeValue: feeValue ?? this.feeValue,
    collectsRent: collectsRent ?? this.collectsRent,
    agreementStart: agreementStart ?? this.agreementStart,
    agreementEnd: agreementEnd ?? this.agreementEnd,
    signedOn: signedOn ?? this.signedOn,
    createdAt: createdAt,
    paid: paid ?? this.paid,
    repairs: repairs ?? this.repairs,
    work: work ?? this.work,
  );

  /// Marks [kind] paid for [month] (replaces an earlier mark).
  Tk2Managed markPaid(String month, String kind, {required int amount, required DateTime at, String note = ''}) => copyWith(
    paid: [
      for (final p in paid)
        if (!(p.month == month && p.kind == kind)) p,
      Tk2Paid(month: month, kind: kind, at: at.millisecondsSinceEpoch, amount: amount, note: note),
    ],
  );

  Tk2Managed unmarkPaid(String month, String kind) => copyWith(
    paid: [
      for (final p in paid)
        if (!(p.month == month && p.kind == kind)) p,
    ],
  );

  Tk2Managed putRepair(Tk2Repair r) => copyWith(
    repairs: [
      for (final x in repairs)
        if (x.id != r.id) x,
      r,
    ],
  );

  Tk2Managed addWork(Tk2Work w) => copyWith(work: [...work, w]);

  /// New 11-month agreement from [start], at [newRent]. The old one goes to the log.
  Tk2Managed renew(DateTime start, int newRent, DateTime now) {
    final end = tk2AgreementEnd(start);
    final was = rent == newRent ? '' : ' Rent ${Tk2Store.money(rent)} → ${Tk2Store.money(newRent)}.';
    return copyWith(
      agreementStart: tk2IsoDay(start),
      agreementEnd: tk2IsoDay(end),
      rent: newRent,
    ).addWork(Tk2Work(at: now.millisecondsSinceEpoch, kind: 'renewal', text: 'New agreement ${tk2LongDay(start)} – ${tk2LongDay(end)}.$was'));
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'listingId': listingId,
    'title': title,
    'address': address,
    'ownerName': ownerName,
    'ownerPhone': ownerPhone,
    'tenantName': tenantName,
    'tenantPhone': tenantPhone,
    'rent': rent,
    'rentDay': rentDay,
    'feeKind': feeKind,
    'feeValue': feeValue,
    'collectsRent': collectsRent,
    'agreementStart': agreementStart,
    'agreementEnd': agreementEnd,
    'signedOn': signedOn,
    'createdAt': createdAt,
    'paid': [for (final p in paid) p.toJson()],
    'repairs': [for (final r in repairs) r.toJson()],
    'work': [for (final w in work) w.toJson()],
  };

  factory Tk2Managed.fromJson(Map<String, dynamic> j) => Tk2Managed(
    id: j['id'] as String? ?? '',
    listingId: j['listingId'] as String? ?? '',
    title: j['title'] as String? ?? '',
    address: j['address'] as String? ?? '',
    ownerName: j['ownerName'] as String? ?? '',
    ownerPhone: j['ownerPhone'] as String? ?? '',
    tenantName: j['tenantName'] as String? ?? '',
    tenantPhone: j['tenantPhone'] as String? ?? '',
    rent: (j['rent'] as num?)?.toInt() ?? 0,
    rentDay: (j['rentDay'] as num?)?.toInt() ?? 1,
    feeKind: j['feeKind'] as String? ?? 'percent',
    feeValue: (j['feeValue'] as num?)?.toInt() ?? 0,
    collectsRent: j['collectsRent'] as bool? ?? false,
    agreementStart: j['agreementStart'] as String? ?? '',
    agreementEnd: j['agreementEnd'] as String? ?? '',
    signedOn: j['signedOn'] as String? ?? '',
    createdAt: (j['createdAt'] as num?)?.toInt() ?? 0,
    paid: [
      for (final p in (j['paid'] as List? ?? const []))
        if (p is Map) Tk2Paid.fromJson(Map<String, dynamic>.from(p)),
    ],
    repairs: [
      for (final r in (j['repairs'] as List? ?? const []))
        if (r is Map) Tk2Repair.fromJson(Map<String, dynamic>.from(r)),
    ],
    work: [
      for (final w in (j['work'] as List? ?? const []))
        if (w is Map) Tk2Work.fromJson(Map<String, dynamic>.from(w)),
    ],
  );
}

/// A management task for Today's work: which house, what kind, why.
typedef Tk2ManageTask = ({String managedId, String kind, String tag, String name, String reason, String phone, String repairId});

/// Management tasks for today, following the broker's reminder settings.
List<Tk2ManageTask> tk2ManageTasks(List<Tk2Managed> houses, Tk2Reminders r, DateTime now) {
  final out = <Tk2ManageTask>[];
  String months(List<String> keys) =>
      keys.length == 1 ? tk2MonthName(keys.first) : '${keys.length} months (${keys.map((k) => tk2MonthName(k, short: true)).join(', ')})';
  for (final m in houses) {
    final home = m.title.trim().isEmpty ? 'Managed house' : m.title.trim();
    Tk2ManageTask task(String kind, String tag, String name, String reason, String phone, {String repairId = ''}) =>
        (managedId: m.id, kind: kind, tag: tag, name: name, reason: reason, phone: phone, repairId: repairId);

    if (r.isOn(Tk2Reminders.rent)) {
      final late = m.overdue(Tk2Paid.rent, now, r.lateDay);
      if (late.isNotEmpty) {
        final total = Tk2Store.money(m.rent * late.length);
        out.add(task('rent', 'Rent', m.tenantLabel, 'Rent for ${months(late)} not marked paid · $total · $home. Collect it or mark it paid', m.tenantPhone));
      }
    }
    if (r.isOn(Tk2Reminders.ownerFee)) {
      final late = m.overdue(Tk2Paid.fee, now, r.lateDay);
      if (late.isNotEmpty) {
        out.add(
          task(
            'fee',
            'Owner payment',
            m.ownerLabel,
            'Management fee for ${months(late)} not received · ${Tk2Store.money(m.fee * late.length)} · $home',
            m.ownerPhone,
          ),
        );
      }
    }
    if (r.isOn(Tk2Reminders.payout) && m.collectsRent) {
      final owed = [
        for (final p in m.paid)
          if (p.kind == Tk2Paid.rent && m.paidFor(p.month, Tk2Paid.payout) == null) p.month,
      ]..sort();
      if (owed.isNotEmpty) {
        out.add(
          task(
            'payout',
            'Owner payment',
            m.ownerLabel,
            'Send ${months(owed)} rent to the owner · ${Tk2Store.money(m.payoutAmount * owed.length)} after your fee',
            m.ownerPhone,
          ),
        );
      }
    }
    if (r.isOn(Tk2Reminders.renewal)) {
      final days = m.daysToEnd(now);
      if (days != null && days <= r.renewDays) {
        final end = tk2LongDay(m.endDate!);
        final why = days < 0
            ? 'Rent agreement ended on $end. Renew it or plan the move-out'
            : days == 0
            ? 'Rent agreement ends today. Renew it or plan the move-out'
            : 'Rent agreement ends on $end ($days days). Ask owner and tenant about renewal';
        out.add(task('renewal', 'Renewal', home, why, m.tenantPhone));
      }
    }
    if (r.isOn(Tk2Reminders.repairs)) {
      for (final rep in m.openRepairs) {
        final phone = rep.status == Tk2Repair.waitingOwner ? m.ownerPhone : m.tenantPhone;
        out.add(task('repair', 'Repair', rep.title, '$home · ${rep.nextStep}', phone, repairId: rep.id));
      }
    }
    if (r.isOn(Tk2Reminders.checkup)) {
      final last = DateTime.fromMillisecondsSinceEpoch(m.lastCheckup);
      if (m.lastCheckup > 0 && !now.isBefore(tk2AddMonths(last, 6))) {
        out.add(task('checkup', 'Check-up', home, 'No check-up for 6 months. Visit the house and note how it is', m.tenantPhone));
      }
    }
  }
  return out;
}
