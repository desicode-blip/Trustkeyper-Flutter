import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/theme/app_colors.dart';
import '../../broker/presentation/onboarding_widgets.dart';
import '../data/direct_rent.dart';
import 'rent_office.dart';
import 'rent_screen.dart';

/// Built in only with --dart-define=TK_RENT_PREVIEW=true.
const rentPreviewOn = bool.fromEnvironment('TK_RENT_PREVIEW');

const _tenant = '+919000000009';
const _owner = '+919000000001';
const _testOwner = '+919000000002';
const _secondOwner = '+919000000003';

/// Direct rent on one phone, without a server, so it can be tried before it
/// goes to staging. Sample people only. The real rules are on the server
/// (functions/.../direct_rent); this repeats just enough of them to try.
class PreviewRent {
  PreviewRent(this.data);
  Map<String, dynamic> data;
  static const _key = 'rentPreview1';

  static Future<PreviewRent> open() async {
    final saved = (await SharedPreferences.getInstance()).getString(_key);
    if (saved != null) {
      try {
        final world = PreviewRent(jsonDecode(saved) as Map<String, dynamic>);
        world._addSplitHouse();
        return world;
      } catch (_) {}
    }
    return PreviewRent(fresh());
  }

  Future<void> save() async =>
      (await SharedPreferences.getInstance()).setString(_key, jsonEncode(data));

  Future<void> reset() async {
    data = fresh();
    await save();
  }

  static int get now => DateTime.now().millisecondsSinceEpoch;

  /// Through JSON, so new and saved samples have the same loose types.
  static Map<String, dynamic> fresh() =>
      (PreviewRent(jsonDecode(jsonEncode(_samples())) as Map<String, dynamic>)
            .._addSplitHouse())
          .data;

  /// One total for two owners and TrustKeyper. Added to older saved copies too.
  void _addSplitHouse() {
    final leases = data['leases'] as List;
    if (leases.any((row) => (row as Map)['id'] == 'l3')) return;
    Map<String, dynamic> payee(String id, String name, String phone, String upi) => {
      'id': id,
      'type': 'upi',
      'name': name,
      'ownerName': phone == rentUs ? 'TrustKeyper' : name,
      'ownerPhone': phone,
      'upiId': upi,
      'upiKind': 'business',
      'accountKind': 'resident',
      'state': 'active',
      'ownerAnswer': 'yes',
      'summary': '${upi.substring(0, 2)}••••@example',
      'check': {'byName': 'Sample office'},
    };
    final first = (leases.first as Map).cast<String, dynamic>();
    final lease = jsonDecode(
      jsonEncode({
        ...first,
        'id': 'l3',
        'title': 'Sample Villa 7',
        'state': 'active',
        'owners': [
          {'name': 'Sample Owner', 'phone': _owner},
          {'name': 'Second Owner', 'phone': _secondOwner},
        ],
        'tenants': [
          {'name': 'Sample Tenant', 'phone': _tenant},
        ],
        'shares': [
          for (final (phone, name, paise, id) in [
            (_owner, 'Sample Owner', 4500000, 'p31'),
            (_secondOwner, 'Second Owner', 3500000, 'p32'),
            (rentUs, 'TrustKeyper', 1000000, 'p33'),
          ])
            {
              'ownerPhone': phone,
              'ownerName': name,
              'amountPaise': paise,
              'payeeId': id,
            },
        ],
      }),
    ) as Map<String, dynamic>;
    (data['payees'] as List).addAll([
      payee('p31', 'Sample Owner', _owner, 'sample.villa@example'),
      payee('p32', 'Second Owner', _secondOwner, 'second.owner@example'),
      payee('p33', 'Sample TrustKeyper', rentUs, 'sample.trustkeyper@example'),
    ]);
    leases.insert(0, lease);
    (data['invoices'] as List).insertAll(0, _months(lease));
  }

