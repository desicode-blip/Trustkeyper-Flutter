part of 'broker_portal_sample.dart';

/// Made-up tenants, owners, rent and sign-ups for tests and previews.
mixin _SamplePeople {
  List<Json> get brokers;
  int get now;
  Json _find(String uid);
  void _log(String uid, String text);

  final List<Json> people = [], rents = [], signups = [], homes = [];
  final List<(String, String, String)> saved = [];
  List<String> blockers = [];
  static const _day = 86400000;

  static const _tenantSteps = [
    'Added by a broker',
    'Filled own details',
    'Booked a visit',
    'Visited a home',
    'Blocked a home',
    'Papers checked',
    'Agreement signed',
    'Move-in money paid',
    'Got the keys',
    'Living there',
  ];
  static const _ownerSteps = [
    'Link sent',
    'Opened the link',
    'Home added',
    'Home shown to tenants',
    'Tenant found',
    'Papers checked',
    'Agreement signed',
    'Fees paid',
    'Keys given',
    'Home rented',
  ];

  List<Json> _steps(List<String> titles, int done, {int skip = -1}) => [
    for (final (i, title) in titles.indexed)
      {
        'title': title,
        'state': i == skip
            ? 'skip'
            : i < done
            ? 'done'
            : i == done
            ? 'now'
            : 'later',
        'atMs': i < done && i != skip
            ? now - (titles.length - i) * 4 * _day
            : 0,
      },
  ];

  List<Json> get _brokerSteps => _steps([
    'Phone or email checked',
    'Name and details',
    'Approved by TrustKeyper',
    'Bank added',
    'First home added',
    'First owner added',
    'First tenant added',
    'First visit done',
    'First money received',
    'First tenant moved in',
  ], 8);

  Json get _deal => {
    'id': 'd0',
    'brokerUid': 'b0',
    'brokerName': 'Ravi Demo',
    'home': 'Green Park 12',
    'tenantName': 'Kiran Sample',
    'ownerName': 'Omar Demo',
    'stage': 'Agreement signed',
    'stageNo': 5,
    'waitingFor': 'owner',
    'rentRupees': 32000,
    'depositRupees': 64000,
    'tokenRupees': 5000,
    'createdMs': now - 9 * _day,
    'lastMs': now - 2 * _day,
  };

  void _seed() {
    Json person(
      String id,
      String role,
      String name,
      String group,
      int done,
      String step,
      String broker, {
      String home = '',
      int late = 0,
      String rent = '',
    }) => {
      'id': id,
      'role': role,
      'uid': id == 't0' ? 'login-t0' : '',
      'name': name,
      'phone': '90000001${id.hashCode.abs() % 90 + 10}',
      'group': group,
      'step': step,
      'next': done >= 10
          ? ''
          : (role == 'tenant' ? _tenantSteps : _ownerSteps)[done],
      'stepsDone': done,
      'stepsTotal': 10,
      'brokerUids': [broker],
      'brokerName': _find(broker)['name'],
      'home': home,
      'homes': home.isEmpty ? 0 : 1,
      'lateMonths': late,
      'rentState': rent,
      'createdMs': now - 40 * _day,
      'lastMs': now - done * _day,
      'journey': _steps(
        role == 'tenant' ? _tenantSteps : _ownerSteps,
        done,
        skip: role == 'tenant' ? 1 : -1,
      ),
    };
    people.addAll([
      person(
        't0',
        'tenant',
        'Nisha Sample',
        'living',
        10,
        'Living there',
        'b0',
        home: 'Lake View 4',
        late: 2,
        rent: 'late',
      ),
      person(
        't1',
        'tenant',
        'Dev Sample',
        'living',
        10,
        'Living there',
        'b1',
        home: 'Hill Side 7',
        rent: 'paid',
      ),
      person(
        't2',
        'tenant',
        'Kiran Sample',
        'moving',
        6,
        'Agreement signed',
        'b0',
        home: 'Green Park 12',
      ),
      person(
        't3',
        'tenant',
        'Sana Sample',
        'looking',
        2,
        'Filled own details',
        'b1',
      ),
      person(
        'o0',
        'owner',
        'Omar Demo',
        'renting',
        10,
        'Home rented',
        'b0',
        home: 'Lake View 4',
        late: 2,
        rent: 'late',
      ),
      person('o1', 'owner', 'Farah Demo', 'invited', 1, 'Link sent', 'b0'),
    ]);
    final today = DateTime.fromMillisecondsSinceEpoch(now, isUtc: true);
    String month(int back) {
      final d = DateTime(today.year, today.month - back);
      return '${d.year}-${d.month.toString().padLeft(2, '0')}';
    }

    for (final (i, states) in [
      ['late', 'late', 'paid', 'paid'],
      ['paid', 'paid', 'part'],
    ].indexed) {
      rents.add({
        'id': 'rent$i',
        'brokerUid': 'b$i',
        'brokerName': _find('b$i')['name'],
        'home': ['Lake View 4', 'Hill Side 7'][i],
        'tenantId': 't$i',
        'tenantName': ['Nisha Sample', 'Dev Sample'][i],
        'ownerId': i == 0 ? 'o0' : '',
        'ownerName': i == 0 ? 'Omar Demo' : '',
        'rentRupees': [28000, 21000][i],
        'rentDay': 1,
        'brokerCollects': i == 0,
        'endsMs': now + 200 * _day,
        'lateMonths': states.where((s) => s == 'late').length,
        'missingRupees': [56000, 9000][i],
        'months': [
          for (final (back, state) in states.indexed)
            {
              'month': month(back),
              'state': state,
              'amountRupees': state == 'paid'
                  ? [28000, 21000][i]
                  : state == 'part'
                  ? 12000
                  : 0,
              'atMs': state == 'late' ? 0 : now - back * 30 * _day,
              'ownerPaidMs': state == 'paid' && back == 3 ? now - 80 * _day : 0,
            },
        ],
      });
    }
    signups.addAll([
      {
        'uid': 'b3',
        'role': 'broker',
        'name': 'Tara Sample',
        'phone': '9000000004',
        'approval': 'pending',
        'createdMs': now - _day,
        'stuckAt': 'Approved by TrustKeyper',
        'stepsDone': 2,
        'steps': _steps([
          'Phone or email checked',
          'Name and details',
          'Approved by TrustKeyper',
          'Bank added',
        ], 2),
      },
      {
        'uid': 'half',
        'role': '',
        'name': '',
        'phone': '9000000044',
        'createdMs': now - 3 * _day,
        'stuckAt': 'Name and details',
        'stepsDone': 1,
        'steps': _steps(['Phone or email checked', 'Name and details'], 1),
      },
    ]);
    homes.addAll([
      for (final (i, state) in [
        'rented',
        'rented',
        'moving',
        'open',
        'hidden',
      ].indexed)
        {
          'id': 'home$i',
          'title': [
            'Lake View 4',
            'Hill Side 7',
            'Green Park 12',
            'Palm Court 3',
            'Old Town 9',
          ][i],
          'area': 'Madhapur, Hyderabad',
          'rentRupees': 20000 + i * 4000,
          'feeRupees': 300,
          'active': state != 'hidden',
          'state': state,
          'brokerUid': i == 1 ? 'b1' : 'b0',
          'brokerName': _find(i == 1 ? 'b1' : 'b0')['name'],
          'ownerId': i == 0 ? 'o0' : '',
          'ownerName': i == 0 ? 'Omar Demo' : '',
          'tenantName': [
            'Nisha Sample',
            'Dev Sample',
            'Kiran Sample',
            '',
            '',
          ][i],
        },
    ]);
  }

  List<Json> get _rentProblems => [
    {
      'id': 'late',
      'kind': 'rent_late',
      'level': 'check',
      'title': 'Rent is late: Nisha Sample',
      'text': '2 months are not marked as paid for Lake View 4.',
      'amountPaise': 5600000,
      'brokerUid': 'b0',
      'brokerName': 'Ravi Demo',
      'personId': 't0',
      'action': 'open_person',
      'canSort': true,
      'mark': 'late',
    },
  ];

  List<Json> _peopleOf(String uid) =>
      people.where((p) => (p['brokerUids'] as List).contains(uid)).toList();
  Json _counts(String uid) {
    final own = _peopleOf(uid);
    int count(bool Function(Json) test) => own.where(test).length;
    return {
      'tenants': count((p) => p['role'] == 'tenant'),
      'owners': count((p) => p['role'] == 'owner'),
      'living': count((p) => p['group'] == 'living'),
      'lateRents': count(
        (p) => p['role'] == 'tenant' && p['lateMonths'] as int > 0,
      ),
      'stuckAt':
          signups.where((s) => s['uid'] == uid).firstOrNull?['stuckAt'] ?? '',
    };
  }

  Json _account(String uid) {
    final b = brokers.where((b) => b['uid'] == uid).firstOrNull ?? {};
    return {
      'uid': uid,
      'hasLogin': true,
      'approval': b.isEmpty
          ? ''
          : b['approval'] ?? (uid == 'b3' ? 'pending' : 'approved'),
      'phone': b['phone'] ?? '9000000100',
      'paused': b['paused'] == true,
      'pausedReason': b['pausedReason'] ?? '',
      'createdMs': now - 60 * _day,
      'lastSeenMs': now,
    };
  }

  Future<PersonPage> person(String id) async {
    final p = people.firstWhere((p) => p['id'] == id);
    final tenant = p['role'] == 'tenant';
    return PersonPage.fromJson({
      'person': p,
      'account': p['uid'] == '' ? null : _account(p['uid']),
      'wants': tenant ? ['Budget: 30000', 'Areas: Madhapur'] : [],
      'rents': rents
          .where((r) => r[tenant ? 'tenantId' : 'ownerId'] == id)
          .toList(),
      'deals': id == 't2' ? [_deal] : [],
      'homes': tenant ? [] : homes.where((h) => h['ownerId'] == id).toList(),
      'records': [
        if (tenant)
          {
            'brokerUid': p['brokerUids'][0],
            'recordId': id,
            'brokerName': p['brokerName'],
            'name': p['name'],
            'phone': p['phone'],
          },
      ],
      'history': [
        {'atMs': now, 'text': 'Visit done: Lake View', 'by': 'broker'},
      ],
    });
  }

  Future<void> saveAccount(
    String uid,
    String action, {
    String reason = '',
    Json changes = const {},
  }) async {
    saved.add((uid, action, reason));
    final b = _find(uid);
    if (action == 'approve') {
      b['approval'] = 'approved';
      signups.removeWhere((s) => s['uid'] == uid);
    }
    if (action == 'reject') b['approval'] = 'rejected';
    if (action == 'pause' || action == 'resume') {
      b['paused'] = action == 'pause';
      b['pausedReason'] = reason;
    }
    b.addAll(changes);
    _log(uid, 'Account changed');
  }

  Future<DeleteCheck> checkDelete(String uid) async =>
      (allowed: blockers.isEmpty, blockers: blockers);

  Future<void> deleteAccount(String uid, String reason) async {
    saved.add((uid, 'delete', reason));
    brokers.removeWhere((b) => b['uid'] == uid);
    signups.removeWhere((s) => s['uid'] == uid);
  }

  Future<void> saveTenant(TenantRecord record, Json? changes) async {
    saved.add((record.recordId, changes == null ? 'remove' : 'tenant', ''));
    final p = people.firstWhere((p) => p['id'] == record.recordId);
    changes == null ? people.remove(p) : p.addAll(changes);
  }
}
