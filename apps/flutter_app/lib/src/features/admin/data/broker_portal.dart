import 'package:cloud_functions/cloud_functions.dart';

part 'portal_people.dart';

typedef Json = Map<String, dynamic>;
dynamic _deep(dynamic v) => v is Map
    ? {for (final e in v.entries) e.key.toString(): _deep(e.value)}
    : v is List
    ? v.map(_deep).toList()
    : v;
Json _map(dynamic v) => v is Json ? v : {};
List _list(dynamic v) => v is List ? v : [];
int? _int(dynamic v) => v is num ? v.toInt() : null;
String _str(dynamic v) => v is String ? v : '';

class Overview {
  final String mode;
  final int nowMs;
  final bool canMoveMoney;
  final Json commissionDefaults;
  final int? commissionRevision;
  final List<String> truncated;
  final Totals totals;
  final List<BrokerRow> brokers;
  final List<MoneyRow> money;
  final List<RequestRow> requests;
  final List<Problem> problems;
  final List<SignupRow> signups;
  final List<PersonRow> people;
  final List<RentRow> rents;
  final List<PortalHome> homes;
  Overview.fromJson(Json j)
    : mode = _str(j['mode']),
      nowMs = _int(j['nowMs']) ?? 0,
      canMoveMoney = j['canMoveMoney'] == true,
      commissionDefaults = _map(j['commissionDefaults']),
      commissionRevision = _int(j['commissionRevision']),
      truncated = List.unmodifiable(_list(j['truncated']).whereType<String>()),
      totals = Totals.fromJson(_map(j['totals'])),
      brokers = List.unmodifiable(
        _list(j['brokers']).map((e) => BrokerRow.fromJson(_map(e))),
      ),
      money = List.unmodifiable(
        _list(j['money']).map((e) => MoneyRow.fromJson(_map(e))),
      ),
      signups = _rows(j['signups'], SignupRow.fromJson),
      people = _rows(j['people'], PersonRow.fromJson),
      rents = _rows(j['rents'], RentRow.fromJson),
      homes = _rows(j['homes'], PortalHome.fromJson),
      requests = List.unmodifiable(
        _list(j['requests']).map((e) => RequestRow.fromJson(_map(e))),
      ),
      problems = List.unmodifiable(
        _list(j['problems']).map((e) => Problem.fromJson(_map(e))),
      );
}

class Totals {
  final int paidPaise;
  final int? feePaise;
  final int feeUnknown;
  final int brokersGetPaise;
  final int sentPaise;
  final int waitingPaise;
  final int returnedPaise;
  final int keptPaise;
  Totals.fromJson(Json j)
    : paidPaise = _int(j['paidPaise']) ?? 0,
      feePaise = _int(j['feePaise']),
      feeUnknown = _int(j['feeUnknown']) ?? 0,
      brokersGetPaise = _int(j['brokersGetPaise']) ?? 0,
      sentPaise = _int(j['sentPaise']) ?? 0,
      waitingPaise = _int(j['waitingPaise']) ?? 0,
      returnedPaise = _int(j['returnedPaise']) ?? 0,
      keptPaise = _int(j['keptPaise']) ?? 0;
}

