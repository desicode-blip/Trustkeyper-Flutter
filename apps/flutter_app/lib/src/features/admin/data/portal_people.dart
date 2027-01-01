part of 'broker_portal.dart';

List<T> _rows<T>(dynamic v, T Function(Json) build) =>
    List.unmodifiable(_list(v).map((e) => build(_map(e))));

/// One step of somebody's way through TrustKeyper.
/// [state]: done · now · later · skip (never written down).
class JourneyStep {
  final String title, state, text;
  final int atMs;
  JourneyStep.fromJson(Json j)
    : title = _str(j['title']),
      state = _str(j['state']),
      text = _str(j['text']),
      atMs = _int(j['atMs']) ?? 0;
}

/// Somebody whose sign-up is not finished. [role] is empty before they choose.
class SignupRow {
  final String uid, role, name, phone, email, approval, stuckAt;
  final bool paused;
  final int createdMs, lastSeenMs, stepsDone;
  final List<JourneyStep> steps;
  SignupRow.fromJson(Json j)
    : uid = _str(j['uid']),
      role = _str(j['role']),
      name = _str(j['name']),
      phone = _str(j['phone']),
      email = _str(j['email']),
      approval = _str(j['approval']),
      stuckAt = _str(j['stuckAt']),
      paused = j['paused'] == true,
      createdMs = _int(j['createdMs']) ?? 0,
      lastSeenMs = _int(j['lastSeenMs']) ?? 0,
      stepsDone = _int(j['stepsDone']) ?? 0,
      steps = _rows(j['steps'], JourneyStep.fromJson);
}

/// A tenant or an owner, joined from every broker's records.
class PersonRow {
  final String id, role, uid, name, phone, email, group, step, next;
  final String brokerName, home, rentState;
  final List<String> brokerUids;
  final int stepsDone, stepsTotal, homes, visits;
  final int rentRupees, lateMonths, missingRupees, createdMs, lastMs;
  final bool paused;
  final List<JourneyStep> journey;
  PersonRow.fromJson(Json j)
    : id = _str(j['id']),
      role = _str(j['role']),
      uid = _str(j['uid']),
      name = _str(j['name']),
      phone = _str(j['phone']),
      email = _str(j['email']),
      group = _str(j['group']),
      step = _str(j['step']),
      next = _str(j['next']),
      brokerName = _str(j['brokerName']),
      home = _str(j['home']),
      rentState = _str(j['rentState']),
      brokerUids = List.unmodifiable(
        _list(j['brokerUids']).whereType<String>(),
      ),
      stepsDone = _int(j['stepsDone']) ?? 0,
      stepsTotal = _int(j['stepsTotal']) ?? 0,
      homes = _int(j['homes']) ?? 0,
      visits = _int(j['visits']) ?? 0,
      rentRupees = _int(j['rentRupees']) ?? 0,
      lateMonths = _int(j['lateMonths']) ?? 0,
      missingRupees = _int(j['missingRupees']) ?? 0,
      createdMs = _int(j['createdMs']) ?? 0,
      lastMs = _int(j['lastMs']) ?? 0,
      paused = j['paused'] == true,
      journey = _rows(j['journey'], JourneyStep.fromJson);
}

/// One month of rent. [state]: paid · part · due · late.
class RentMonth {
  final String month, state, note;
  final int amountRupees, atMs, ownerPaidMs, ownerRupees;
  final bool feePaid;
  RentMonth.fromJson(Json j)
    : month = _str(j['month']),
      state = _str(j['state']),
      note = _str(j['note']),
      amountRupees = _int(j['amountRupees']) ?? 0,
      atMs = _int(j['atMs']) ?? 0,
      ownerPaidMs = _int(j['ownerPaidMs']) ?? 0,
      ownerRupees = _int(j['ownerRupees']) ?? 0,
      feePaid = j['feePaid'] == true;
}

