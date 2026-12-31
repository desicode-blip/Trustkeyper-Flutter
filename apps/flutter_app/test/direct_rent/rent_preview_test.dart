import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/features/direct_rent/data/direct_rent.dart';
import 'package:trustkeyper/src/features/direct_rent/data/upi_launch.dart';
import 'package:trustkeyper/src/features/direct_rent/presentation/rent_screen.dart';
import 'package:trustkeyper/src/features/direct_rent/presentation/rent_preview.dart';

class _Phone extends UpiLauncher {
  _Phone();
  final opened = <String>[];
  @override
  bool get isPhone => true;
  @override
  bool get isAndroid => false;
  @override
  Future<List<UpiApp>> apps() async => upiIphoneApps;
  @override
  Future<bool> open(UpiApp app, String upi) async {
    opened.add(app.link(upi).toString());
    return true;
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUp(() => SharedPreferences.setMockInitialValues({}));

  testWidgets('All four sides open on a phone', (t) async {
    t.view.devicePixelRatio = 1;
    t.view.physicalSize = const Size(390, 844);
    addTearDown(t.view.reset);
    await t.pumpWidget(const MaterialApp(home: RentPreviewScreen()));
    await t.pumpAndSettle();
    for (final (row, seen) in [
      ('I am the tenant', '₹90,000'),
      ('I am the owner', 'In use'),
      ('I am the owner of the ₹1 house', 'Add details'),
      ('I am the TrustKeyper office', 'Direct rent is on'),
    ]) {
      await t.ensureVisible(find.text(row));
      await t.tap(find.text(row));
      await t.pumpAndSettle();
      expect(find.text(seen), findsWidgets);
      expect(t.takeException(), isNull);
      Navigator.of(t.element(find.byType(Scaffold).last)).pop();
      await t.pumpAndSettle();
    }
  });

  testWidgets('One total: choose the app once, then three payments', (t) async {
    t.view.devicePixelRatio = 1;
    t.view.physicalSize = const Size(390, 844);
    addTearDown(t.view.reset);
    final world = await PreviewRent.open(), phone = _Phone();
    await t.pumpWidget(
      MaterialApp(
        home: RentScreen(
          gateway: world.as('+919000000009', 'tenant'),
          launcher: phone,
        ),
      ),
    );
    await t.pumpAndSettle();
    Future<void> tap(String text) async {
      await t.ensureVisible(find.text(text));
      await t.tap(find.text(text));
      await t.pumpAndSettle();
      expect(t.takeException(), isNull);
    }

    await tap('Pay ₹90,000');
    expect(find.text('Payment 1 of 3'), findsOneWidget);
    // The name must match what the UPI app shows.
    expect(find.textContaining('will show Sample Owner'), findsOneWidget);
    await tap('Google Pay');
    await tap('Yes, it went through');
    expect(find.text('Payment 2 of 3'), findsOneWidget);
    await tap('Pay ₹35,000 with Google Pay');
    await tap('I did not pay');
    expect(find.text('Payment 2 of 3'), findsOneWidget);
    await tap('Pay ₹35,000 with Google Pay');
    await tap('Yes, it went through');
    await tap('Pay ₹10,000 with Google Pay');
    await tap('Yes, it went through');
    expect(find.text('All 3 payments sent'), findsOneWidget);
    expect(
      [
        for (final link in phone.opened)
          '${Uri.parse(link).queryParameters['pa']} ${Uri.parse(link).queryParameters['am']}',
      ],
      [
        'sample.villa@example 45000.00',
        'second.owner@example 35000.00',
        'second.owner@example 35000.00',
        'sample.trustkeyper@example 10000.00',
      ],
    );
    await tap('Done');
    expect(find.text('Sent · waiting to be confirmed'), findsOneWidget);
    expect(find.text('Pay ₹90,000'), findsNothing);
  });

  test('Older saved copy gets the new sample house and keeps its own data', () async {
    final old = PreviewRent.fresh();
    (old['leases'] as List).removeAt(0);
    (old['invoices'] as List).removeRange(0, 3);
    (old['payees'] as List).removeRange(1, 4);
    old['seq'] = 42;
    SharedPreferences.setMockInitialValues({'rentPreview1': jsonEncode(old)});
    final world = await PreviewRent.open();
    expect(world.data['seq'], 42);
    expect(world.data['leases'], hasLength(3));
    expect(world.data['invoices'], hasLength(5));
  });

  test('₹1 house: add, approve, pay, confirm, and it survives a restart', () async {
    var world = await PreviewRent.open();
    final owner = world.as('+919000000002', 'owner');
    final office = world.as('', 'office');
    var tenant = world.as('+919000000009', 'tenant');
    Future<RentData> month() async => (await tenant.call(
      'Home',
    )).rows('invoices').firstWhere((row) => row.amount('amountPaise') == 100);

    expect((await month()).flag('payeeReady'), isFalse);
    await owner.call('ProposePayee', {
      'type': 'upi',
      'name': 'Dummy Person',
      'upiId': 'dummy@bank',
      'upiKind': 'business',
      'accountKind': 'resident',
    });
    expect((await month()).flag('payeeReady'), isFalse);
    final payee = (await office.call(
      'AdminOverview',
    )).rows('payees').last.text('id');
    final approve = {'payeeId': payee, 'approve': true, 'note': 'seen'};
    await expectLater(
      office.call('AdminCheckPayee', {...approve, 'confirmName': 'Else'}),
      throwsA(isA<RentFailure>()),
    );
    await office.call('AdminCheckPayee', {
      ...approve,
      'confirmName': 'dummy person',
    });
    final due = await month();
    final begin = {
      'invoiceId': due.text('id'),
      'amountPaise': 100,
      'payeeMark': due.child('payTo').text('mark'),
      'method': 'upi_app',
    };
    final paid = await tenant.call('Begin', begin);
    expect((await tenant.call('Begin', begin)).text('id'), paid.text('id'));
    expect(paid.text('link'), contains('pa=dummy%40bank&pn=Dummy%20Person&am=1.00&cu=INR'));
    await tenant.call('Report', {
      'attemptId': paid.text('id'),
      'outcome': 'paid',
      'bankReference': '123456789012',
    });
    world = await PreviewRent.open();
    tenant = world.as('+919000000009', 'tenant');
    expect((await month()).text('state'), 'awaiting_confirmation');
    await world.as('+919000000002', 'owner').call('Confirm', {
      'attemptId': paid.text('id'),
      'received': true,
      'amountPaise': 100,
    });
    expect((await month()).text('state'), 'paid');
  });
}
