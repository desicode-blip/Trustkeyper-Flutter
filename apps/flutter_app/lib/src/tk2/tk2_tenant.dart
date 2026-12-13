import 'tk2_sort.dart';
import 'tk2_store.dart';

/// A tenant the agent is helping find a home (the agent's own contact, typed
/// in by the agent; never a scraped lead). Fields follow the Rental Desk's
/// "Add tenant" form.
class Tk2Tenant {
  const Tk2Tenant({
    required this.id,
    required this.name,
    required this.phone,
    this.budget = 0,
    this.budgetFlex = 0,
    this.areas = '',
    this.space = '',
    this.rooms = '',
    this.furnished = '',
    this.tenantType = '',
    this.moveIn = '',
    this.people = 0,
    this.work = '',
    this.food = '',
    this.pets = '',
    this.brokerage = '',
    this.brokerageAmount = 0,
    this.email = '',
    this.linkedin = '',
    this.status = 'looking',
    this.phone2 = '',
    this.linkId = '',
    this.linkWaiting = false,
    this.linkSentAt = 0,
    this.closeReason = '',
    this.closeFrom = '',
    this.closePlace = '',
    this.closeRent = 0,
    this.closeNotes = '',
    this.followUp = '',
    this.followUpWhy = '',
    this.notes = const [],
    this.shared = const [],
    this.createdAt = 0,
    this.updatedAt = 0,
  });

  final String id;
  final String name;

  /// As typed, e.g. "98765 43210".
  final String phone;

  /// Rupees a month; 0 = not known yet.
  final int budget;

  /// "Budget is adjustable": how much more the tenant can stretch (₹). 0 = fixed.
  final int budgetFlex;

  /// Preferred societies or areas, comma separated as typed.
  final String areas;

  /// Entire home · Private room · Shared room / bed.
  final String space;

  /// 1 RK … 4+ BHK (only for an entire home).
  final String rooms;

  /// Empty · Semi · Full · Any.
  final String furnished;

  /// Family · Bachelor male · Bachelor female · Company.
  final String tenantType;

  /// Move-in date, yyyy-mm-dd.
  final String moveIn;

  /// People who will live; 5 means "5 or more"; 0 = not asked.
  final int people;
  final String work;
  final String food;

  /// 'yes' · 'no' · '' (not asked).
  final String pets;

  /// none · 15 · 20 · 30 (days of rent) · other.
  final String brokerage;
  final int brokerageAmount;
  final String email;
  final String linkedin;

  /// looking · found · off (not interested).
  final String status;

  /// Another number the tenant gave on their own form (optional).
  final String phone2;

  /// "Send link to tenant": the link's id on the server ('' in the demo
  /// build), and whether the broker is still waiting for the tenant to fill
  /// it. While waiting the broker cannot edit; they cancel the link first.
  final String linkId;
  final bool linkWaiting;
  final int linkSentAt;

  /// Status change questions (same as the Rental Desk's "Where did the
  /// tenant go?"): reason, moved in from (yyyy-mm-dd), where, rent, notes.
  final String closeReason;
  final String closeFrom;
  final String closePlace;
  final int closeRent;
  final String closeNotes;

  /// Next call, yyyy-mm-dd, and why.
  final String followUp;
  final String followUpWhy;

  /// Call notes, newest last: {at: ms, text}.
  final List<({int at, String text})> notes;

  /// Property ids already sent to this tenant.
  final List<String> shared;
  final int createdAt;
  final int updatedAt;

  static const spaces = ['Entire home', 'Private room', 'Shared room / bed'];
  static const roomChoices = ['1 RK', '1 BHK', '1.5 BHK', '2 BHK', '2.5 BHK', '3 BHK', '3.5 BHK', '4 BHK', '4+ BHK'];
  static const furnishedChoices = ['Empty', 'Semi', 'Full', 'Any'];
  static const types = ['Family', 'Bachelor male', 'Bachelor female', 'Company'];
  static const peopleChoices = [1, 2, 3, 4, 5];
  static const works = ['Business / self-employed', 'Job in a company', 'Government job', 'Student', 'Other'];
  static const foods = ['Veg', 'Non-veg', 'No preference'];
  /// Status names shown in the Status dropdown.
  static const statuses = {'looking': 'Still looking', 'found': 'Found a home', 'off': 'Not interested'};