class RentRow {
  final String id, brokerUid, brokerName, home;
  final String tenantId, tenantName, ownerId, ownerName;
  final int rentRupees, rentDay, endsMs, lateMonths, missingRupees;
  final bool brokerCollects;
  final List<RentMonth> months;
  RentRow.fromJson(Json j)
    : id = _str(j['id']),
      brokerUid = _str(j['brokerUid']),
      brokerName = _str(j['brokerName']),
      home = _str(j['home']),
      tenantId = _str(j['tenantId']),
      tenantName = _str(j['tenantName']),
      ownerId = _str(j['ownerId']),
      ownerName = _str(j['ownerName']),
      rentRupees = _int(j['rentRupees']) ?? 0,
      rentDay = _int(j['rentDay']) ?? 0,
      endsMs = _int(j['endsMs']) ?? 0,
      lateMonths = _int(j['lateMonths']) ?? 0,
      missingRupees = _int(j['missingRupees']) ?? 0,
      brokerCollects = j['brokerCollects'] == true,
      months = _rows(j['months'], RentMonth.fromJson);
  RentMonth? of(String month) =>
      months.where((m) => m.month == month).firstOrNull;
}

/// A home being taken, one of ten steps from token to living there.
class DealRow {
  final String id, brokerUid, brokerName, home, tenantName, ownerName;
  final String stage, ended, waitingFor;
  final int stageNo, rentRupees, depositRupees, tokenRupees, createdMs, lastMs;
  DealRow.fromJson(Json j)
    : id = _str(j['id']),
      brokerUid = _str(j['brokerUid']),
      brokerName = _str(j['brokerName']),
      home = _str(j['home']),
      tenantName = _str(j['tenantName']),
      ownerName = _str(j['ownerName']),
      stage = _str(j['stage']),
      ended = _str(j['ended']),
      waitingFor = _str(j['waitingFor']),
      stageNo = _int(j['stageNo']) ?? 0,
      rentRupees = _int(j['rentRupees']) ?? 0,
      depositRupees = _int(j['depositRupees']) ?? 0,
      tokenRupees = _int(j['tokenRupees']) ?? 0,
      createdMs = _int(j['createdMs']) ?? 0,
      lastMs = _int(j['lastMs']) ?? 0;
}

/// A login and what the office did with it.
class Account {
  final String uid, approval, rejectedReason, pausedReason, closing;
  final String email, phone;
  final bool hasLogin, paused, isAdmin;
  final int createdMs, lastSeenMs;
  Account.fromJson(Json j)
    : uid = _str(j['uid']),
      approval = _str(j['approval']),
      rejectedReason = _str(j['rejectedReason']),
      pausedReason = _str(j['pausedReason']),
      closing = _str(j['closing']),
      email = _str(j['email']),
      phone = _str(j['phone']),
      hasLogin = j['hasLogin'] == true,
      paused = j['paused'] == true,
      isAdmin = j['isAdmin'] == true,
      createdMs = _int(j['createdMs']) ?? 0,
      lastSeenMs = _int(j['lastSeenMs']) ?? 0;
}

/// This tenant in one broker's own list.
class TenantRecord {
  final String brokerUid, recordId, brokerName, name, phone, email;
  TenantRecord.fromJson(Json j)
    : brokerUid = _str(j['brokerUid']),
      recordId = _str(j['recordId']),
      brokerName = _str(j['brokerName']),
      name = _str(j['name']),
      phone = _str(j['phone']),
      email = _str(j['email']);
}

class PersonPage {
  final PersonRow person;
  final Account? account;
  final List<String> wants;
  final List<RentRow> rents;
  final List<DealRow> deals;
  final List<PortalHome> homes;
  final List<TenantRecord> records;
  final List<MoneyRow> money;
  final List<RequestRow> requests;
  final List<Problem> problems;
  final List<HistoryEntry> history;
  PersonPage.fromJson(Json j)
    : person = PersonRow.fromJson(_map(j['person'])),
      account = j['account'] is Map
          ? Account.fromJson(_map(j['account']))
          : null,
      wants = List.unmodifiable(_list(j['wants']).whereType<String>()),
      rents = _rows(j['rents'], RentRow.fromJson),
      deals = _rows(j['deals'], DealRow.fromJson),
      homes = _rows(j['homes'], PortalHome.fromJson),
      records = _rows(j['records'], TenantRecord.fromJson),
      money = _rows(j['money'], MoneyRow.fromJson),
      requests = _rows(j['requests'], RequestRow.fromJson),
      problems = _rows(j['problems'], Problem.fromJson),
      history = _rows(j['history'], HistoryEntry.fromJson);
}

typedef DeleteCheck = ({bool allowed, List<String> blockers});