class BrokerRow {
  final String uid;
  final String name;
  final String phone;
  final String email;
  final String city;
  final List<String> areas;
  final String rera;
  final String kind;
  final String note;
  final Json commissionRates;
  final bool commissionCustom;
  final bool moneyPaused;
  final String moneyPausedReason;
  final bool bookingsStopped;
  final String bookingsStoppedReason;
  final bool missing, paused;
  final String stuckAt;
  final int tenants, owners, living, managed, lateRents;
  final BankStatus bank;
  final int homes;
  final int activeHomes;
  final int visits;
  final int visitsDone;
  final int visitsUpcoming;
  final int visitsCancelled;
  final int visitsNoShow;
  final int earnedPaise;
  final int sentPaise;
  final int waitingPaise;
  final int papers;
  final int problems;
  final int urgent;
  final int lastActiveMs;
  BrokerRow.fromJson(Json j)
    : uid = _str(j['uid']),
      name = _str(j['name']),
      phone = _str(j['phone']),
      email = _str(j['email']),
      city = _str(j['city']),
      areas = List.unmodifiable(_list(j['areas']).whereType<String>()),
      rera = _str(j['rera']),
      kind = _str(j['kind']),
      note = _str(j['note']),
      commissionRates = _map(j['commissionRates']),
      commissionCustom = j['commissionCustom'] == true,
      moneyPaused = j['moneyPaused'] == true,
      moneyPausedReason = _str(j['moneyPausedReason']),
      bookingsStopped = j['bookingsStopped'] == true,
      bookingsStoppedReason = _str(j['bookingsStoppedReason']),
      missing = j['missing'] == true,
      paused = j['paused'] == true,
      stuckAt = _str(j['stuckAt']),
      tenants = _int(j['tenants']) ?? 0,
      owners = _int(j['owners']) ?? 0,
      living = _int(j['living']) ?? 0,
      managed = _int(j['managed']) ?? 0,
      lateRents = _int(j['lateRents']) ?? 0,
      bank = BankStatus.fromJson(_map(j['bank'])),
      homes = _int(j['homes']) ?? 0,
      activeHomes = _int(j['activeHomes']) ?? 0,
      visits = _int(j['visits']) ?? 0,
      visitsDone = _int(j['visitsDone']) ?? 0,
      visitsUpcoming = _int(j['visitsUpcoming']) ?? 0,
      visitsCancelled = _int(j['visitsCancelled']) ?? 0,
      visitsNoShow = _int(j['visitsNoShow']) ?? 0,
      earnedPaise = _int(j['earnedPaise']) ?? 0,
      sentPaise = _int(j['sentPaise']) ?? 0,
      waitingPaise = _int(j['waitingPaise']) ?? 0,
      papers = _int(j['papers']) ?? 0,
      problems = _int(j['problems']) ?? 0,
      urgent = _int(j['urgent']) ?? 0,
      lastActiveMs = _int(j['lastActiveMs']) ?? 0;
}

class BankStatus {
  final String state;
  final String summary;
  final String mark;
  BankStatus.fromJson(Json j)
    : state = _str(j['state']),
      summary = _str(j['summary']),
      mark = _str(j['mark']);
}

class MoneyRow {
  final String id;
  final String purpose;
  final String brokerUid;
  final String brokerName;
  final String customerName;
  final String home;
  final int atMs;
  final int paidPaise;
  final int? feePaise;
  final int returnedPaise;
  final int? keptPaise;
  final int? commissionBps, commissionPaise, brokerShareBps;
  final int brokerGetsPaise;
  final int sentPaise;
  final String stage;
  final String invoiceId;
  final List<Payout> payouts;
  final String paymentId;
  final String orderId;
  final String refundId;
  final String visitStatus, brokerAbsence, refundStatus;
  final int penaltyAppliedPaise;
  MoneyRow.fromJson(Json j)
    : id = _str(j['id']),
      purpose = _str(j['purpose']),
      brokerUid = _str(j['brokerUid']),
      brokerName = _str(j['brokerName']),
      customerName = _str(j['customerName']),
      home = _str(j['home']),
      atMs = _int(j['atMs']) ?? 0,
      paidPaise = _int(j['paidPaise']) ?? 0,
      feePaise = _int(j['feePaise']),
      returnedPaise = _int(j['returnedPaise']) ?? 0,
      keptPaise = _int(j['keptPaise']),
      commissionBps = _int(j['commissionBps']),
      commissionPaise = _int(j['commissionPaise']),
      brokerShareBps = _int(j['brokerShareBps']),
      brokerGetsPaise = _int(j['brokerGetsPaise']) ?? 0,
      sentPaise = _int(j['sentPaise']) ?? 0,
      stage = _str(j['stage']),
      invoiceId = _str(j['invoiceId']),
      payouts = List.unmodifiable(
        _list(j['payouts']).map((e) => Payout.fromJson(_map(e))),
      ),
      paymentId = _str(j['paymentId']),
      orderId = _str(j['orderId']),
      refundId = _str(j['refundId']),
      brokerAbsence = _str(j['brokerAbsence']),
      refundStatus = _str(j['refundStatus']),
      penaltyAppliedPaise = _int(j['penaltyAppliedPaise']) ?? 0,
      visitStatus = _str(j['visitStatus']);
}