  static Map<String, dynamic> _samples() {
    final day = DateTime.now();
    String iso(DateTime d) =>
        '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
    Map<String, dynamic> lease(
      String id,
      String title,
      String owner,
      String name,
      int amount,
      String payee,
    ) => {
      'id': id,
      'title': title,
      'state': 'active',
      'dueDay': 5,
      'startDate': iso(DateTime(day.year, day.month)),
      'endDate': iso(DateTime(day.year, day.month + 11, 0)),
      'owners': [
        {'name': name, 'phone': owner},
      ],
      'tenants': [
        {'name': 'Sample Tenant', 'phone': _tenant},
      ],
      'shares': [
        {
          'ownerPhone': owner,
          'ownerName': name,
          'amountPaise': amount,
          'payeeId': payee,
        },
      ],
    };
    final leases = [
      lease('l1', 'Sample Heights 101', _owner, 'Sample Owner', 7500000, 'p1'),
      lease('l2', '₹1 test house', _testOwner, 'Test Owner', 100, ''),
    ];
    return {
      'config': {'enabled': true, 'personalLinks': false},
      'payees': [
        {
          'id': 'p1',
          'type': 'upi',
          'name': 'Sample Owner',
          'ownerName': 'Sample Owner',
          'ownerPhone': _owner,
          // Not a real bank handle, so no UPI app can send money to it.
          'upiId': 'sample.owner@example',
          'upiKind': 'business',
          'accountKind': 'resident',
          'state': 'active',
          'ownerAnswer': 'yes',
          'summary': 'sa••••@example',
          'check': {'byName': 'Sample office'},
        },
      ],
      'leases': leases,
      'invoices': [for (final row in leases) ..._months(row)],
      'history': <dynamic>[],
      'references': <String, dynamic>{},
      'seq': 1,
    };
  }

  static List<Map<String, dynamic>> _months(Map<String, dynamic> lease) {
    final month = '${lease['startDate']}'.substring(0, 7);
    final current = DateTime.now();
    final shown =
        month.compareTo(
              '${current.year}-${current.month.toString().padLeft(2, '0')}',
            ) <
            0
        ? '${current.year}-${current.month.toString().padLeft(2, '0')}'
        : month;
    return [
      for (final share in lease['shares'] as List)
        {
          'id': '${lease['id']}-${share['ownerPhone']}-$shown',
          'leaseId': lease['id'],
          'month': shown,
          'dueDate': '$shown-${'${lease['dueDay']}'.padLeft(2, '0')}',
          'title': lease['title'],
          'amountPaise': share['amountPaise'],
          'ownerPhone': share['ownerPhone'],
          'ownerName': share['ownerName'],
          'kind': share['ownerPhone'] == rentUs ? 'fee' : 'rent',
          'tenantPhones': [for (final t in lease['tenants'] as List) t['phone']],
          'payeeId': share['payeeId'],
          'payeeChangedAtMs': 0,
          'attempts': <dynamic>[],
        },
    ];
  }

  RentGateway as(String phone, String role) => _PreviewGateway(this, phone, role);
}

Never _stop(String message) => throw RentFailure(message);

class _PreviewGateway implements RentGateway {
  _PreviewGateway(this.world, this.phone, this.role);
  final PreviewRent world;
  final String phone, role;

  List<Map<String, dynamic>> rows(String key) =>
      (world.data[key] as List).cast<Map<String, dynamic>>();
  Map<String, dynamic>? find(String key, Object? id) =>
      rows(key).where((row) => row['id'] == id).firstOrNull;
  bool get enabled => (world.data['config'] as Map)['enabled'] == true;
  String next(String prefix) {
    world.data['seq'] = (world.data['seq'] as int) + 1;
    return '$prefix${world.data['seq']}';
  }

  void log(
    String action, {
    Map<String, dynamic>? invoice,
    int amount = 0,
    String detail = '',
  }) => (world.data['history'] as List).insert(0, {
    'action': action,
    'atMs': PreviewRent.now,
    'byRole': role,
    'byName': '',
    'title': invoice?['title'] ?? '',
    'month': invoice?['month'] ?? '',
    'amountPaise': amount,
    'detail': detail,
  });

  List<Map<String, dynamic>> attempts(Map<String, dynamic> invoice) =>
      (invoice['attempts'] as List).cast<Map<String, dynamic>>();

