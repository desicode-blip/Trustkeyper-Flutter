import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/features/direct_rent/data/direct_rent.dart';
import 'package:trustkeyper/src/features/direct_rent/presentation/rent_preview.dart';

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
      ('I am the tenant', '₹75,000'),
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