  /// Rental Desk's reasons for each closed status.
  static const closeReasons = {
    'found': {'found-with-us': 'Took a place through us', 'found-elsewhere': 'Took a place elsewhere'},
    'off': {'stopped': 'Stopped searching', 'tenant-gone': 'Not sure / other'},
  };
  static String reasonLabel(String key) => {for (final m in closeReasons.values) ...m}[key] ?? '';

  /// Rental Desk's 10-month check-back note.
  String get checkBackNote => '10-month check: ask how the place${closePlace.isEmpty ? '' : ' at $closePlace'} is going. Renewing, or looking for a new home?';

  static const brokerages = {'none': 'No brokerage', '15': '15 days rent', '20': '20 days rent', '30': '1 month rent', 'other': 'Other amount'};

  bool get looking => status == 'looking';
  /// Home or room, rooms and furnished can each hold several picks, saved
  /// as "A, B" (older single values read the same way).
  static List<String> split(String v) => [for (final x in v.split(',')) if (x.trim().isNotEmpty) x.trim()];
  List<String> get spaceList => split(space);
  List<String> get roomList => split(rooms);
  List<String> get furnishedList => split(furnished);
  bool get wholeHome => spaceList.contains('Entire home');

  /// Mandatory fields still empty (keys used by the form to turn them red).
  List<String> get missing => [
    if (name.trim().length < 2) 'name',
    if (phone.replaceAll(RegExp(r'\D'), '').length < 10) 'phone',
    if (budget <= 0) 'budget',
    if (areas.trim().isEmpty) 'areas',
    if (space.isEmpty) 'space',
    if (wholeHome && rooms.isEmpty) 'rooms',
    if (furnished.isEmpty) 'furnished',
    if (tenantType.isEmpty) 'type',
    if (moveIn.isEmpty) 'moveIn',
  ];

  bool get complete => missing.isEmpty;

  /// "2 BHK · ₹45,000 · Gachibowli".
  String get summary => [
    if (wholeHome && rooms.isNotEmpty) rooms else if (space.isNotEmpty) space,
    if (budget > 0) Tk2Store.money(budget),
    if (areas.trim().isNotEmpty) areas.trim(),
  ].join(' · ');

  String get firstName => name.trim().split(RegExp(r'\s+')).first;

  /// Brokerage the agent gets from this tenant for a home at [rent].
  int brokerageFor(int rent) => switch (brokerage) {
    '15' || '20' || '30' => Tk2Listing.brokerageFor(rent, int.parse(brokerage)),
    'other' => brokerageAmount,
    _ => 0,
  };

  /// Next call is due. Found / not interested tenants keep their 10-month
  /// check-back call.
  bool followUpDue(DateTime now) {
    if (followUp.isEmpty || linkWaiting) return false;
    final d = DateTime.tryParse(followUp);
    if (d == null) return false;
    return !DateTime(d.year, d.month, d.day).isAfter(DateTime(now.year, now.month, now.day));
  }

  Tk2Tenant copyWith({
    String? name,
    String? phone,
    int? budget,
    int? budgetFlex,
    String? areas,
    String? space,
    String? rooms,
    String? furnished,
    String? tenantType,
    String? moveIn,
    int? people,
    String? work,
    String? food,
    String? pets,
    String? brokerage,
    int? brokerageAmount,
    String? email,
    String? linkedin,
    String? status,
    String? phone2,
    String? linkId,
    bool? linkWaiting,
    int? linkSentAt,
    String? closeReason,
    String? closeFrom,
    String? closePlace,
    int? closeRent,
    String? closeNotes,
    String? followUp,
    String? followUpWhy,
    List<({int at, String text})>? notes,
    List<String>? shared,
    int? updatedAt,
  }) => Tk2Tenant(
    id: id,
    name: name ?? this.name,
    phone: phone ?? this.phone,
    budget: budget ?? this.budget,
    budgetFlex: budgetFlex ?? this.budgetFlex,
    areas: areas ?? this.areas,
    space: space ?? this.space,
    rooms: rooms ?? this.rooms,
    furnished: furnished ?? this.furnished,
    tenantType: tenantType ?? this.tenantType,
    moveIn: moveIn ?? this.moveIn,
    people: people ?? this.people,
    work: work ?? this.work,
    food: food ?? this.food,
    pets: pets ?? this.pets,
    brokerage: brokerage ?? this.brokerage,
    brokerageAmount: brokerageAmount ?? this.brokerageAmount,
    email: email ?? this.email,
    linkedin: linkedin ?? this.linkedin,
    status: status ?? this.status,
    phone2: phone2 ?? this.phone2,
    linkId: linkId ?? this.linkId,
    linkWaiting: linkWaiting ?? this.linkWaiting,
    linkSentAt: linkSentAt ?? this.linkSentAt,
    closeReason: closeReason ?? this.closeReason,
    closeFrom: closeFrom ?? this.closeFrom,
    closePlace: closePlace ?? this.closePlace,
    closeRent: closeRent ?? this.closeRent,
    closeNotes: closeNotes ?? this.closeNotes,
    followUp: followUp ?? this.followUp,
    followUpWhy: followUpWhy ?? this.followUpWhy,
    notes: notes ?? this.notes,
    shared: shared ?? this.shared,
    createdAt: createdAt,
    updatedAt: updatedAt ?? this.updatedAt,
  );

