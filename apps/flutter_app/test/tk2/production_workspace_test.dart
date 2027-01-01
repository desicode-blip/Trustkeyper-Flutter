import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_access_gate.dart';
import 'package:trustkeyper/src/tk2/tk2_app.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_notes.dart';

void main() {
  test('one read receipt per verified bank, scoped to the property agent', () async {
    SharedPreferences.setMockInitialValues({});
    final now = DateTime.now();
    final first = Tk2Store.brokerSession('first');
    await first.load();
    expect(tk2Notes(first, now), isEmpty);
    first.bankVerifiedAtMs = 123;
    final note = tk2Notes(first, now).single;
    expect(note.kind, 'money');
    expect(note.title, 'Payout bank verified');
    await first.readNote(note.id);
    final reopened = Tk2Store.brokerSession('first');
    await reopened.load();
    expect(reopened.bankVerifiedAtMs, isNull);
    reopened.bankVerifiedAtMs = 123;
    expect(tk2UnreadNotes(reopened, now), 0);
    reopened.bankVerifiedAtMs = 456;
    expect(tk2UnreadNotes(reopened, now), 1);
    expect(tk2Notes(Tk2Store.brokerSession('second'), now), isEmpty);
  });
  test(
    'switching production property agents isolates local drafts and rejects a changed session',
    () async {
      SharedPreferences.setMockInitialValues({});
      final first = Tk2Store.brokerSession('first');
      await first.load();
      await first.setBroker('First', '+919000000123');
      final second = Tk2Store.brokerSession('second');
      await second.load();
      expect(second.brokerName, isEmpty);
      await expectLater(
        first.bindRecords('second', '+919000000123'),
        throwsStateError,
      );
      final reopened = Tk2Store.brokerSession('first');
      await reopened.load();
      expect(reopened.brokerName, 'First');
    },
  );

  testWidgets(
    'verified workspace opens property onboarding and keeps creation out of Payments',
    (tester) async {
      tester.view.physicalSize = const Size(1170, 2532);
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      SharedPreferences.setMockInitialValues({});
      final store = Tk2Store.brokerSession('broker');
      await store.load();
      await store.setBroker('Agent', '+919000000123');
      store.bankVerifiedAtMs = DateTime.now().millisecondsSinceEpoch;
      final router = GoRouter(
        initialLocation: '/broker',
        routes: [
          GoRoute(
            path: '/broker',
            builder: (_, state) => BrokerAccess(
              bank: const {'state': 'verified'},
              readBank: () async {},
              refresh: () async {},
              child: TrustKeeper2App(
                store: store,
                authenticatedWorkspace: true,
              ),
            ),
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.pumpAndSettle();
      for (final title in ['Properties', 'Tenants', 'Plan', 'Payments']) {
        expect(find.text(title), findsWidgets);
      }
      expect(find.text('Make rent agreement'), findsNothing);
      await tester.tap(find.byTooltip('Notifications'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Payout bank verified'));
      await tester.pumpAndSettle();
      expect(tk2UnreadNotes(store, DateTime.now()), 0);
      await tester.pumpAndSettle();
      expect(find.text('Visit payments'), findsOneWidget);
      expect(find.text('Create visit link'), findsNothing);
      expect(find.text('Share a visit'), findsNothing);
      await tester.tap(find.text('Home').last);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Add').first);
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, 'Garden flat');
      await tester.tap(find.text('Next'));
      await tester.pumpAndSettle();
      expect(find.text('Add manually'), findsOneWidget);
      expect(find.text('Send link to owner'), findsOneWidget);
    },
  );
}
