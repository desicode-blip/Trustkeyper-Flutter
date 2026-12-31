import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/admin/data/broker_portal_sample.dart';
import 'package:trustkeyper/src/features/admin/presentation/broker_portal_screen.dart';
import 'package:trustkeyper/src/features/direct_rent/data/direct_rent.dart';
import 'package:trustkeyper/src/features/direct_rent/data/rent_plan.dart';
import 'package:trustkeyper/src/features/direct_rent/data/upi_launch.dart';
import 'package:trustkeyper/src/features/direct_rent/presentation/payee_form.dart';
import 'package:trustkeyper/src/features/direct_rent/presentation/rent_screen.dart';

/// Dummy people only. The answers have the same shape as the server's.
class _Server implements RentGateway {
  final calls = <(String, Map<String, dynamic>)>[];
  final fail = <String, String>{};
  Map<String, dynamic> home = {};
  Map<String, dynamic> office = {};
  bool prefilled = true;

  Map<String, dynamic> sent(String action) =>
      calls.lastWhere((call) => call.$1 == action).$2;
  int count(String action) => calls.where((call) => call.$1 == action).length;

  @override
  Future<RentData> call(
    String action, [
    Map<String, dynamic> data = const {},
  ]) async {
    calls.add((action, data));
    final message = fail.remove(action);
    if (message != null) throw RentFailure(message);
    return RentData(switch (action) {
      'Home' => home,
      'AdminOverview' => office,
      'Begin' => {
        'id': 'att1',
        'state': 'initiated',
        'amountPaise': data['amountPaise'],
        'reference': 'TK0001',
        'link':
            'upi://pay?pa=owner%40bank&pn=Dummy%20Owner&am=75000.00&cu=INR&tr=TK0001',
        'prefilled': prefilled,
        'payTo': {'type': 'upi', 'name': 'Dummy Owner'},
      },
      'Report' => {
        'id': 'att1',
        'state': data['outcome'] == 'paid' ? 'awaiting' : data['outcome'],
        'amountPaise': 7500000,
        'reference': 'TK0001',
      },
      'AdminSaveHome' => {
        'id': 'lease1',
        'keptMonths': 0,
        'ownersWithoutDetails': <String>[],
      },
      _ => {'saved': true},
    });
  }
}

class _Phone extends UpiLauncher {
  _Phone({this.list = const [upiAny], this.works = true});
  final List<UpiApp> list;
  final bool works;
  final opened = <String>[];
  @override
  bool get isPhone => true;
  @override
  bool get isAndroid => list.length == 1 && list.single.id == 'any';
  @override
  Future<List<UpiApp>> apps() async => list;
  @override
  Future<bool> open(UpiApp app, String upi) async {
    opened.add(app.link(upi).toString());
    return works;
  }
}

Map<String, dynamic> _invoice([Map<String, dynamic> more = const {}]) => {
  'id': 'inv1',
  'leaseId': 'lease1',
  'month': '2027-01',
  'dueDate': '2027-01-05',
  'title': 'Dummy Heights 101',
  'amountPaise': 7500000,
  'leftPaise': 7500000,
  'confirmedPaise': 0,
  'awaitingPaise': 0,
  'state': 'due',
  'ownerName': 'Dummy Owner',
  'role': 'tenant',
  'payeeReady': true,
  'openAttemptId': '',
  'attempts': <Map<String, dynamic>>[],
  'payTo': {
    'type': 'upi',
    'name': 'Dummy Owner',
    'summary': 'ow***@bank',
    'upiId': 'owner@bank',
    'mark': 'mark1',
    'prefilled': true,
  },
  ...more,
};

Map<String, dynamic> _attempt([Map<String, dynamic> more = const {}]) => {
  'id': 'att1',
  'state': 'awaiting',
  'amountPaise': 7500000,
  'reference': 'TK0001',
  'method': 'upi_app',
  'payerName': 'Dummy Tenant',
  'payTo': 'Dummy Owner',
  'reportedAtMs': 1798000000000,
  'createdAtMs': 1798000000000,
  ...more,
};

