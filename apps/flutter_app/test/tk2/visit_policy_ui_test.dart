import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_visits.dart';
import 'package:trustkeyper/src/tkweb/tkweb_session.dart';
import 'package:trustkeyper/src/tkweb/tkweb_tenant.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  testWidgets(
    'tenant sees the split before paying and dismissing a warning keeps the booking',
    (t) async {
      await t.binding.setSurfaceSize(const Size(360, 660));
      addTearDown(() => t.binding.setSurfaceSize(null));
      final store = Tk2Store.instance;
      await store.load();
      final home = store.shown.first;
      final at = DateTime.now().add(const Duration(hours: 1));
      await t.pumpWidget(
        MaterialApp(
          home: TkwPay(listingId: home.id, at: at),
        ),
      );
      await t.pumpAndSettle();
      expect(find.textContaining('10%) back'), findsOneWidget);
      final visit = await store.bookVisit(
        listingId: home.id,
        name: 'Tenant',
        phone: '',
        at: at,
      );
      TkwSession.instance.trips[home.id] = {'visitId': visit.id, 'step': 0};
      await t.pumpWidget(
        MaterialApp(home: TkwStep(listingId: home.id, index: 0)),
      );
      await t.pumpAndSettle();
      for (final dismiss in [true, false]) {
        final button = find.text('Cancel visit');
        await t.scrollUntilVisible(
          button,
          230,
          scrollable: find.byType(Scrollable).first,
        );
        await t.pumpAndSettle();
        await t.tap(button);
        await t.pumpAndSettle();
        expect(find.textContaining('10%) back'), findsOneWidget);
        if (dismiss) {
          await t.tapAt(const Offset(10, 10));
          await t.pumpAndSettle();
          expect(store.visits.single.upcoming, isTrue);
        } else {
          await t.tap(button.last);
          await t.pumpAndSettle();
          expect(store.visits.single.customerRefundPaise, visit.fee * 10);
          expect(store.visits.single.brokerSharePaise, visit.fee * 50);
        }
      }
    },
  );

  testWidgets(
    'property agent confirms the penalty and sees zero before entering the next code',
    (t) async {
      await t.binding.setSurfaceSize(const Size(360, 680));
      addTearDown(() => t.binding.setSurfaceSize(null));
      final store = Tk2Store.forTest();
      await store.load();
      final id = store.shown.first.id;
      Future<Tk2Visit> book() => store.bookVisit(
        listingId: id,
        name: 'Tenant',
        phone: '',
        at: DateTime.now(),
      );
      var visit = await book();
      await t.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Builder(
              builder: (ctx) => TextButton(
                onPressed: () => showTk2Visit(ctx, store, visit),
                child: const Text('Open'),
              ),
            ),
          ),
        ),
      );
      Future<void> tap(String label) async {
        final button = find.text(label);
        await t.ensureVisible(button);
        await t.pumpAndSettle();
        await t.tap(button);
        await t.pumpAndSettle();
      }

      await tap('Open');
      await tap('Cancel visit');
      expect(find.textContaining('TrustKeyper keeps 100%'), findsOneWidget);
      await tap('Go back');
      expect(store.freeVisitsDue, 0);
      await tap('Cancel visit');
      await t.tap(find.text('Cancel visit').last);
      await t.pumpAndSettle();
      expect(store.freeVisitsDue, 1);
      visit = await book();
      await tap('Open');
      expect(find.text('Confirm free visit · ₹0'), findsOneWidget);
      expect(
        find.textContaining('Free visit if completed next'),
        findsOneWidget,
      );
    },
  );
}
