import 'package:cloud_functions/cloud_functions.dart';

/// The owner's own homes, as the server lets them see them. Read only.
abstract interface class OwnerHomesGateway {
  Future<OwnerHomes> read();
}

class FirebaseOwnerHomesGateway implements OwnerHomesGateway {
  FirebaseOwnerHomesGateway({FirebaseFunctions? functions})
    : functions = functions ?? FirebaseFunctions.instanceFor(region: 'asia-south1');
  final FirebaseFunctions functions;

  @override
  Future<OwnerHomes> read() async => OwnerHomes.fromJson((await functions.httpsCallable('readOwnerHomes').call()).data);
}

Map<String, Object?> _map(Object? value) => value is Map ? {for (final e in value.entries) '${e.key}': e.value} : const {};
List<Object?> _list(Object? value) => value is List ? value : const [];
String _text(Object? value) => value is String ? value.trim() : '';
int _int(Object? value) => value is num ? value.round() : 0;
DateTime? _time(Object? value) => _int(value) <= 0 ? null : DateTime.fromMillisecondsSinceEpoch(_int(value));

class OwnerHomes {
  const OwnerHomes({this.homes = const [], this.waiting = const []});

  factory OwnerHomes.fromJson(Object? json) => OwnerHomes(
    homes: [for (final row in _list(_map(json)['homes'])) OwnerHome.fromJson(row)],
    waiting: [for (final row in _list(_map(json)['waiting'])) OwnerWaitingHome.fromJson(row)],
  );

  final List<OwnerHome> homes;

  /// Opened an agent's link but did not send the house details yet.
  final List<OwnerWaitingHome> waiting;

  bool get isEmpty => homes.isEmpty && waiting.isEmpty;
  Iterable<OwnerHome> get rented => homes.where((home) => home.state == OwnerHomeState.occupied);

  /// What reached the owner for [month], over all homes.
  int receivedIn(DateTime month) => homes.fold(0, (sum, home) => sum + (home.monthOf(month)?.receivedRupees ?? 0));
}

class OwnerWaitingHome {
  const OwnerWaitingHome({required this.houseName, required this.agentName, required this.agentPhone});
  factory OwnerWaitingHome.fromJson(Object? json) {
    final row = _map(json);
    return OwnerWaitingHome(houseName: _text(row['houseName']), agentName: _text(row['agentName']), agentPhone: _text(row['agentPhone']));
  }
  final String houseName;
  final String agentName;
  final String agentPhone;
}

enum OwnerHomeState { occupied, moving, vacant }

/// late = the agent has not marked that month, which may only be a missed tap.
enum OwnerRentState { paid, part, due, late, withAgent }

class OwnerRentMonth {
  const OwnerRentMonth({required this.month, required this.state, this.receivedRupees = 0, this.paidByTenantRupees = 0, this.at});
  factory OwnerRentMonth.fromJson(Object? json) {
    final row = _map(json);
    return OwnerRentMonth(
      month: DateTime.tryParse('${_text(row['month'])}-01') ?? DateTime(1970),
      state: OwnerRentState.values.asNameMap()[_text(row['state'])] ?? OwnerRentState.late,
      receivedRupees: _int(row['receivedRupees']),
      paidByTenantRupees: _int(row['paidByTenantRupees']),
      at: _time(row['atMs']),
    );
  }
  final DateTime month;
  final OwnerRentState state;
  final int receivedRupees;
  final int paidByTenantRupees;
  final DateTime? at;
}

class OwnerHome {
  const OwnerHome({
    required this.id,
    required this.title,
    required this.state,
    this.area = '',
    this.address = '',
    this.photos = const [],
    this.shown = false,
    this.tenantName = '',
    this.since,
    this.ends,
    this.rentRupees = 0,
    this.depositRupees = 0,
    this.maintenanceRupees = 0,
    this.maintenanceIncluded = true,
    this.negotiable = false,
    this.managed = false,
    this.agentCollects = false,
    this.rentDay = 1,
    this.months = const [],
    this.details = const {},
    this.keys = const [],
    this.papers = const [],
    this.agentName = '',
    this.agentPhone = '',
  });

  factory OwnerHome.fromJson(Object? json) {
    final row = _map(json);
    List<String> texts(String key) => [for (final v in _list(row[key])) if (_text(v).isNotEmpty) _text(v)];
    return OwnerHome(
      id: _text(row['id']),
      title: _text(row['title']).isEmpty ? 'Your home' : _text(row['title']),
      state: OwnerHomeState.values.asNameMap()[_text(row['state'])] ?? OwnerHomeState.vacant,
      area: _text(row['area']),
      address: _text(row['address']),
      photos: texts('photos'),
      shown: row['shown'] == true,
      tenantName: _text(row['tenantName']),
      since: _time(row['sinceMs']),
      ends: _time(row['endsMs']),
      rentRupees: _int(row['rentRupees']),
      depositRupees: _int(row['depositRupees']),
      maintenanceRupees: _int(row['maintenanceRupees']),
      maintenanceIncluded: row['maintenanceIncluded'] != false,
      negotiable: row['negotiable'] == true,
      managed: row['managed'] == true,
      agentCollects: row['agentCollects'] == true,
      rentDay: _int(row['rentDay']) < 1 ? 1 : _int(row['rentDay']),
      months: [for (final m in _list(row['months'])) OwnerRentMonth.fromJson(m)],
      details: _map(row['details']),
      keys: texts('keys'),
      papers: texts('papers'),
      agentName: _text(row['agentName']),
      agentPhone: _text(row['agentPhone']),
    );
  }

  final String id;
  final String title;
  final OwnerHomeState state;
  final String area;
  final String address;
  final List<String> photos;

  /// Vacant and being shown to tenants now.
  final bool shown;
  final String tenantName;
  final DateTime? since;
  final DateTime? ends;
  final int rentRupees;
  final int depositRupees;
  final int maintenanceRupees;
  final bool maintenanceIncluded;
  final bool negotiable;

  /// The agent keeps rent records for it.
  final bool managed;

  /// Rent goes to the agent first, who sends it on.
  final bool agentCollects;
  final int rentDay;

  /// Newest first.
  final List<OwnerRentMonth> months;
  final Map<String, Object?> details;
  final List<String> keys;
  final List<String> papers;
  final String agentName;
  final String agentPhone;

  OwnerRentMonth? monthOf(DateTime at) => months.where((m) => m.month.year == at.year && m.month.month == at.month).firstOrNull;
  String detail(String key) => _text(details[key]);
  int number(String key) => _int(details[key]);
}