Map<String, dynamic> _home(
  List<Map<String, dynamic>> invoices, {
  bool owner = false,
  List<Map<String, dynamic>> payees = const [],
}) => {
  'enabled': true,
  'dailyLimitPaise': 10000000,
  'isTenant': !owner,
  'isOwner': owner,
  'invoices': invoices,
  'homes': [
    {
      'id': 'lease1',
      'title': 'Dummy Heights 101',
      'payees': ['pay1'],
    },
  ],
  'payees': payees,
};

Future<void> _show(
  WidgetTester t,
  Widget page, [
  Size size = const Size(390, 844),
]) async {
  t.view.devicePixelRatio = 1;
  t.view.physicalSize = size;
  addTearDown(t.view.reset);
  t.binding.defaultBinaryMessenger.setMockMethodCallHandler(
    SystemChannels.platform,
    (_) async => null,
  );
  await t.pumpWidget(
    MaterialApp(
      builder: (context, child) => MediaQuery(
        data: MediaQueryData(
          size: size,
          textScaler: const TextScaler.linear(1.3),
        ),
        child: child!,
      ),
      home: page,
    ),
  );
  await t.pumpAndSettle();
  expect(t.takeException(), isNull);
}

Future<void> _tap(WidgetTester t, Finder found) async {
  if (found.evaluate().isEmpty) {
    // Lists build lazily: look again from the top.
    for (final list in t.stateList<ScrollableState>(
      find.descendant(
        of: find.byType(ListView),
        matching: find.byType(Scrollable),
      ),
    )) {
      if (list.position.axis == Axis.vertical) list.position.jumpTo(0);
    }
    await t.pumpAndSettle();
  }
  if (found.evaluate().isEmpty) {
    await t.scrollUntilVisible(
      found,
      200,
      scrollable: find
          .descendant(
            of: find.byType(ListView).last,
            matching: find.byType(Scrollable),
          )
          .first,
    );
  }
  await t.ensureVisible(found.first);
  await t.pumpAndSettle();
  await t.tap(found.first);
  await t.pumpAndSettle();
  expect(t.takeException(), isNull);
}