  int sum(Map<String, dynamic> invoice, String state) => attempts(invoice)
      .where((row) => row['state'] == state)
      .fold(
        0,
        (sum, row) =>
            sum +
            (state == 'confirmed' ? row['receivedPaise'] : row['amountPaise'])
                as int,
      );

  Map<String, dynamic> view(Map<String, dynamic> invoice, String as) {
    final all = attempts(invoice);
    final total = invoice['amountPaise'] as int;
    final confirmed = sum(invoice, 'confirmed');
    final awaiting = sum(invoice, 'awaiting');
    final disputed = sum(invoice, 'disputed');
    final open = all.where((row) => row['state'] == 'initiated').firstOrNull;
    final left =
        total - confirmed - awaiting - disputed - (open?['amountPaise'] as int? ?? 0);
    final payee = find('payees', invoice['payeeId']);
    final state = confirmed >= total
        ? 'paid'
        : disputed > 0
        ? 'disputed'
        : awaiting > 0
        ? 'awaiting_confirmation'
        : open != null
        ? 'payment_initiated'
        : confirmed > 0
        ? 'partly_paid'
        : 'due';
    final business = payee?['upiKind'] == 'business';
    return {
      ...invoice,
      'role': as,
      'state': state,
      'confirmedPaise': confirmed,
      'awaitingPaise': awaiting,
      'disputedPaise': disputed,
      'leftPaise': left < 0 ? 0 : left,
      'verification': state != 'paid'
          ? ''
          : all.any((row) => row['confirmedSource'] == 'owner_told_office')
          ? 'owner_told_office'
          : invoice['kind'] == 'fee'
          ? 'office_confirmed'
          : 'owner_confirmed',
      'openAttemptId': open?['id'] ?? '',
      'lastResult':
          all.isNotEmpty && ['failed', 'cancelled'].contains(all.first['state'])
          ? all.first['state']
          : '',
      'payeeReady': payee?['state'] == 'active',
      'overdue':
          state != 'paid' &&
          DateTime.parse(
            '${invoice['dueDate']}',
          ).add(const Duration(days: 1)).isBefore(DateTime.now()),
      'payTo': as == 'office'
          ? payee == null
                ? ''
                : '${payee['name']} · ${payee['summary']}'
          : payee == null
          ? null
          : {
              ...payee,
              'mark': payee['id'],
              'prefilled':
                  payee['type'] == 'upi' &&
                  (business ||
                      (world.data['config'] as Map)['personalLinks'] == true),
            },
      'problems': [
        if (state != 'paid' && payee == null) 'no_payee',
        if (state != 'paid' && payee != null && payee['state'] != 'active')
          'payee_stopped',
        if (disputed > 0) 'not_received',
        if (confirmed > total) 'paid_too_much',
        for (final issue in {for (final row in all) row['issue']})
          if (['duplicate_reference', 'different_amount'].contains(issue)) issue,
      ],
    };
  }

  Map<String, dynamic> newPayee(
    Map<String, dynamic> data,
    String owner,
    String name,
  ) {
    final qr = Uri.tryParse('${data['qrText'] ?? ''}');
    final code = qr?.queryParameters['mc'] ?? '';
    final upi = data['type'] == 'upi';
    final number = upi ? '' : '${(data['bank'] as Map)['number']}';
    final id = '${data['upiId'] ?? ''}';
    return {
      'id': next('p'),
      'type': data['type'],
      'name': data['name'],
      'ownerName': name,
      'ownerPhone': owner,
      'upiId': id,
      'upiKind': data['upiKind'] ?? '',
      'merchantCode': RegExp(r'^\d{4}$').hasMatch(code) && code != '0000'
          ? code
          : '',
      'bank': data['bank'] ?? <String, dynamic>{},
      'accountKind': data['accountKind'],
      'fromQr': data['qrText'] != null,
      'state': 'pending',
      'ownerAnswer': role == 'owner' ? 'yes' : '',
      'createdAtMs': PreviewRent.now,
      'summary': upi
          ? '${id.substring(0, 2)}••••@${id.split('@').last}'
          : '••••${number.substring(number.length - 4)}',
      'check': <String, dynamic>{},
    };
  }

