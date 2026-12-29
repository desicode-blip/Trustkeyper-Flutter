import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:trustkeyper/src/core/routing/app_router.dart';
import 'package:trustkeyper/src/features/broker/data/broker_repository.dart';
import 'package:trustkeyper/src/features/broker/data/bank_push.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_access_gate.dart';

void main() {
  test(
    'only a bank verification notification requests a saved status read',
    () {
      expect(
        isBankAlert({'kind': 'tk2_reminder', 'category': 'bank_verified'}),
        isTrue,
      );
      expect(
        isBankAlert({'kind': 'tk2_reminder', 'category': 'booking'}),
        isFalse,
      );
      expect(isBankAlert({'category': 'bank_verified'}), isFalse);
    },
  );
  late StreamController<BrokerProfile> profiles;
  late Future<Map<String, dynamic>> Function() status;
  late int checks, opened, mounted, signedOut;
  late bool editing;

  void profile(String approval) => profiles.add(
    BrokerProfile(
      displayName: 'Broker',
      email: '',
      phone: '',
      approvalStatus: approval,
    ),
  );
  setUp(() {
    profiles = StreamController.broadcast();
    checks = opened = mounted = signedOut = 0;
    editing = false;
    status = () async => {'state': 'new'};
  });
  tearDown(() => profiles.close());
  Widget gate(Widget child) => BrokerAccessGate(
    profiles: () => profiles.stream,
    checkBank: () {
      checks++;
      return status();
    },
    signOut: () async {
      signedOut++;
    },
    openBank: (_, edit) async {
      opened++;
      editing = edit;
    },
    child: child,
  );
  Future<void> start(WidgetTester tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: gate(
          Builder(
            builder: (context) {
              mounted++;
              return const Text('Broker desk');
            },
          ),
        ),
      ),
    );
    await tester.pump();
  }

  testWidgets('pending desk stops observing after verification and on resume', (
    tester,
  ) async {
    var reads = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: BrokerAccessGate(
          profiles: () => profiles.stream,
          checkBank: () async {
            checks++;
            return {'state': 'pending'};
          },
          pendingSnapshot: () async {
            reads++;
            return {'state': 'verified', 'bankVerifiedAtMs': 123};
          },
          signOut: () async {},
          openBank: (_, _) async {},
          child: const Text('Broker desk'),
        ),
      ),
    );
    profile('approved');
    await tester.pumpAndSettle();
    expect(find.text('Verification pending'), findsOneWidget);
    await tester.pump(const Duration(minutes: 1));
    await tester.pumpAndSettle();
    expect(find.text('Broker desk'), findsOneWidget);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump(const Duration(minutes: 5));
    expect(reads, 1);
    expect(checks, 1);
  });

  testWidgets('sign out remains available while approval is pending', (
    tester,
  ) async {
    final router = GoRouter(
      initialLocation: '/broker',
      routes: [
        GoRoute(
          path: '/broker',
          builder: (_, _) => gate(const Text('Broker desk')),
        ),
        GoRoute(path: '/login', builder: (_, _) => const Text('Log in')),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(routerConfig: router));
    profile('pending');
    await tester.pumpAndSettle();
    await tester.tap(find.text('Sign out'));
    await tester.pumpAndSettle();
    expect(signedOut, 1);
    expect(find.text('Log in'), findsOneWidget);
  });

  testWidgets(
    'editing a verified bank relocks the desk pending a fresh review',
    (tester) async {
      status = () async => {'state': 'verified'};
      await start(tester);
      profile('approved');
      await tester.pumpAndSettle();
      final ready = tester.element(find.text('Broker desk'));
      status = () async => {'state': 'changing'};
      BrokerAccess.of(ready)!.refresh();
      await tester.pumpAndSettle();
      expect(find.text('Broker desk'), findsNothing);
      expect(find.text('Bank update pending'), findsOneWidget);
    },
  );

  test('every mobile broker path is inside the protected navigator', () {
    final routes = appRouter.configuration.routes;
    final shell = routes.whereType<ShellRoute>().single;
    expect(
      routes.whereType<GoRoute>().any((r) => r.path.startsWith('/broker')),
      isFalse,
    );
    expect(
      shell.routes.whereType<GoRoute>().map((r) => r.path),
      containsAll([
        '/broker',
        '/broker/approval',
        '/broker/start',
        '/broker/updates',
        '/broker/property',
        '/broker/agreement',
        '/broker/bank',
      ]),
    );
    expect(
      routes.whereType<GoRoute>().map((r) => r.path),
      containsAll(['/tenant', '/owner', '/admin']),
    );
  });

  testWidgets(
    'Payments guides signup and business tools never mount before both checks',
    (tester) async {
      await start(tester);
      profile('pending');
      await tester.pumpAndSettle();
      expect(checks, 0);
      expect(find.text('Payments'), findsNWidgets(2));
      for (final label in ['Home', 'Agreements', 'Records', 'Profile']) {
        await tester.tap(find.text(label));
        await tester.pump();
        expect(mounted, 0);
      }
      expect(find.byIcon(Icons.lock_outline), findsNWidgets(5));
      expect(find.text('Add bank account'), findsNothing);
      profile('approved');
      await tester.pumpAndSettle();
      expect(find.text('Add bank account'), findsOneWidget);
      status = () async => {'state': 'pending'};
      await tester.ensureVisible(find.text('Add bank account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Add bank account'));
      await tester.pumpAndSettle();
      expect(opened, 1);
      expect(editing, isFalse);
      expect(find.text('Verification pending'), findsOneWidget);
      expect(mounted, 0);
      status = () async => {'state': 'verified'};
      await tester.ensureVisible(find.text('Refresh status'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Refresh status'));
      await tester.pumpAndSettle();
      expect(find.text('Broker desk'), findsOneWidget);
      profile('rejected');
      await tester.pumpAndSettle();
      expect(find.text('Broker desk'), findsNothing);
      expect(find.textContaining('Profile not approved'), findsOneWidget);
    },
  );

  testWidgets('a late successful bank response cannot undo revoked approval', (
    tester,
  ) async {
    final reply = Completer<Map<String, dynamic>>();
    status = () => reply.future;
    await start(tester);
    profile('approved');
    await tester.pump();
    expect(checks, 1);
    profile('pending');
    await tester.pump();
    reply.complete({'state': 'verified'});
    await tester.pumpAndSettle();
    expect(mounted, 0);
  });

  testWidgets(
    'review shows provider reason and edit opens guarded help on a narrow phone',
    (tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      status = () async => {
        'state': 'review',
        'reason': 'Missing Route product reference.',
      };
      await start(tester);
      profile('approved');
      await tester.pumpAndSettle();
      await tester.scrollUntilVisible(find.text('Edit bank account'), 180);
      expect(find.text('Missing Route product reference.'), findsOneWidget);
      await tester.ensureVisible(find.text('Edit bank account'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Edit bank account'));
      await tester.pumpAndSettle();
      expect(editing, isTrue);
      expect(mounted, 0);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('verified bank survives resume without a provider check', (
    tester,
  ) async {
    status = () async => {'state': 'verified'};
    await start(tester);
    profile('approved');
    await tester.pumpAndSettle();
    expect(find.text('Broker desk'), findsOneWidget);
    status = () async => throw Exception('offline');
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pumpAndSettle();
    expect(checks, 1);
    expect(find.text('Broker desk'), findsOneWidget);
    final context = tester.element(find.text('Broker desk'));
    BrokerAccess.of(context)!.refresh();
    await tester.pumpAndSettle();
    expect(checks, 2);
    expect(find.text('Status unavailable'), findsOneWidget);
    expect(find.text('Broker desk'), findsNothing);
  });

  for (final value in [
    'changing',
    'unconfirmed',
    'rejected',
    'paused',
    'unknown',
    'profile',
    'sending',
    'pending',
  ]) {
    testWidgets('$value never unlocks a private deep link', (tester) async {
      status = () async => {'state': value};
      final router = GoRouter(
        initialLocation: '/broker/updates',
        routes: [
          ShellRoute(
            builder: (context, state, child) => gate(child),
            routes: [
              GoRoute(
                path: '/broker/updates',
                builder: (context, state) => const Text('Private updates'),
              ),
            ],
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      profile('approved');
      await tester.pumpAndSettle();
      expect(find.text('Private updates'), findsNothing);
      expect(find.text('Unlock your broker account'), findsOneWidget);
    });
  }
}