void main() {
  test('Amounts, months and app links', () {
    expect(rentPaise('75,000'), 7500000);
    expect(rentPaise('₹ 100.5'), 10050);
    expect(rentPaise('0'), isNull);
    expect(rentPaise('-5'), isNull);
    expect(rentPaise('1.234'), isNull);
    expect(rentMonth('2027-01'), 'January 2027');
    const link = 'upi://pay?pa=a%40b&pn=Two%20Words&am=1.00';
    expect(upiAny.link(link).toString(), link);
    expect(
      upiIphoneApps.first.link(link).toString(),
      'gpay://upi/pay?pa=a%40b&pn=Two%20Words&am=1.00',
    );
  });

  testWidgets('Tenant pays: written down first, then the app, then waiting', (
    t,
  ) async {
    final server = _Server()..home = _home([_invoice()]);
    final phone = _Phone();
    await _show(t, RentScreen(gateway: server, launcher: phone));
    expect(find.text('₹75,000'), findsOneWidget);
    expect(find.textContaining('January 2027'), findsOneWidget);
    await _tap(t, find.text('Pay Rent via UPI'));
    expect(find.text('owner@bank'), findsOneWidget);
    await _tap(t, find.text('Pay Rent via UPI'));
    expect(server.sent('Begin'), containsPair('amountPaise', 7500000));
    expect(server.sent('Begin'), containsPair('payeeMark', 'mark1'));
    expect(phone.opened.single, startsWith('upi://pay?pa=owner%40bank'));
    // Coming back proves nothing: the tenant is asked, and rent is not paid.
    expect(find.text('Did ₹75,000 go through?'), findsOneWidget);
    expect(server.count('Report'), 0);
    await t.enterText(
      find.byKey(const ValueKey('rent-reference')),
      '123456789012',
    );
    await _tap(t, find.text('Yes, it went through'));
    expect(server.sent('Report')['bankReference'], '123456789012');
    expect(find.text('Waiting for the owner'), findsOneWidget);
    expect(find.textContaining('not marked as paid'), findsOneWidget);
  });

  testWidgets('A lost answer repeats the same request, not a new payment', (
    t,
  ) async {
    final server = _Server()
      ..home = _home([_invoice()])
      ..fail['Begin'] = 'No connection.';
    final phone = _Phone();
    await _show(t, RentScreen(gateway: server, launcher: phone));
    await _tap(t, find.text('Pay Rent via UPI'));
    await _tap(t, find.text('Pay Rent via UPI'));
    expect(find.text('No connection.'), findsOneWidget);
    expect(phone.opened, isEmpty);
    await _tap(t, find.text('Pay Rent via UPI'));
    final ids = {
      for (final call in server.calls)
        if (call.$1 == 'Begin') call.$2['requestId'],
    };
    expect(server.count('Begin'), 2);
    expect(ids, hasLength(1));
  });

  testWidgets('No app opens: QR and UPI ID stay, cancel gives a new try', (
    t,
  ) async {
    final server = _Server()..home = _home([_invoice()]);
    final phone = _Phone(list: upiIphoneApps, works: false);
    await _show(t, RentScreen(gateway: server, launcher: phone));
    await _tap(t, find.text('Pay Rent via UPI'));
    await _tap(t, find.text('Google Pay'));
    expect(phone.opened.single, startsWith('gpay://upi/pay?pa=owner%40bank'));
    expect(find.textContaining('No money moved'), findsOneWidget);
    await _tap(t, find.text('Show QR code'));
    expect(find.bySemanticsLabel('UPI QR code'), findsOneWidget);
    await _tap(t, find.text('I have paid'));
    await _tap(t, find.text('I did not pay'));
    expect(server.sent('Report')['outcome'], 'cancelled');
    final first = server.sent('Begin')['requestId'];
    await _tap(t, find.text('Google Pay'));
    expect(server.sent('Begin')['requestId'], isNot(first));
  });

  testWidgets('Personal UPI ID is copied, never opened with an amount', (
    t,
  ) async {
    final invoice = _invoice();
    (invoice['payTo'] as Map)['prefilled'] = false;
    final server = _Server()
      ..prefilled = false
      ..home = _home([invoice]);
    final phone = _Phone();
    await _show(t, RentScreen(gateway: server, launcher: phone));
    await _tap(t, find.text('Pay Rent via UPI'));
    expect(find.textContaining('personal UPI ID'), findsOneWidget);
    await _tap(t, find.text('Copy UPI ID'));
    expect(server.sent('Begin')['method'], 'upi_copy');
    expect(phone.opened, isEmpty);
    await _tap(t, find.text('I have paid'));
    expect(find.text('Did ₹75,000 go through?'), findsOneWidget);
  });

  testWidgets('Changed details block paying until checked', (t) async {
    final server = _Server()
      ..home = _home([
        _invoice({'payeeChangedAtMs': 1798000000000}),
      ]);
    final phone = _Phone();
    await _show(t, RentScreen(gateway: server, launcher: phone));
    await _tap(t, find.text('Pay Rent via UPI'));
    await _tap(t, find.text('Pay Rent via UPI'));
    expect(server.count('Begin'), 0);
    await _tap(t, find.text('I checked the new name'));
    await _tap(t, find.text('Pay Rent via UPI'));
    expect(server.count('Begin'), 1);
  });

  testWidgets('A part payment', (t) async {
    final server = _Server()..home = _home([_invoice()]);
    await _show(t, RentScreen(gateway: server, launcher: _Phone()));
    await _tap(t, find.text('Pay Rent via UPI'));
    await _tap(t, find.text('Pay only a part now'));
    await t.enterText(find.byKey(const ValueKey('rent-amount')), '130000');
    await _tap(t, find.text('Use this amount'));
    expect(find.textContaining('Write an amount up to'), findsOneWidget);
    await t.enterText(find.byKey(const ValueKey('rent-amount')), '40000');
    await _tap(t, find.text('Use this amount'));
    await _tap(t, find.text('Pay Rent via UPI'));
    expect(server.sent('Begin')['amountPaise'], 4000000);
  });

  test('Parts: fee last, whole parts move to tomorrow, nothing asked twice', () {
    RentData row(String id, int paise, [Map<String, dynamic> more = const {}]) =>
        RentData(_invoice({'id': id, 'amountPaise': paise, ...more}));
    String shape(RentPlan plan) =>
        plan.parts.map((p) => '${p.state.name} ${p.paise ~/ 100}').join(', ');
    final fee = row('a', 1000000, {'kind': 'fee'});
    final big = [fee, row('b', 9500000)];
    expect(shape(RentPlan.of(big, limit: 10000000)), 'now 95000, later 10000');
    expect(
      shape(RentPlan.of(big, limit: 10000000, everythingNow: true)),
      'now 95000, now 10000',
    );
    expect(
      shape(RentPlan.of([row('b', 25000000)], limit: 10000000)),
      'now 100000, later 100000, later 50000',
    );
    final bank = row('b', 25000000, {
      'payTo': {'type': 'bank'},
    });
    expect(shape(RentPlan.of([bank], limit: 10000000)), 'now 250000');
    final mixed = [
      row('b', 7500000, {
        'awaitingPaise': 5000000,
        'attempts': [
          _attempt({'state': 'initiated', 'amountPaise': 2500000}),
          _attempt({'amountPaise': 5000000}),
          _attempt({'state': 'failed'}),
        ],
      }),
      row('c', 100, {'payeeReady': false}),
      fee,
    ];
    final plan = RentPlan.of(mixed, limit: 10000000, usedToday: 9500000);
    expect(
      shape(plan),
      'sent 50000, started 25000, later 10000, notReady 1',
    );
    expect(plan.next, 1);
    final now = DateTime.utc(2027, 1, 5, 20).millisecondsSinceEpoch;
    final used = row('b', 1, {
      'attempts': [
        // 11:30 PM on the 5th and 12:30 AM on the 6th, in India.
        _attempt({'createdAtMs': now - 7200000, 'amountPaise': 5}),
        _attempt({'createdAtMs': now - 3600000, 'amountPaise': 7}),
        _attempt({'createdAtMs': now, 'amountPaise': 9, 'method': 'bank'}),
      ],
    });
    expect(rentUsedToday([used], now), 7);
  });

  testWidgets('Reopened after a missing answer: asks, does not pay again', (
    t,
  ) async {
    final server = _Server()
      ..home = _home([
        _invoice({
          'state': 'payment_initiated',
          'leftPaise': 0,
          'openAttemptId': 'att1',
          'attempts': [
            _attempt({'state': 'initiated'}),
          ],
        }),
      ]);
    await _show(t, RentScreen(gateway: server, launcher: _Phone()));
    expect(find.text('Pay Rent via UPI'), findsNothing);
    await _tap(t, find.text('Did the payment go through?'));
    expect(find.text('Did ₹75,000 go through?'), findsOneWidget);
  });

  testWidgets('Waiting, unchecked or switched off: no pay button', (t) async {
    for (final home in [
      _home([
        _invoice({'state': 'awaiting_confirmation', 'leftPaise': 0}),
      ]),
      _home([
        _invoice({'payeeReady': false}),
      ]),
      {
        ..._home([_invoice()]),
        'enabled': false,
      },
    ]) {
      await _show(
        t,
        RentScreen(
          key: UniqueKey(),
          gateway: _Server()..home = home,
          launcher: _Phone(),
        ),
      );
      expect(find.text('Pay Rent via UPI'), findsNothing);
    }
  });

  testWidgets('Owner confirms a different amount, or says it did not come', (
    t,
  ) async {
    final server = _Server()
      ..home = _home([
        _invoice({
          'role': 'owner',
          'state': 'awaiting_confirmation',
          'awaitingPaise': 7500000,
          'leftPaise': 0,
          'attempts': [_attempt()],
        }),
      ], owner: true);
    await _show(t, RentScreen(gateway: server));
    expect(find.text('Did you get ₹75,000?'), findsOneWidget);
    await _tap(t, find.text('A different amount came'));
    await t.enterText(find.byType(TextField), '70000');
    await t.pump();
    await _tap(t, find.text('Send'));
    expect(server.sent('Confirm'), {
      'attemptId': 'att1',
      'received': true,
      'amountPaise': 7000000,
    });
    await _tap(t, find.text('Not received'));
    expect(server.sent('Confirm')['received'], false);
    await _tap(t, find.text('Yes, received'));
    expect(server.sent('Confirm')['amountPaise'], 7500000);
  });

  testWidgets('Owner sends details from a QR, after a second look', (t) async {
    Map<String, dynamic>? saved;
    await _show(
      t,
      PayeeForm(
        onSave: (details) async => saved = details,
        pickQr: () async =>
            'upi://pay?pa=owner@bank&pn=Dummy%20Owner&mc=0000&am=50',
      ),
    );
    await _tap(t, find.text('Add a photo of the UPI QR'));
    expect(find.textContaining('Found in the QR: owner@bank'), findsOneWidget);
    await _tap(t, find.text('Send for checking'));
    expect(find.text('Choose one'), findsWidgets);
    await _tap(t, find.text('Personal'));
    await _tap(t, find.text('Normal'));
    await _tap(t, find.text('Send for checking'));
    expect(saved, isNull);
    await _tap(t, find.text('This is correct'));
    expect(saved, containsPair('upiId', 'owner@bank'));
    expect(saved, containsPair('upiKind', 'personal'));
    expect(saved!['qrText'], startsWith('upi://pay'));
  });

  testWidgets('A photo without a UPI QR is refused', (t) async {
    await _show(
      t,
      PayeeForm(
        onSave: (_) async {},
        pickQr: () async => 'https://example.com',
      ),
    );
    await _tap(t, find.text('Add a photo of the UPI QR'));
    await t.scrollUntilVisible(
      find.textContaining('could not find a UPI ID'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    expect(t.takeException(), isNull);
  });

  testWidgets('The entry shows only for people with rent, when switched on', (
    t,
  ) async {
    final server = _Server()
      ..home = {
        ..._home([_invoice()]),
        'enabled': false,
      };
    await _show(t, Scaffold(body: RentEntry(gateway: server)));
    expect(find.text('Pay Rent via UPI'), findsNothing);
    server.home = _home([_invoice()]);
    await _show(
      t,
      Scaffold(body: RentEntry(key: UniqueKey(), gateway: server)),
    );
    expect(find.text('₹75,000 rent to pay'), findsOneWidget);
    expect(find.text('Pay Rent via UPI'), findsOneWidget);
  });

  for (final size in [const Size(390, 844), const Size(1440, 900)]) {
    testWidgets('Office: filters, approval and exceptions at $size', (t) async {
      final server = _Server()
        ..office = {
          'config': {'enabled': true, 'personalLinks': false},
          'invoices': [
            {
              ..._invoice(),
              'ownerPhone': '+919000000001',
              'payTo': 'Dummy Owner · ow***@bank',
              'state': 'disputed',
              'leftPaise': 0,
              'disputedPaise': 7500000,
              'problems': ['not_received'],
              'attempts': [
                _attempt({'state': 'disputed'}),
              ],
            },
            {
              ..._invoice(),
              'id': 'inv2',
              'leaseId': 'lease2',
              'title': 'Sample Villa 2',
              'ownerPhone': '+919000000002',
              'ownerName': 'Second Owner',
              'amountPaise': 3000000,
              'payTo': '',
              'problems': <String>[],
            },
          ],
          'leases': [
            for (final (id, title, phone) in [
              ('lease1', 'Dummy Heights 101', '+919000000001'),
              ('lease2', 'Sample Villa 2', '+919000000002'),
            ])
              {
                'id': id,
                'title': title,
                'state': 'active',
                'dueDay': 5,
                'startDate': '2027-01-01',
                'endDate': '2027-12-31',
                'owners': [
                  {'name': 'Dummy Owner', 'phone': phone},
                ],
                'tenants': [
                  {'name': 'Dummy Tenant', 'phone': '+919000000009'},
                ],
                'shares': [
                  {
                    'ownerPhone': phone,
                    'ownerName': 'Dummy Owner',
                    'amountPaise': 7500000,
                    'payeeId': '',
                  },
                ],
              },
          ],
          'payees': [
            {
              'id': 'pay1',
              'type': 'upi',
              'name': 'Other Name',
              'ownerName': 'Dummy Owner',
              'ownerPhone': '+919000000001',
              'upiId': 'owner@bank',
              'upiKind': 'personal',
              'accountKind': 'nro',
              'state': 'pending',
            },
          ],
          'homesToAdd': <Map<String, dynamic>>[],
          'history': <Map<String, dynamic>>[],
        };
      await _show(
        t,
        BrokerPortalScreen(gateway: SampleBrokerPortalGateway(), rent: server),
        size,
      );
      await _tap(t, find.text('Rent'));
      expect(find.text('Direct rent is on'), findsOneWidget);
      await _tap(t, find.textContaining('Needs help · 1'));
      expect(
        find.text('The owner says this money did not come'),
        findsOneWidget,
      );
      expect(find.textContaining('Sample Villa 2'), findsNothing);
      await _tap(t, find.text('Owner told us it came'));
      await t.enterText(find.byKey(const ValueKey('form-amount')), '75000');
      await t.enterText(
        find.byKey(const ValueKey('form-reference')),
        '123456789012',
      );
      await t.enterText(
        find.byKey(const ValueKey('form-note')),
        'Owner called me today',
      );
      await t.pump();
      await _tap(t, find.text('Confirm'));
      expect(
        server.sent('AdminSortPayment'),
        containsPair('action', 'owner_said'),
      );

      await _tap(t, find.text('Owner accounts'));
      await _tap(t, find.text('Check and approve'));
      TextButton approve() => t.widget<TextButton>(
        find.widgetWithText(TextButton, 'Approve'),
      );
      await _tap(t, find.text('I saw the name in a UPI app'));
      await t.enterText(find.byKey(const ValueKey('check-name')), 'Other Name');
      await t.enterText(find.byKey(const ValueKey('check-note')), 'Seen today');
      await t.pump();
      expect(approve().onPressed, isNull);
      for (final box in find.byType(CheckboxListTile).evaluate().toList()) {
        await _tap(t, find.byWidget(box.widget));
      }
      expect(approve().onPressed, isNotNull);
      await _tap(t, find.text('Approve'));
      expect(server.sent('AdminCheckPayee'), containsPair('nriOk', true));
      await t.pumpWidget(const SizedBox.shrink());
    });
  }

  testWidgets('Portal without rent has no Rent page', (t) async {
    await _show(t, BrokerPortalScreen(gateway: SampleBrokerPortalGateway()));
    expect(find.text('Rent'), findsNothing);
    await t.pumpWidget(const SizedBox.shrink());
  });
}