  bool claim(String value, String attempt) {
    final used = world.data['references'] as Map;
    if (used[value] != null && used[value] != attempt) return false;
    used[value] = attempt;
    return true;
  }

  @override
  Future<RentData> call(
    String action, [
    Map<String, dynamic> data = const {},
  ]) async {
    await Future<void>.delayed(const Duration(milliseconds: 250));
    final result = RentData(
      jsonDecode(jsonEncode(_answer(action, data))) as Map,
    );
    await world.save();
    return result;
  }

  Map<String, dynamic> _answer(String action, Map<String, dynamic> data) {
    final invoices = rows('invoices');
    switch (action) {
      case 'Home':
        final mine = [
          for (final row in invoices)
            if (role == 'owner'
                ? row['ownerPhone'] == phone
                : (row['tenantPhones'] as List).contains(phone))
              view(row, role),
        ];
        return {
          'enabled': enabled,
          'dailyLimitPaise': 10000000,
          'isTenant': role == 'tenant',
          'isOwner': role == 'owner',
          'invoices': [
            for (final row in mine)
              {
                ...row,
                'attempts': [
                  for (final item in row['attempts'] as List)
                    {...item as Map, 'payTo': item['payToName']},
                ],
              },
          ],
          'homes': [
            if (role == 'owner')
              for (final row in rows('leases'))
                {
                  'title': row['title'],
                  'payees': [
                    for (final share in row['shares'] as List)
                      if (share['ownerPhone'] == phone) share['payeeId'],
                  ],
                },
          ],
          'payees': [
            if (role == 'owner')
              for (final row in rows('payees'))
                if (row['ownerPhone'] == phone) row,
          ],
        };
      case 'ProposePayee':
        final name = invoices.firstWhere(
          (row) => row['ownerPhone'] == phone,
        )['ownerName'];
        (world.data['payees'] as List).add(newPayee(data, phone, '$name'));
        log('payee_added');
      case 'AdminAddPayee':
        (world.data['payees'] as List).add(
          newPayee(data, '${data['ownerPhone']}', '${data['ownerName']}'),
        );
        log('payee_added');
      case 'AnswerPayee':
        final row = find('payees', data['payeeId'])!;
        row['ownerAnswer'] = data['correct'] == true ? 'yes' : 'no';
        row['answerNote'] = data['note'] ?? '';
        if (data['correct'] != true) row['state'] = 'stopped';
        log(data['correct'] == true ? 'payee_agreed' : 'payee_stopped');
      case 'Begin':
        return _begin(data);
      case 'Report':
        return _report(data);
      case 'Confirm':
        final (invoice, attempt) = _payment(data['attemptId']);
        final received = data['received'] == true;
        _settle(
          invoice,
          attempt,
          received,
          received ? data['amountPaise'] as int : 0,
          'owner_confirmed',
        );
      case 'AdminOverview':
        return {
          'config': world.data['config'],
          'invoices': [for (final row in invoices) view(row, 'office')],
          'leases': rows('leases'),
          'payees': rows('payees'),
          'homesToAdd': <dynamic>[],
          'history': rows('history'),
        };
      case 'AdminSettings':
        world.data['config'] = {
          'enabled': data['enabled'],
          'personalLinks': data['personalLinks'],
        };
        log('settings', detail: '${data['note']}');
      case 'AdminSaveHome':
        return _saveHome(data);
      case 'AdminEndHome':
        find('leases', data['leaseId'])!['state'] = 'ended';
        log('home_ended', detail: '${data['note']}');
      case 'AdminCheckPayee':
        final row = find('payees', data['payeeId'])!;
        if (data['approve'] != true) {
          row['state'] = row['state'] == 'pending' ? 'refused' : 'stopped';
          log('payee_refused', detail: '${data['note']}');
          break;
        }
        if ('${data['confirmName']}'.toLowerCase() !=
            '${row['name']}'.toLowerCase()) {
          _stop('The name you typed is different. Check it again.');
        }
        row['state'] = 'active';
        row['check'] = {'byName': 'Sample office'};
        for (final lease in rows('leases')) {
          for (final share in lease['shares'] as List) {
            if (share['ownerPhone'] == row['ownerPhone'] &&
                share['payeeId'] == '') {
              share['payeeId'] = row['id'];
            }
          }
        }
        for (final invoice in invoices) {
          if (invoice['ownerPhone'] == row['ownerPhone'] &&
              invoice['payeeId'] == '') {
            invoice['payeeId'] = row['id'];
          }
        }
        log('payee_approved', detail: '${data['note']}');
      case 'AdminUsePayee':
        final row = find('payees', data['payeeId'])!;
        int kept = 0;
        for (final id in data['leaseIds'] as List) {
          for (final share in find('leases', id)!['shares'] as List) {
            if (share['ownerPhone'] == row['ownerPhone']) {
              share['payeeId'] = row['id'];
            }
          }
          for (final invoice in invoices) {
            if (data['moveUnpaid'] != true ||
                invoice['leaseId'] != id ||
                invoice['ownerPhone'] != row['ownerPhone'] ||
                invoice['payeeId'] == row['id']) {
              continue;
            }
            final now = view(invoice, 'office');
            if (now['state'] == 'paid') continue;
            if (now['openAttemptId'] != '' ||
                now['awaitingPaise'] != 0 ||
                now['disputedPaise'] != 0) {
              kept++;
              continue;
            }
            invoice['payeeId'] = row['id'];
            invoice['payeeChangedAtMs'] = PreviewRent.now;
          }
        }
        log('payee_used', detail: '${row['summary']}');
        return {'keptMonths': kept};
      case 'AdminSortPayment':
        final (invoice, attempt) = _payment(data['attemptId']);
        switch (data['action']) {
          case 'ask_again':
            attempt['state'] = 'awaiting';
          case 'not_paid':
            attempt['state'] = 'failed';
          case 'undo' || 'not_received':
            attempt['state'] = 'disputed';
          case 'received':
            _settle(
              invoice,
              attempt,
              true,
              attempt['amountPaise'] as int,
              'office_confirmed',
            );
          default:
            final value = '${data['bankReference']}';
            if (!RegExp(r'^\w{10,22}$').hasMatch(value)) {
              _stop('Check the reference number.');
            }
            if (!claim(value, '${attempt['id']}')) {
              _stop('This bank reference was already used.');
            }
            attempt['bankReference'] = value;
            _settle(
              invoice,
              attempt,
              true,
              data['amountPaise'] as int,
              'owner_told_office',
            );
        }
        log(
          'office_${data['action']}',
          invoice: invoice,
          detail: '${data['note']}',
        );
    }
    return {'saved': true};
  }

