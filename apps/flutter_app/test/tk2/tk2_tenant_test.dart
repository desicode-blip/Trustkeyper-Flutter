import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/features/broker/data/broker_property_repository.dart';
import 'package:trustkeyper/src/tk2/tk2_app.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_tenant.dart';
import 'package:trustkeyper/src/tk2/tk2_today.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  Future<Tk2Listing> add(Tk2Store store, String rooms, int rent, {String furnishing = 'Semi', String locality = 'Gachibowli', String tenants = 'Anyone', bool pets = true, String from = ''}) async {
    final p = await store.saveProperty(
      BrokerProperty(id: '', name: rooms, address: locality, rooms: rooms, floor: 1, totalFloors: 2, furnishing: furnishing, inventory: {}),
    );
    final l = store.listing(p.id)!.copyWith(rent: rent, locality: locality, tenants: tenants, pets: pets, availableFrom: from);
    await store.putListing(l);
    return l;
  }

  const base = Tk2Tenant(
    id: '',
    name: 'Ravi Kumar',
    phone: '9000000001',
    budget: 30000,
    areas: 'Gachibowli',
    space: 'Entire home',
    rooms: '2 BHK',
    furnished: 'Any',
    tenantType: 'Family',
    moveIn: '2026-12-20',
  );

  test('tenant: required details, saved and loaded again, removed on sign out', () async {
    expect(const Tk2Tenant(id: '', name: '', phone: '').missing, ['name', 'phone', 'budget', 'areas', 'space', 'furnished', 'type', 'moveIn']);
    expect(base.complete, isTrue);
    expect(base.copyWith(space: 'Private room', rooms: '').complete, isTrue); // rooms only for an entire home
    expect(base.copyWith(rooms: '').missing, ['rooms']);

    final store = Tk2Store.forTest();
    await store.load();
    final saved = await store.saveTenant(base.copyWith(brokerage: '15', notes: [(at: 1, text: 'Wants park view')]));
    expect(saved.id, isNotEmpty);
    expect(saved.brokerageFor(30000), 15000);
    expect(store.contacts.first.name, 'Ravi Kumar'); // tenants come first in Share

    final again = Tk2Store.forTest();
    await again.load();
    expect(again.tenants.single.notes.single.text, 'Wants park view');
    expect(again.tenants.single.rooms, '2 BHK');

    await again.forgetDevice();
    expect(again.tenants, isEmpty);
  });

  test('matching: rooms, budget and stretch, furnishing, who can rent, pets, move-in; own area first', () async {
    final store = Tk2Store.forTest();
    await store.load();
    final fits = await add(store, '2 BHK', 28000);
    final otherArea = await add(store, '2 BHK', 29000, locality: 'Kondapur');
    final halfStep = await add(store, '2.5 BHK', 30000);
    await add(store, '3 BHK', 30000); // wrong rooms
    final stretch = await add(store, '2 BHK', 33000);
    await add(store, '2 BHK', 40000); // too costly even with stretch
    await add(store, '2 BHK', 25000, tenants: 'Bachelor male'); // not for families
    final late = await add(store, '2 BHK', 27000, from: '2026-12-30');
    await add(store, '2 BHK', 27000, from: '2027-02-01'); // free too late

    List<String> ids(Tk2Tenant t) => [for (final m in tk2MatchHomes(t, store)) m.listing.id];
    final t = base.copyWith(budgetFlex: 5000);
    final got = ids(t);
    expect(got.toSet(), {fits.id, otherArea.id, halfStep.id, stretch.id, late.id});
    expect(got.last, otherArea.id); // other areas after own area
    expect(got.first, fits.id); // nothing to check comes first, higher rent first
    final s = tk2MatchHomes(t, store).firstWhere((m) => m.listing.id == stretch.id);
    expect(s.confirm, ['₹3,000 over budget']);
    expect(tk2MatchHomes(t, store).firstWhere((m) => m.listing.id == late.id).confirm, ['Free 10 days after move-in']);

    // Pets: only homes that allow them.
    final noPets = await add(store, '2 BHK', 26000, pets: false);
    expect(ids(t), contains(noPets.id));
    expect(ids(t.copyWith(pets: 'yes')), isNot(contains(noPets.id)));
    // Furnishing must agree unless "Any".
    expect(ids(t.copyWith(furnished: 'Full')), isEmpty);
    // Rooms and beds are not matched yet.
    expect(ids(t.copyWith(space: 'Private room')), isEmpty);
  });

  test("today's work: call-backs, homes to share, properties without rent, details to ask", () async {
    final store = Tk2Store.forTest();
    await store.load();
    final now = DateTime(2026, 12, 6, 10);
    expect(tk2TodayTasks(store, const [], now), isEmpty);

    await add(store, '2 BHK', 28000);
    final p = await store.saveProperty(
      BrokerProperty(id: '', name: 'Flat 9', address: 'Madhapur', rooms: '1 BHK', floor: 1, totalFloors: 2, furnishing: 'Empty', inventory: {}),
    );
    final ravi = await store.saveTenant(base);
    await store.saveTenant(base.copyWith(name: 'Sita', phone: '9000000002', followUp: '2026-12-05', followUpWhy: 'Send photos'));
    await store.saveTenant(const Tk2Tenant(id: '', name: 'New person', phone: '9000000003'));

    final tasks = tk2TodayTasks(store, const [], now);
    expect([for (final t in tasks) '${t.kind}:${t.name}'], [
      'followup:Sita',
      'share:Ravi Kumar',
      'rent:Flat 9',
      'details:New person',
    ]);
    expect(tasks.first.reason, 'Send photos');
    expect(tasks[2].id, p.id);

    // Once shared, Ravi's row goes away.
    await store.markShared(ravi.phone, store.listings.firstWhere((l) => l.hasRent).id);
    expect(tk2TodayTasks(store, const [], now).map((t) => t.name), isNot(contains('Ravi Kumar')));
  });

  testWidgets('tenants tab: add a tenant (red in place), see homes that suit and share', (tester) async {
    tester.view.physicalSize = const Size(1800, 3600);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    final store = Tk2Store.forTest();
    await store.load();
    await store.setBroker('Suresh', '+91 9876543210');
    await add(store, '2 BHK', 28000);
    final router = buildTk2Router(store)..go('/home');
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pumpAndSettle();

    // Bottom bar: Home · Properties · Tenants · Visits · Payments (no Profile).
    for (final tab in ['Home', 'Properties', 'Tenants', 'Visits', 'Payments']) {
      expect(find.text(tab), findsWidgets);
    }
    expect(find.text('Profile'), findsNothing);

    await tester.tap(find.text('Tenants').last);
    await tester.pumpAndSettle();
    expect(find.text('No tenants yet'), findsOneWidget);
    await tester.tap(find.text('Add tenant').first);
    await tester.pumpAndSettle();

    // Save with nothing: every missing part turns red at once.
    await tester.scrollUntilVisible(find.text('Save tenant'), 300, scrollable: find.byType(Scrollable).first);
    await tester.tap(find.text('Save tenant'));
    await tester.pumpAndSettle();
    expect(find.text('Fill the boxes in red', skipOffstage: false), findsOneWidget);
    // Home or room, furnished, tenant type (rooms shows after "Entire home").
    expect(find.text('Pick one', skipOffstage: false), findsNWidgets(3));
    expect(store.tenants, isEmpty);

    await tester.scrollUntilVisible(find.widgetWithText(TextField, 'Tenant name'), -300, scrollable: find.byType(Scrollable).first);
    for (final (label, value) in const [
      ('Tenant name', 'Ravi Kumar'),
      ('Contact number', '9000000001'),
      ('Budget / month', '30000'),
      ('Preferred societies or areas', 'Gachibowli'),
    ]) {
      await tester.scrollUntilVisible(find.widgetWithText(TextField, label), 100, scrollable: find.byType(Scrollable).first);
      await tester.enterText(find.widgetWithText(TextField, label), value);
      await tester.pumpAndSettle();
    }
    for (final chip in ['Entire home', '2 BHK', 'Any', 'Family']) {
      await tester.scrollUntilVisible(find.widgetWithText(ChoiceChip, chip), 200, scrollable: find.byType(Scrollable).first);
      await tester.tap(find.widgetWithText(ChoiceChip, chip));
      await tester.pumpAndSettle();
    }
    await tester.scrollUntilVisible(find.text('Move-in date'), 200, scrollable: find.byType(Scrollable).first);
    await tester.tap(find.text('Move-in date'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('Save tenant'), 300, scrollable: find.byType(Scrollable).first);
    await tester.tap(find.text('Save tenant'));
    await tester.pumpAndSettle();

    // Tenant page: call, WhatsApp, the home that suits with Share.
    expect(store.tenants.single.name, 'Ravi Kumar');
    expect(find.text('Call'), findsOneWidget);
    expect(find.text('WhatsApp'), findsOneWidget);
    expect(find.text('Homes for Ravi'), findsOneWidget);
    await tester.tap(find.text('Share'));
    await tester.pumpAndSettle();
    expect(find.text('Share by'), findsOneWidget); // straight to "how", already for Ravi
    await tester.tap(find.text('Send'));
    await tester.pump(const Duration(seconds: 2));
    await tester.pumpAndSettle();
    expect(store.tenants.single.shared, hasLength(1));
    expect(find.text('Sent'), findsOneWidget);
  });

  testWidgets('language: after welcome; English goes on, Hindi and Telugu say coming soon', (tester) async {
    final store = Tk2Store.forTest();
    await store.load();
    final router = buildTk2Router(store)..go('/login?from=onboarding');
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    await tester.pumpAndSettle();
    expect(find.text('Choose your language'), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey('lang-hi')));
    await tester.pumpAndSettle();
    expect(find.text('हिन्दी coming soon'), findsOneWidget);
    await tester.tap(find.text('Choose another language'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('lang-te')));
    await tester.pumpAndSettle();
    expect(find.text('తెలుగు coming soon'), findsOneWidget);
    await tester.tap(find.text('Choose another language'));
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const ValueKey('lang-en')));
    await tester.pumpAndSettle();
    expect(store.language, 'en');
    expect(find.text('Log in or sign up'), findsOneWidget);
  });
}
