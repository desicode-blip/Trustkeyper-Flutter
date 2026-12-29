import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/tk2/tk2_customer.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tkweb/tenant_visits.dart';
import 'package:trustkeyper/src/tkweb/tkweb_tenant.dart';
import 'package:trustkeyper/src/tkweb/tkweb_session.dart';
import 'package:shared_preferences/shared_preferences.dart';

Tk2Visit sample(
  String id,
  int hour, {
  String user = 'tenant',
  String home = 'home',
  String status = VisitStatus.booked,
}) => Tk2Visit.fromJson({
  'id': id,
  'customerUid': user,
  'listingId': home,
  'listingTitle': 'Home $id',
  'at': DateTime(2026, 12, 28, hour).millisecondsSinceEpoch,
  'fee': 10,
  'status': status,
  'code': '1234',
});

void main() {
  test(
    'server booking wins with an empty local trip or a new share timestamp',
    () {
      final session = TkwSession.instance;
      session.trips.clear();
      final mine = tenantHistory([
        sample('paid', 13),
        sample('other', 11, home: 'other'),
      ], 'tenant');
      expect(activeBooking(mine, 'home')?.id, 'paid');
      session.trips['home'] = {'link': 100};
      session.openedLink = 101;
      expect(session.bookAgain('home'), isTrue);
      expect(activeBooking(mine, 'home')?.id, 'paid');
      expect(activeBooking(mine, 'new'), isNull);
    },
  );
  test('another login and signed-out sessions never see visits', () {
    final rows = [
      sample('a', 13),
      sample('b', 11, user: 'second'),
      sample('c', 9, user: ''),
    ];
    expect(tenantHistory(rows, null), isEmpty);
    expect(tenantHistory(rows, ''), isEmpty);
    expect(tenantHistory(rows, 'second').single.id, 'b');
  });
  test(
    'sort active visits soonest first and history newest first, without blocking rebooking',
    () {
      final rows = tenantHistory([
        sample('older', 8, status: VisitStatus.done),
        sample('later', 16, home: 'other'),
        sample('newer', 11, status: VisitStatus.cancelled),
        sample('first', 12, home: 'other'),
      ], 'tenant');
      expect(rows.map((e) => e.id), ['first', 'later', 'newer', 'older']);
      expect(activeBooking(rows, 'home'), isNull);
      expect(activeBooking(rows, 'other')?.id, 'first');
      expect(
        Tk2Visit.fromJson(
          rows.first.withStatus(VisitStatus.done).toJson(),
        ).listingTitle,
        'Home first',
      );
    },
  );
  testWidgets(
    'active, completed and cancelled receipts remain separate for one listing',
    (tester) async {
      final visits = tenantHistory([
        sample('a', 10),
        sample('b', 9, status: VisitStatus.done),
        sample('c', 8, status: VisitStatus.noShow),
      ], 'tenant');
      String? opened;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: TenantVisitList(visits: visits, onOpen: (v) => opened = v.id),
          ),
        ),
      );
      for (final title in [
        'Active (1)',
        'Completed (1)',
        'Cancelled and missed (1)',
      ]) {
        expect(find.text(title), findsOneWidget);
      }
      expect(find.textContaining('1234'), findsNothing);
      await tester.tap(find.text('Home b'));
      expect(opened, 'b');
      await tester.tap(find.text('Home a'));
      expect(opened, 'a');
      expect(tester.takeException(), isNull);
    },
  );
  testWidgets('empty account has clear states', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: TenantVisitList(visits: const [], onOpen: (_) {}),
        ),
      ),
    );
    expect(find.text('Active (0)'), findsOneWidget);
    expect(find.text('Completed (0)'), findsOneWidget);
    expect(find.textContaining('No active visits'), findsOneWidget);
  });
  testWidgets(
    'My visits on the property opens phone login without a slot or checkout',
    (tester) async {
      SharedPreferences.setMockInitialValues({});
      final store = Tk2Store.instance;
      await store.putListing(Tk2Listing.example);
      await tester.pumpWidget(
        MaterialApp(
          home: Tk2CustomerPage(
            store: store,
            id: Tk2Listing.example.id,
            preview: false,
            visitsAction: const MyVisitsAction(),
          ),
        ),
      );
      await tester.tap(find.text('My visits'));
      await tester.pumpAndSettle();
      expect(find.textContaining('same phone number'), findsOneWidget);
      expect(find.byType(TkwPay), findsNothing);
    },
  );
}