  (Map<String, dynamic>, Map<String, dynamic>) _payment(Object? id) {
    for (final invoice in rows('invoices')) {
      for (final attempt in attempts(invoice)) {
        if (attempt['id'] == id) return (invoice, attempt);
      }
    }
    _stop('This payment is not here.');
  }

  void _settle(
    Map<String, dynamic> invoice,
    Map<String, dynamic> attempt,
    bool received,
    int amount,
    String source,
  ) {
    attempt.addAll({
      'state': received ? 'confirmed' : 'disputed',
      'receivedPaise': amount,
      'confirmedSource': received ? source : '',
      'confirmedAtMs': received ? PreviewRent.now : 0,
      'issue': received && amount != attempt['amountPaise']
          ? 'different_amount'
          : '',
    });
    log(
      received ? 'payment_confirmed' : 'payment_not_received',
      invoice: invoice,
      amount: received ? amount : attempt['amountPaise'] as int,
    );
  }

  Map<String, dynamic> _begin(Map<String, dynamic> data) {
    final invoice = find('invoices', data['invoiceId'])!;
    if (!enabled) _stop('Direct rent payment is not switched on yet.');
    final payee = find('payees', invoice['payeeId']);
    if (payee?['state'] != 'active') {
      _stop("The owner's payment details are being checked. Please wait before paying.");
    }
    if (data['payeeMark'] != payee!['id']) {
      _stop("The owner's payment details changed. Check the new name before you pay.");
    }
    final amount = data['amountPaise'] as int;
    var attempt = attempts(
      invoice,
    ).where((row) => row['state'] == 'initiated').firstOrNull;
    if (attempt != null && attempt['amountPaise'] != amount) {
      _stop('A payment was already started. First tell us if it went through.');
    }
    if (attempt == null) {
      final left = view(invoice, 'tenant')['leftPaise'] as int;
      if (amount > left) _stop('Only ${rentMoney(left)} is left to pay.');
      attempt = {
        'id': next('a'),
        'reference': 'TKTEST${PreviewRent.now}',
        'amountPaise': amount,
        'receivedPaise': 0,
        'state': 'initiated',
        'payerName': 'Sample Tenant',
        'payToName': payee['name'],
        'bankReference': '',
        'issue': '',
        'confirmedSource': '',
        'confirmedAtMs': 0,
        'createdAtMs': PreviewRent.now,
      };
      (invoice['attempts'] as List).insert(0, attempt);
      log('payment_started', invoice: invoice, amount: amount);
    }
    attempt['method'] = data['method'];
    final fields = {
      'pa': payee['upiId'],
      'pn': payee['name'],
      if ('${payee['merchantCode'] ?? ''}'.isNotEmpty)
        'mc': payee['merchantCode'],
      'am': '${amount ~/ 100}.${'${amount % 100}'.padLeft(2, '0')}',
      'cu': 'INR',
      'tn':
          '${invoice['kind'] == 'fee' ? 'TrustKeyper fee' : 'Rent'} ${rentMonth('${invoice['month']}')}',
      'tr': attempt['reference'],
    };
    return {
      ...attempt,
      if (payee['type'] == 'upi')
        'link':
            'upi://pay?${fields.entries.map((e) => '${e.key}=${Uri.encodeComponent('${e.value}')}').join('&')}',
    };
  }