  Map<String, Object?> toJson() => {
    'id': id,
    'name': name,
    'phone': phone,
    'budget': budget,
    'budgetFlex': budgetFlex,
    'areas': areas,
    'space': space,
    'rooms': rooms,
    'furnished': furnished,
    'tenantType': tenantType,
    'moveIn': moveIn,
    'people': people,
    'work': work,
    'food': food,
    'pets': pets,
    'brokerage': brokerage,
    'brokerageAmount': brokerageAmount,
    'email': email,
    'linkedin': linkedin,
    'status': status,
    'phone2': phone2,
    'linkId': linkId,
    'linkWaiting': linkWaiting,
    'linkSentAt': linkSentAt,
    'closeReason': closeReason,
    'closeFrom': closeFrom,
    'closePlace': closePlace,
    'closeRent': closeRent,
    'closeNotes': closeNotes,
    'followUp': followUp,
    'followUpWhy': followUpWhy,
    'notes': [
      for (final n in notes) {'at': n.at, 'text': n.text},
    ],
    'shared': shared,
    'createdAt': createdAt,
    'updatedAt': updatedAt,
  };

  /// Keys the tenant's own form sends (web → server → broker's app).
  static const answerKeys = [
    'name', 'phone2', 'budget', 'budgetFlex', 'areas', 'space', 'rooms', 'furnished', 'tenantType', 'moveIn', //
    'people', 'work', 'food', 'pets', 'email', 'linkedin',
  ];

  /// The tenant filled their own form: their answers replace these boxes
  /// (number, notes, status and brokerage stay the broker's).
  Tk2Tenant withAnswers(Map<String, dynamic> a) {
    String s(String k, String now) => a[k] is String && (a[k] as String).trim().isNotEmpty ? (a[k] as String).trim() : now;
    int n(String k, int now) => a[k] is num && (a[k] as num) > 0 ? (a[k] as num).toInt() : now;
    return copyWith(
      name: s('name', name),
      phone2: s('phone2', phone2),
      budget: n('budget', budget),
      budgetFlex: n('budgetFlex', budgetFlex),
      areas: s('areas', areas),
      space: s('space', space),
      rooms: s('rooms', rooms),
      furnished: s('furnished', furnished),
      tenantType: s('tenantType', tenantType),
      moveIn: s('moveIn', moveIn),
      people: n('people', people),
      work: s('work', work),
      food: s('food', food),
      pets: s('pets', pets),
      email: s('email', email),
      linkedin: s('linkedin', linkedin),
      linkWaiting: false,
    );
  }