class Payout {
  final String lineId;
  final String toUid;
  final String toName;
  final String role;
  final int amountPaise;
  final String stage;
  Payout.fromJson(Json j)
    : lineId = _str(j['lineId']),
      toUid = _str(j['toUid']),
      toName = _str(j['toName']),
      role = _str(j['role']),
      amountPaise = _int(j['amountPaise']) ?? 0,
      stage = _str(j['stage']);
}

class RequestRow {
  final String id;
  final String type;
  final String brokerUid;
  final String brokerName;
  final String who;
  final String phone;
  final String home;
  final int atMs;
  final int createdMs;
  final String status;
  RequestRow.fromJson(Json j)
    : id = _str(j['id']),
      type = _str(j['type']),
      brokerUid = _str(j['brokerUid']),
      brokerName = _str(j['brokerName']),
      who = _str(j['who']),
      phone = _str(j['phone']),
      home = _str(j['home']),
      atMs = _int(j['atMs']) ?? 0,
      createdMs = _int(j['createdMs']) ?? 0,
      status = _str(j['status']);
}

class Problem {
  final String id;
  final String kind;
  final String level;
  final String title;
  final String text;
  final int? amountPaise;
  final String brokerUid;
  final String brokerName;
  final String moneyId;
  final String invoiceId;
  final String lineId;
  final String personId;
  final String action;
  final bool canSort;
  final String mark;
  final int sinceMs;
  final ProblemNote? note;
  final bool sorted;
  Problem.fromJson(Json j)
    : id = _str(j['id']),
      kind = _str(j['kind']),
      level = _str(j['level']),
      title = _str(j['title']),
      text = _str(j['text']),
      amountPaise = _int(j['amountPaise']),
      brokerUid = _str(j['brokerUid']),
      brokerName = _str(j['brokerName']),
      moneyId = _str(j['moneyId']),
      invoiceId = _str(j['invoiceId']),
      lineId = _str(j['lineId']),
      personId = _str(j['personId']),
      action = _str(j['action']),
      canSort = j['canSort'] == true,
      mark = _str(j['mark']),
      sinceMs = _int(j['sinceMs']) ?? 0,
      note = j['note'] == null ? null : ProblemNote.fromJson(_map(j['note'])),
      sorted = j['sorted'] == true;
}

class ProblemNote {
  final String text;
  final String by;
  final int atMs;
  ProblemNote.fromJson(Json j)
    : text = _str(j['text']),
      by = _str(j['by']),
      atMs = _int(j['atMs']) ?? 0;
}