  Map<String, dynamic> _report(Map<String, dynamic> data) {
    final (invoice, attempt) = _payment(data['attemptId']);
    if (data['outcome'] != 'paid') {
      attempt['state'] = data['outcome'];
      log('payment_${data['outcome']}', invoice: invoice);
      return attempt;
    }
    final value = '${data['bankReference'] ?? ''}'.replaceAll(' ', '');
    if (value.isNotEmpty) {
      if (attempt['method'] != 'bank' &&
          !RegExp(r'^\d{12}$').hasMatch(value)) {
        _stop('The UPI reference has 12 digits.');
      }
      if (!claim(value, '${attempt['id']}')) {
        _stop('This bank reference was already used for another payment. Check the number.');
      }
      attempt['bankReference'] = value;
    }
    attempt['state'] = 'awaiting';
    attempt['reportedAtMs'] = PreviewRent.now;
    log(
      'payment_reported',
      invoice: invoice,
      amount: attempt['amountPaise'] as int,
    );
    return attempt;
  }

  Map<String, dynamic> _saveHome(Map<String, dynamic> data) {
    String clean(Object? value) {
      if (value == rentUs) return rentUs;
      final digits = '$value'.replaceAll(RegExp(r'\D'), '');
      if (digits.length < 10) _stop('Check the mobile number.');
      return '+91${digits.substring(digits.length - 10)}';
    }

    if ('${data['title']}'.length < 3) _stop('Write the house name.');
    List<Map<String, dynamic>> people(Object? list) => [
      for (final row in list as List)
        {'name': row['name'], 'phone': clean(row['phone'])},
    ];
    final owners = people(data['owners']);
    final old = data['leaseId'] == null ? null : find('leases', data['leaseId']);
    final lease = <String, dynamic>{
      ...data,
      'id': old?['id'] ?? next('l'),
      'state': 'active',
      'owners': owners,
      'tenants': people(data['tenants']),
      'shares': [
        for (final share in data['shares'] as List)
          {
            'ownerPhone': clean(share['ownerPhone']),
            'ownerName': share['ownerPhone'] == rentUs
                ? 'TrustKeyper'
                : owners.firstWhere(
                    (o) => o['phone'] == clean(share['ownerPhone']),
                  )['name'],
            'amountPaise': share['amountPaise'],
            'payeeId':
                rows('payees')
                    .where(
                      (p) =>
                          p['ownerPhone'] == clean(share['ownerPhone']) &&
                          p['state'] == 'active',
                    )
                    .firstOrNull?['id'] ??
                '',
          },
      ],
    };
    int kept = 0;
    if (old != null) {
      (world.data['leases'] as List).remove(old);
      (world.data['invoices'] as List).removeWhere((row) {
        if (row['leaseId'] != old['id']) return false;
        if ((row['attempts'] as List).isEmpty) return true;
        kept++;
        return false;
      });
    }
    (world.data['leases'] as List).add(lease);
    for (final row in PreviewRent._months(lease)) {
      if (find('invoices', row['id']) == null) {
        (world.data['invoices'] as List).add(row);
      }
    }
    log(old == null ? 'home_added' : 'home_changed', detail: '${data['title']}');
    return {
      'id': lease['id'],
      'keptMonths': kept,
      'ownersWithoutDetails': [
        for (final share in lease['shares'] as List)
          if (share['payeeId'] == '') share['ownerName'],
      ],
    };
  }
}

