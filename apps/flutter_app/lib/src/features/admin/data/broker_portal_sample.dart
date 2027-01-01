import 'dart:convert';
import 'package:cloud_functions/cloud_functions.dart';
import 'broker_portal.dart';

part 'portal_people_sample.dart';

class SampleBrokerPortalGateway
    with _SamplePeople
    implements BrokerPortalGateway {
  int _revision = 0;
  Json? _defaultRates;
  final bool canMoveMoney;
  @override
  final List<Json> brokers = [];
  final List<Json> money = [], requests = [], problems = [], history = [];
  @override
  final int now;
  SampleBrokerPortalGateway({this.canMoveMoney = true, DateTime? now})
    : now = (now ?? DateTime.now()).millisecondsSinceEpoch {
    for (int i = 0; i < 5; i++) {
      brokers.add({
        'uid': 'b$i',
        'name': ['Ravi Demo', 'Maya Sample', 'Ali Demo', 'Tara Sample', ''][i],
        'phone': i == 4 ? '' : '900000000${i + 1}',
        'city': 'Hyderabad',
        'areas': ['Madhapur'],
        'kind': ['staff', 'outside', '', 'outside', ''][i],
        'missing': i == 4,
        'moneyPaused': i == 2,
        'bookingsStopped': i == 3,
        'bank': {
          'state': ['checked', 'unchecked', 'changed', 'none', 'none'][i],
          'summary': i < 3 ? 'Demo Bank · ending 4821' : '',
          'mark': 'bank$i',
        },
        'homes': 1,
        'activeHomes': 1,
        'papers': 1,
        'lastActiveMs': this.now,
      });
    }
    _seed();
    Json link(int i) => {
      'brokerUid': brokers[i % 5]['uid'],
      'brokerName': brokers[i % 5]['name'],
    };
    for (final (i, stage)
        in 'visit_waiting ready paused moving checking failed sent returning return_failed returned no_payout'
            .split(' ')
            .indexed) {
      money.add({
        ...link(i),
        'id': 'm$i',
        'invoiceId': 'inv$i',
        'orderId': 'order$i',
        'paymentId': 'pay$i',
        'stage': stage,
        'purpose': 'visit',
        'home': 'Lake View $i',
        'customerName': 'Guest $i',
        'atMs': this.now - i * 36000000,
        'paidPaise': 30000,
        'feePaise': i == 1 ? null : 708,
        'keptPaise': i == 10 ? 29292 : 0,
        'returnedPaise': i == 9 ? 30000 : 0,
        'brokerGetsPaise': i >= 9 ? 0 : 29292,
        'sentPaise': i == 6 ? 29292 : 0,
        'payouts': [
          {
            'lineId': 'line$i',
            'role': 'broker',
            'amountPaise': i >= 9 ? 0 : 29292,
            'stage': stage,
          },
        ],
      });
    }
    for (int i = 0; i < 20; i++) {
      requests.add({
        ...link(i),
        'id': 'r$i',
        'type': ['visit', 'owner_link', 'tenant_form', 'deal'][i ~/ 5],
        'status': ['booked', 'opened', 'filled', 'open'][i ~/ 5],
        'who': 'Guest $i',
        'home': 'Lake View $i',
        'createdMs': this.now,
        'atMs': i < 5 ? this.now + i * 21600000 : 0,
      });
    }
    const titles = [
      'Money could not be sent',
      'Waiting for the bank',
      'Money is on hold',
      'Two payments',
      'Payment details missing',
      'Money returned after sending',
      'Check who received money',
      'Two charges',
      'Bank raised a question',
      'Check this payment',
      'Money sent during pause',
      'Refund failed',
      'Refund is taking time',
      'Visit missing',
      'Payment needs checking',
      'Visit code missing',
      'Wrong visit code',
      'Early visit code',
      'Money kept',
      'We paid the fee',
      'Payment for a free visit',
      'No bank added',
      'Check account name',
      'Shared bank account',
      'Bank changed',
      'Shared phone',
      'Broker owns this home',
      'Repeat customer',
      'Repeat home',
      'Many cancellations',
      'Home missing',
      'Bookings stopped with visits left',
      'Profile missing',
    ];
    for (final (i, kind)
        in 'payout_failed, payout_checking, payout_blocked, paid_twice, paid_no_payment, returned_after_sent, wrong_person, charged_twice, bank_dispute, needs_review, sent_while_paused, return_failed, return_slow, paid_no_visit, not_queued, code_not_entered, code_wrong, code_early, kept_money, paid_fee_ourselves, free_with_money, no_bank, bank_name, bank_shared, bank_changed, phone_shared, own_home, same_customer, same_home, many_cancels, home_gone, stopped_with_visits, broker_missing'
            .split(', ')
            .indexed) {
      final index = i == 0
          ? 5
          : i == 1
          ? 4
          : i == 32
          ? 4
          : i == 21
          ? 3
          : i == 24
          ? 2
          : i % 11;
      problems.add({
        ...link(index),
        'id': 'p$i',
        'kind': kind,
        'title': titles[i],
        'text': i < 15
            ? 'Check the payment before taking action.'
            : 'Check the details with the broker.',
        'amountPaise': i < 15 ? 30000 : null,
        'moneyId': 'm$index',
        'invoiceId': 'inv$index',
        'lineId': 'line$index',
        'level': i < 6 ? 'urgent' : 'check',
        'action': i == 0
            ? 'retry_payout'
            : i == 1
            ? 'check_again'
            : i < 15
            ? 'open_money'
            : i >= 21 && i <= 24
            ? 'check_bank'
            : i == 25
            ? 'call_broker'
            : i == 26
            ? 'none'
            : 'open_broker',
        'mark': 'mark$i',
        'canSort': i > 1,
        'sorted': i == 30,
        'sinceMs': this.now,
      });
    }
  }
  List<Json> _for(List<Json> rows, String uid) =>
      rows.where((r) => r['brokerUid'] == uid).toList();
  int _sum(List<Json> rows, String key) =>
      rows.fold<int>(0, (n, r) => n + ((r[key] as int?) ?? 0));
  Json _row(Json b) {
    final rows = _for(money, b['uid']),
        issues = _for(problems, b['uid']).where((p) => p['sorted'] != true);
    return {
      ...b,
      'problems': issues.length,
      'urgent': issues.where((p) => p['level'] == 'urgent').length,
      'earnedPaise': _sum(rows, 'brokerGetsPaise'),
      'sentPaise': _sum(rows, 'sentPaise'),
      'waitingPaise': _sum(rows, 'brokerGetsPaise') - _sum(rows, 'sentPaise'),
      ..._counts(b['uid']),
    };
  }

  @override
  Future<Overview> overview() async => Overview.fromJson({
    'mode': 'test',
    'nowMs': now,
    'canMoveMoney': canMoveMoney,
    'commissionRevision': _revision,
    'commissionDefaults': _defaultRates,
    'brokers': brokers.map(_row).toList(),
    'money': money,
    'requests': requests,
    'problems': [..._rentProblems, ...problems],
    'signups': signups,
    'people': people,
    'rents': rents,
    'homes': homes,
    'totals': {
      for (final k in [
        'paidPaise',
        'sentPaise',
        'feePaise',
        'returnedPaise',
        'keptPaise',
      ])
        k: _sum(money, k),
      'feeUnknown': 1,
      'brokersGetPaise': _sum(money, 'brokerGetsPaise'),
      'waitingPaise': _sum(money, 'brokerGetsPaise') - _sum(money, 'sentPaise'),
    },
  });
  @override
  Json _find(String uid) => brokers.firstWhere((b) => b['uid'] == uid);
  @override
  Future<BrokerPage> broker(String uid) async => BrokerPage.fromJson({
    'broker': _row(_find(uid)),
    'account': _account(uid),
    'journey': _brokerSteps,
    'people': _peopleOf(uid),
    'rents': _for(rents, uid),
    'deals': uid == 'b0' ? [_deal] : [],
    'money': _for(money, uid),
    'requests': _for(requests, uid),
    'problems': _for(problems, uid),
    'homes': [
      {
        'title': 'Lake View',
        'area': 'Madhapur',
        'rentRupees': 25000,
        'feeRupees': 300,
        'active': true,
      },
    ],
    'banks': [
      if (_find(uid)['bank']['state'] != 'none')
        {
          'title': 'Demo Bank',
          'line': 'Ending 4821',
          'holder': _find(uid)['name'],
          'main': true,
        },
    ],
    'papers': [
      {
        'id': 'sample',
        'title': 'Sample paper',
        'canOpen': true,
        'addedMs': now,
      },
    ],
    'history': [
      ..._for(history, uid),
      {'by': 'broker', 'text': 'Added Lake View', 'atMs': now},
    ],
  });
  @override
  void _log(String uid, String text) => history.insert(0, {
    'brokerUid': uid,
    'by': 'admin',
    'atMs': DateTime.now().millisecondsSinceEpoch,
    'text': text,
  });
  @override
  Future<void> reviewAbsence(String visitId, bool confirm) async {
    throw StateError(
      'Only a signed-in administrator can review a real report.',
    );
  }

  @override
  Future<void> saveCommission(Json changes) async {
    if (changes['revision'] != _revision) throw StateError('Refresh rates');
    final all = changes['scope'] == 'all';
    final rate = changes['rates'] as Json?;
    if (all) _defaultRates = rate;
    for (final b in brokers) {
      if (all || b['uid'] == changes['uid']) {
        b['commissionCustom'] = !all && rate != null;
        b['commissionRates'] = rate ?? _defaultRates;
      }
    }
    _revision++;
  }

  @override
  Future<void> saveBroker(String uid, Json changes) async {
    final b = _find(uid);
    if (changes['bankChecked'] == true &&
        changes['bankMark'] == b['bank']['mark']) {
      b['bank']['state'] = 'checked';
    }
    for (final k in ['moneyPaused', 'bookingsStopped', 'kind', 'note']) {
      if (changes.containsKey(k)) {
        b[k] = changes[k];
        if (k == 'moneyPaused' || k == 'bookingsStopped') {
          b['${k}Reason'] = changes['reason'] ?? '';
        }
      }
    }
    _log(uid, 'Updated broker details');
  }

  @override
  Future<void> sortProblem(
    String id,
    String mark,
    String note,
    bool sorted,
  ) async {
    final p = problems.firstWhere((p) => p['id'] == id && p['mark'] == mark);
    p['sorted'] = sorted;
    p['note'] = {'text': note, 'by': 'Admin', 'atMs': now};
    _log(p['brokerUid'], note);
  }

  @override
  Future<PortalFile> file(
    String uid,
    String documentId,
  ) async => PortalFile.fromJson({
    'name': 'sample.png',
    'contentType': 'image/png',
    'base64': base64Encode(
      base64Decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=',
      ),
    ),
  });
  void _move(String invoiceId, String stage) {
    if (!canMoveMoney) {
      throw FirebaseFunctionsException(code: 'permission-denied', message: '');
    }
    final row = money.firstWhere((r) => r['invoiceId'] == invoiceId);
    row['stage'] = stage;
    row['payouts'][0]['stage'] = stage;
    if (stage == 'sent') row['sentPaise'] = row['brokerGetsPaise'];
    for (final p in problems.where(
      (p) =>
          p['invoiceId'] == invoiceId &&
          ['retry_payout', 'check_again'].contains(p['action']),
    )) {
      p['sorted'] = true;
    }
    _log(
      row['brokerUid'],
      stage == 'sent' ? 'Bank confirmed payment' : 'Tried sending again',
    );
  }

  @override
  Future<void> retryPayout(
    String invoiceId,
    String lineId,
    String requestId,
  ) async => _move(invoiceId, 'moving');
  @override
  Future<void> checkAgain(String invoiceId) async => _move(invoiceId, 'sent');
}