class BrokerPage {
  final BrokerRow broker;
  final List<MoneyRow> money;
  final List<RequestRow> requests;
  final List<Problem> problems;
  final List<PortalHome> homes;
  final List<Bank> banks;
  final List<Paper> papers;
  final List<HistoryEntry> history;
  final Account account;
  final List<JourneyStep> journey;
  final List<PersonRow> people;
  final List<RentRow> rents;
  final List<DealRow> deals;
  BrokerPage.fromJson(Json j)
    : broker = BrokerRow.fromJson(_map(j['broker'])),
      account = Account.fromJson(_map(j['account'])),
      journey = _rows(j['journey'], JourneyStep.fromJson),
      people = _rows(j['people'], PersonRow.fromJson),
      rents = _rows(j['rents'], RentRow.fromJson),
      deals = _rows(j['deals'], DealRow.fromJson),
      money = List.unmodifiable(
        _list(j['money']).map((e) => MoneyRow.fromJson(_map(e))),
      ),
      requests = List.unmodifiable(
        _list(j['requests']).map((e) => RequestRow.fromJson(_map(e))),
      ),
      problems = List.unmodifiable(
        _list(j['problems']).map((e) => Problem.fromJson(_map(e))),
      ),
      homes = List.unmodifiable(
        _list(j['homes']).map((e) => PortalHome.fromJson(_map(e))),
      ),
      banks = List.unmodifiable(
        _list(j['banks']).map((e) => Bank.fromJson(_map(e))),
      ),
      papers = List.unmodifiable(
        _list(j['papers']).map((e) => Paper.fromJson(_map(e))),
      ),
      history = List.unmodifiable(
        _list(j['history']).map((e) => HistoryEntry.fromJson(_map(e))),
      );
}

class PortalHome {
  /// On the Homes page only. [state]: open · moving · rented · hidden · empty.
  final String brokerUid, brokerName, ownerId, ownerName, tenantName, state;
  final String id;
  final String title;
  final String area;
  final int rentRupees;
  final int feeRupees;
  final bool active;
  final String photo;
  final bool ownerAdded;
  final int updatedMs;
  PortalHome.fromJson(Json j)
    : id = _str(j['id']),
      brokerUid = _str(j['brokerUid']),
      brokerName = _str(j['brokerName']),
      ownerId = _str(j['ownerId']),
      ownerName = _str(j['ownerName']),
      tenantName = _str(j['tenantName']),
      state = _str(j['state']),
      title = _str(j['title']),
      area = _str(j['area']),
      rentRupees = _int(j['rentRupees']) ?? 0,
      feeRupees = _int(j['feeRupees']) ?? 0,
      active = j['active'] == true,
      photo = _str(j['photo']),
      ownerAdded = j['ownerAdded'] == true,
      updatedMs = _int(j['updatedMs']) ?? 0;
}

class Bank {
  final String kind;
  final String title;
  final String line;
  final String holder;
  final bool main;
  Bank.fromJson(Json j)
    : kind = _str(j['kind']),
      title = _str(j['title']),
      line = _str(j['line']),
      holder = _str(j['holder']),
      main = j['main'] == true;
}

class Paper {
  final String id;
  final String title;
  final String home;
  final int addedMs;
  final bool canOpen;
  Paper.fromJson(Json j)
    : id = _str(j['id']),
      title = _str(j['title']),
      home = _str(j['home']),
      addedMs = _int(j['addedMs']) ?? 0,
      canOpen = j['canOpen'] == true;
}

class HistoryEntry {
  final int atMs;
  final String text;
  final String by;
  final String byName;
  HistoryEntry.fromJson(Json j)
    : atMs = _int(j['atMs']) ?? 0,
      text = _str(j['text']),
      by = _str(j['by']),
      byName = _str(j['byName']);
}

class PortalFile {
  final String name;
  final String contentType;
  final String base64;
  PortalFile.fromJson(Json j)
    : name = _str(j['name']),
      contentType = _str(j['contentType']),
      base64 = _str(j['base64']);
}

abstract interface class BrokerPortalGateway {
  Future<Overview> overview();
  Future<BrokerPage> broker(String uid);
  Future<PersonPage> person(String id);

  /// [action]: edit (with [changes]) · approve · reject · pause · resume.
  Future<void> saveAccount(
    String uid,
    String action, {
    String reason,
    Json changes,
  });
  Future<DeleteCheck> checkDelete(String uid);
  Future<void> deleteAccount(String uid, String reason);

  /// No [changes] removes the tenant from that broker's list.
  Future<void> saveTenant(TenantRecord record, Json? changes);
  Future<void> reviewAbsence(String visitId, bool confirm);
  Future<void> saveCommission(Json changes);
  Future<void> saveBroker(String uid, Json changes);
  Future<void> sortProblem(String id, String mark, String note, bool sorted);
  Future<PortalFile> file(String uid, String documentId);
  Future<void> retryPayout(String invoiceId, String lineId, String requestId);
  Future<void> checkAgain(String invoiceId);
}