  factory Tk2Tenant.fromJson(Map<String, dynamic> j) {
    String s(String k) => j[k] as String? ?? '';
    int n(String k) => (j[k] as num?)?.toInt() ?? 0;
    return Tk2Tenant(
      id: s('id'),
      name: s('name'),
      phone: s('phone'),
      budget: n('budget'),
      budgetFlex: n('budgetFlex'),
      areas: s('areas'),
      space: s('space'),
      rooms: s('rooms'),
      furnished: s('furnished'),
      tenantType: s('tenantType'),
      moveIn: s('moveIn'),
      people: n('people'),
      work: s('work'),
      food: s('food'),
      pets: s('pets'),
      brokerage: s('brokerage'),
      brokerageAmount: n('brokerageAmount'),
      email: s('email'),
      linkedin: s('linkedin'),
      status: j['status'] as String? ?? 'looking',
      phone2: s('phone2'),
      linkId: s('linkId'),
      linkWaiting: j['linkWaiting'] == true,
      linkSentAt: n('linkSentAt'),
      closeReason: s('closeReason'),
      closeFrom: s('closeFrom'),
      closePlace: s('closePlace'),
      closeRent: n('closeRent'),
      closeNotes: s('closeNotes'),
      followUp: s('followUp'),
      followUpWhy: s('followUpWhy'),
      notes: [
        for (final x in (j['notes'] as List? ?? const []))
          if (x is Map) (at: (x['at'] as num?)?.toInt() ?? 0, text: x['text'] as String? ?? ''),
      ],
      shared: [for (final x in (j['shared'] as List? ?? const [])) '$x'],
      createdAt: n('createdAt'),
      updatedAt: n('updatedAt'),
    );
  }
}

/// One of the agent's homes that suits a tenant, with why and what to check.
typedef Tk2Match = ({Tk2Listing listing, bool areaMatch, List<String> confirm});

/// The agent's own active homes that suit [t], best first. Rules follow the
/// Rental Desk: home vs room must agree, BHK must match (2.5 also fits 2 and
/// 3), rent (plus maintenance when extra) within budget (+ stretch, flagged),
/// furnishing, tenant type and pets must not clash, home free by the move-in
/// date. Area is a preference: matching areas come first.
List<Tk2Match> tk2MatchHomes(Tk2Tenant t, Tk2Store store) {
  if (!t.wholeHome || t.budget <= 0) return const [];
  final wants = [for (final r in t.roomList) tk2Bhk(r)];
  final furnishing = t.furnishedList;
  final out = <Tk2Match>[];
  for (final l in store.listings) {
    if (l.sample || !l.hasRent || !store.isActive(l.id)) continue;
    final confirm = <String>[];
    final have = tk2Bhk(l.property.rooms);
    if (wants.isNotEmpty && !wants.contains(have)) {
      bool near(double want) => (have == 2.5 && (want == 2 || want == 3)) || (want == 2.5 && (have == 2 || have == 3)) || (want >= 4.5 && have >= 4);
      if (!wants.any(near)) continue;
      confirm.add('${l.property.rooms} for a ${t.rooms} need');
    }
    final cost = l.rent + (l.maintenanceIncluded ? 0 : l.maintenance);
    if (cost > t.budget + t.budgetFlex) continue;
    if (cost > t.budget) confirm.add('${Tk2Store.money(cost - t.budget)} over budget');
    if (furnishing.isNotEmpty && !furnishing.contains('Any') && l.property.furnishing.isNotEmpty && !furnishing.contains(l.property.furnishing)) continue;
    if (t.tenantType.isNotEmpty) {
      final allowed = Tk2Listing.tenantSet(l.tenants);
      final type = t.tenantType == 'Company' ? 'Companies' : t.tenantType;
      if (!allowed.contains(type)) continue;
    }
    if (t.pets == 'yes' && !l.pets) continue;
    final from = DateTime.tryParse(l.availableFrom);
    final moveIn = DateTime.tryParse(t.moveIn);
    if (from != null && moveIn != null && from.isAfter(moveIn)) {
      final days = from.difference(moveIn).inDays;
      if (days > 15) continue;
      confirm.add('Free $days days after move-in');
    }
    out.add((listing: l, areaMatch: tk2AreaMatch(t.areas, l), confirm: confirm));
  }
  out.sort((a, b) {
    if (a.areaMatch != b.areaMatch) return a.areaMatch ? -1 : 1;
    if (a.confirm.length != b.confirm.length) return a.confirm.length.compareTo(b.confirm.length);
    return b.listing.rent.compareTo(a.listing.rent);
  });
  return out;
}

/// Does any typed area ("Gachibowli, PHF") appear in the home's society or locality?
bool tk2AreaMatch(String areas, Tk2Listing l) {
  final where = '${l.society} ${l.locality}'.toLowerCase();
  return areas
      .split(RegExp(r'[,/]'))
      .map((a) => a.trim().toLowerCase())
      .where((a) => a.length >= 3)
      .any(where.contains);
}
