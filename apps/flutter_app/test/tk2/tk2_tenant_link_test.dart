import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_tenant.dart';
import 'package:trustkeyper/src/tk2/tk2_tenants.dart';
import 'package:trustkeyper/src/tk2/tk2_today.dart';
import 'package:trustkeyper/src/tkweb/tkweb_session.dart';
import 'package:trustkeyper/src/tkweb/tkweb_tenant_form.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  void bigScreen(WidgetTester tester) {
    tester.view.physicalSize = const Size(1200, 2600);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
  }

  test('tenant link: answers fill the waiting tenant once; number, status and brokerage stay', () async {
    final store = Tk2Store.forTest();
    await store.load();
    final t = await store.saveTenant(const Tk2Tenant(id: '', name: 'Ravi', phone: '+91 90000 00001', brokerage: '30', linkId: 'L1', linkWaiting: true));
    expect(t.followUpDue(DateTime.now()), isFalse);
    await store.takeTenantAnswers('L1', {
      'name': 'Ravi Kumar',
      'phone': '+1 555',
      'phone2': '98480 22338',
      'budget': 30000,
      'areas': 'Gachibowli, Kondapur',
      'space': 'Entire home',
      'rooms': '2 BHK, 3 BHK',
      'furnished': 'Any',
      'tenantType': 'Family',
      'moveIn': '2026-12-20',
      'food': 'Veg',
    });
    final got = store.tenant(t.id)!;
    expect(got.linkWaiting, isFalse);
    expect(got.name, 'Ravi Kumar');
    expect(got.phone, '+91 90000 00001');
    expect(got.phone2, '98480 22338');
    expect(got.brokerage, '30');
    expect(got.complete, isTrue);
    expect(got.food, 'Veg');
    expect(got.notes.last.text, contains('filled their home search'));

    // A second delivery of the same link changes nothing.
    await store.takeTenantAnswers('L1', {'name': 'Someone else'});
    expect(store.tenant(t.id)!.name, 'Ravi Kumar');
  });

  testWidgets('property agent: while waiting, details sit on top with the wait; cancel link opens the manual form', (tester) async {
    bigScreen(tester);
    final store = Tk2Store.forTest();
    await store.load();
    final t = await store.saveTenant(
      Tk2Tenant(id: '', name: 'Ravi Kumar', phone: '+91 90000 00001', linkWaiting: true, linkSentAt: DateTime.now().millisecondsSinceEpoch),
    );
    await tester.pumpWidget(MaterialApp(home: Tk2TenantPage(store: store, id: t.id)));
    await tester.pumpAndSettle(const Duration(milliseconds: 100));
    expect(find.byKey(const ValueKey('tenant-waiting')), findsOneWidget);
    expect(find.textContaining('Waiting for Ravi to add their details'), findsOneWidget);
    // No Edit and no "Ask Ravi" box while the tenant is filling it.
    expect(find.text('Edit'), findsNothing);
    expect(find.textContaining('Ask Ravi'), findsNothing);
    // Details come before Send properties.
    expect(tester.getTopLeft(find.byKey(const ValueKey('tenant-waiting'))).dy, lessThan(tester.getTopLeft(find.text('Send properties')).dy));

    await tester.tap(find.byKey(const ValueKey('tenant-cancel-link')));
    await tester.pump(const Duration(milliseconds: 400));
    await tester.tap(find.text('Cancel link'));
    await tester.pump(const Duration(milliseconds: 600));
    await tester.pump(const Duration(milliseconds: 600));
    expect(store.tenant(t.id)!.linkWaiting, isFalse);
    expect(find.text('Edit tenant'), findsOneWidget);
  });

  testWidgets('status: a dropdown; Found a home asks the Rental Desk questions and sets the 10-month call', (tester) async {
    bigScreen(tester);
    final store = Tk2Store.forTest();
    await store.load();
    final t = await store.saveTenant(const Tk2Tenant(id: '', name: 'Ravi Kumar', phone: '9000000001'));
    await tester.pumpWidget(MaterialApp(home: Tk2TenantPage(store: store, id: t.id)));
    await tester.pumpAndSettle();
    expect(find.text('Status'), findsOneWidget);
    expect(find.text('Still looking'), findsOneWidget);

    await tester.tap(find.text('Still looking'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Found a home').last);
    await tester.pumpAndSettle();
    expect(find.text('Where did Ravi move?'), findsOneWidget);
    expect(find.text('Took a place through us'), findsOneWidget);
    expect(find.text('Moved in from (date)'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('close-reason-found-elsewhere')));
    await tester.enterText(find.byKey(const ValueKey('close-place')), 'My Home Bhooja');
    await tester.enterText(find.byKey(const ValueKey('close-rent')), '65000');
    await tester.enterText(find.byKey(const ValueKey('close-notes')), 'Via a friend');
    await tester.tap(find.byKey(const ValueKey('close-save')));
    await tester.pumpAndSettle();

    final got = store.tenant(t.id)!;
    expect(got.status, 'found');
    expect(got.closeReason, 'found-elsewhere');
    expect(got.closePlace, 'My Home Bhooja');
    expect(got.closeRent, 65000);
    expect(got.closeNotes, 'Via a friend');
    final back = DateTime.parse(got.followUp);
    expect(back.difference(DateTime.now()).inDays, greaterThan(290));
    expect(got.followUpWhy, startsWith('10-month check'));
    expect(find.byKey(const ValueKey('tenant-closed-box')), findsOneWidget);
    expect(find.textContaining('Took a place elsewhere'), findsWidgets);

    // On that day the check-back call shows in Today's work.
    expect(got.followUpDue(back), isTrue);
    expect(tk2TodayTasks(store, const [], back).any((x) => x.id == t.id), isTrue);

    // Looking again clears the check-back call.
    await tester.tap(find.text('Found a home'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Still looking').last);
    await tester.pumpAndSettle();
    expect(store.tenant(t.id)!.status, 'looking');
    expect(store.tenant(t.id)!.followUp, isEmpty);
  });

  testWidgets('status: cancelling the questions keeps the old status', (tester) async {
    bigScreen(tester);
    final store = Tk2Store.forTest();
    await store.load();
    final t = await store.saveTenant(const Tk2Tenant(id: '', name: 'Ravi Kumar', phone: '9000000001'));
    await tester.pumpWidget(MaterialApp(home: Tk2TenantPage(store: store, id: t.id)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Still looking'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Not interested').last);
    await tester.pumpAndSettle();
    expect(find.text('Why is Ravi not looking?'), findsOneWidget);
    expect(find.text('Stopped searching'), findsOneWidget);
    await tester.tapAt(const Offset(10, 10));
    await tester.pumpAndSettle();
    expect(store.tenant(t.id)!.status, 'looking');
    expect(find.text('Still looking'), findsOneWidget);
  });

  testWidgets("tenant's web form: three screens like the property agent's, name filled, number locked", (tester) async {
    // Tall enough that every screen fits without scrolling.
    tester.view.physicalSize = const Size(1200, 4800);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(const MethodChannel('plugins.flutter.io/url_launcher'), (call) async => true);
    TkwSession.instance
      ..hintName = ''
      ..hintContact = '+919000000001';
    await tester.pumpWidget(const MaterialApp(home: TkwTenantForm(brokerName: 'Aman Maheshwari', tenantName: 'Ravi Kumar')));
    await tester.pumpAndSettle();
    Future<void> tapKey(String key) async {
      await tester.scrollUntilVisible(find.byKey(ValueKey(key)), 200, scrollable: find.descendant(of: find.byType(ListView), matching: find.byType(Scrollable)).first);
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(ValueKey(key)));
      await tester.pumpAndSettle();
    }

    expect(find.text('You and your budget'), findsOneWidget);
    expect(find.textContaining('tell Aman what home you need'), findsOneWidget);
    expect(find.widgetWithText(TextField, 'Ravi Kumar'), findsOneWidget);
    final locked = tester.widget<TextField>(find.byKey(const ValueKey('tf-phone-locked')));
    expect(locked.enabled, isFalse);
    expect(locked.controller!.text, '+91 9000000001');
    expect(find.textContaining('WhatsApp'), findsNothing);

    // Next with nothing: this screen's boxes go red at once.
    await tapKey('tf-next');
    expect(find.text('Type your budget'), findsOneWidget);
    expect(find.text('Add at least one area'), findsOneWidget);

    await tester.ensureVisible(find.text('Add another number'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Add another number'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('tf-phone2')), '9848022338');
    await tester.enterText(find.byKey(const ValueKey('tf-budget')), '30000');
    await tester.ensureVisible(find.byKey(const ValueKey('tf-areas')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('tf-areas')), 'Kondapur');
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pumpAndSettle();
    await tapKey('tf-next');

    expect(find.text('The home you want'), findsOneWidget);
    await tapKey('tf-next');
    expect(find.text('Pick at least one'), findsWidgets);
    await tapKey('tf-rooms-2 BHK');
    await tapKey('tf-furnished-Any');
    await tester.ensureVisible(find.text('Family'));
    await tester.tap(find.text('Family'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Move-in date'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Move-in date'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    await tapKey('tf-next');

    expect(find.text('A little more about you'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('tf-send')));
    await tester.pumpAndSettle();
    expect(find.text('Thank you, Ravi!'), findsOneWidget);
  });

  testWidgets("tenant's web form: a cancelled link says so", (tester) async {
    await tester.pumpWidget(const MaterialApp(home: TkwTenantForm(brokerName: 'Aman', linkId: 'abc', state: 'cancelled')));
    await tester.pumpAndSettle();
    expect(find.text('This link is no longer open'), findsOneWidget);
  });
}