/// Choose who you are, then use the real screens.
class RentPreviewScreen extends StatefulWidget {
  const RentPreviewScreen({super.key});
  @override
  State<RentPreviewScreen> createState() => _RentPreviewScreenState();
}

class _RentPreviewScreenState extends State<RentPreviewScreen> {
  PreviewRent? world;

  @override
  void initState() {
    super.initState();
    PreviewRent.open().then((found) {
      if (mounted) setState(() => world = found);
    });
  }

  void open(Widget page) => Navigator.of(
    context,
  ).push(MaterialPageRoute<void>(builder: (_) => page));

  @override
  Widget build(BuildContext context) {
    final data = world;
    return OnbPage(
      title: 'Try rent payment',
      subtitle: 'Practice copy on this phone only',
      onBack: () => Navigator.of(context).maybePop(),
      children: [
        const OnbBanner(
          'The people and houses are samples. Nothing goes to our server, and no money moves until you enter your PIN in a UPI app.',
          kind: 'wait',
          icon: Icons.science_outlined,
        ),
        const SizedBox(height: 18),
        if (data == null)
          const LinearProgressIndicator()
        else ...[
          OnbCard(
            child: Column(
              children: [
                OnbRow(
                  icon: Icons.person_outline,
                  title: 'I am the tenant',
                  subtitle: 'One total to three places, or one owner',
                  onTap: () =>
                      open(RentScreen(gateway: data.as(_tenant, 'tenant'))),
                ),
                OnbRow(
                  icon: Icons.home_outlined,
                  title: 'I am the owner',
                  subtitle: 'Sample Villa 7 and Sample Heights 101',
                  onTap: () =>
                      open(RentScreen(gateway: data.as(_owner, 'owner'))),
                ),
                OnbRow(
                  icon: Icons.currency_rupee,
                  title: 'I am the owner of the ₹1 house',
                  subtitle: 'Add a real UPI ID here to try a real ₹1 payment',
                  onTap: () =>
                      open(RentScreen(gateway: data.as(_testOwner, 'owner'))),
                ),
                OnbRow(
                  icon: Icons.admin_panel_settings_outlined,
                  title: 'I am the TrustKeyper office',
                  subtitle: 'Check UPI IDs, see all rent, fix problems',
                  onTap: () => open(
                    OnbPage(
                      title: 'Office',
                      subtitle: 'In the real product this is the admin website',
                      onBack: () => Navigator.of(context).maybePop(),
                      children: [RentOffice(gateway: data.as('', 'office'))],
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
          const Text(
            'Real ₹1 test: 1. As the owner of the ₹1 house, add the UPI ID of someone who can receive ₹1. 2. As the office, approve it under Owner accounts. 3. As the tenant, pay it.',
            style: TextStyle(
              fontSize: 15,
              height: 22 / 15,
              color: AppColors.body,
            ),
          ),
          const SizedBox(height: 10),
          TextButton(
            onPressed: () async {
              await data.reset();
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(content: Text('Started again with samples')),
              );
            },
            child: const Text('Start again'),
          ),
        ],
      ],
    );
  }
}