class CallableBrokerPortalGateway implements BrokerPortalGateway {
  Future<Json> _call(String name, Json body, {int seconds = 60}) async {
    final result = await FirebaseFunctions.instanceFor(region: 'asia-south1')
        .httpsCallable(
          name,
          options: HttpsCallableOptions(timeout: Duration(seconds: seconds)),
        )
        .call(body);
    return _map(_deep(result.data));
  }

  @override
  Future<Overview> overview() async {
    return Overview.fromJson(await _call('tk2AdminOverview', {}));
  }

  @override
  Future<BrokerPage> broker(String uid) async {
    return BrokerPage.fromJson(await _call('tk2AdminBroker', {'uid': uid}));
  }

  @override
  Future<PersonPage> person(String id) async =>
      PersonPage.fromJson(await _call('tk2AdminPerson', {'id': id}));

  @override
  Future<void> saveAccount(
    String uid,
    String action, {
    String reason = '',
    Json changes = const {},
  }) => _call('tk2AdminSaveAccount', {
    'uid': uid,
    'action': action,
    if (reason.isNotEmpty) 'reason': reason,
    if (changes.isNotEmpty) 'changes': changes,
  });

  @override
  Future<DeleteCheck> checkDelete(String uid) async {
    final answer = await _call('tk2AdminDeleteAccount', {'uid': uid});
    return (
      allowed: answer['canDelete'] == true,
      blockers: _list(answer['blockers']).whereType<String>().toList(),
    );
  }

  @override
  Future<void> deleteAccount(String uid, String reason) async {
    final answer = await _call('tk2AdminDeleteAccount', {
      'uid': uid,
      'confirm': 'DELETE',
      'reason': reason,
    }, seconds: 300);
    if (answer['deleted'] != true) throw StateError('Not confirmed.');
  }

  @override
  Future<void> saveTenant(TenantRecord record, Json? changes) =>
      _call('tk2AdminSaveTenant', {
        'brokerUid': record.brokerUid,
        'recordId': record.recordId,
        if (changes == null) 'remove': true else 'changes': changes,
      });

  @override
  Future<void> reviewAbsence(String visitId, bool confirm) async {
    final result = await _call('tk2CancelVisit', {
      'visitId': visitId,
      'status': confirm ? 'confirmBrokerAbsent' : 'rejectBrokerAbsent',
    });
    if (result['reviewed'] != true)
      throw StateError('Check the latest visit status.');
  }

  @override
  Future<void> saveCommission(Json changes) async {
    final result = await _call('tk2AdminSaveCommission', changes);
    if (result['saved'] != true) {
      throw StateError('Commission was not confirmed.');
    }
  }

  @override
  Future<void> saveBroker(String uid, Json changes) async {
    await _call('tk2AdminSaveBroker', {'uid': uid, 'changes': changes});
  }

  @override
  Future<void> sortProblem(
    String id,
    String mark,
    String note,
    bool sorted,
  ) async {
    await _call('tk2AdminSortProblem', {
      'id': id,
      'mark': mark,
      'note': note,
      'sorted': sorted,
    });
  }

  @override
  Future<PortalFile> file(String uid, String documentId) async {
    return PortalFile.fromJson(
      await _call('tk2AdminFile', {'uid': uid, 'documentId': documentId}),
    );
  }

  @override
  Future<void> retryPayout(
    String invoiceId,
    String lineId,
    String requestId,
  ) async {
    await _call('tk2FinanceRetryTransfer', {
      'invoiceId': invoiceId,
      'lineId': lineId,
      'requestId': requestId,
    });
  }

  @override
  Future<void> checkAgain(String invoiceId) async {
    await _call('tk2FinanceProcess', {'invoiceId': invoiceId});
  }
}
