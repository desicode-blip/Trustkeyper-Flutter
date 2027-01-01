import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:trustkeyper/src/core/routing/app_router.dart';
import 'package:trustkeyper/src/features/account/data/account_gateway.dart';
import 'package:trustkeyper/src/features/auth/presentation/auth_screens.dart';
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
  late int checks, mounted, signedOut;

  void profile(String approval) => profiles.add(
    BrokerProfile(
      displayName: 'Agent',
      email: '',
      phone: '',
      approvalStatus: approval,
    ),
  );
  setUp(() {
    profiles = StreamController.broadcast();
    checks = mounted = signedOut = 0;
    status = () async => {'state': 'new'};
  });
  tearDown(() => profiles.close());
  Widget gate(Widget child) => BrokerAccessGate(
    pushUid: 'broker',
    profiles: () => profiles.stream,
    checkBank: () {
      checks++;
      return status();
    },
    signOut: () async {
      signedOut++;
    },
    openBank: (_, _) async {},
    child: child,
  );
  Future<void> start(WidgetTester tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: gate(
          Builder(
            builder: (context) {
              mounted++;
              return const Text('Agent desk');
            },
          ),
        ),
      ),
    );
    await tester.pump();
  }

  String bankOf(WidgetTester tester) =>
      BrokerAccess.of(tester.element(find.text('Agent desk')))!.bank['state']
          as String;

  testWidgets('the paused screen waits while this phone deletes the account', (
    tester,
  ) async {
    addTearDown(() => deletingAccountUid = '');
    void pause() => profiles.add(
      const BrokerProfile(
        displayName: '',
        email: '',
        phone: '',
        approvalStatus: 'pending',
        paused: true,
      ),
    );
    await start(tester);
    profile('pending');
    await tester.pump();
    await tester.pump();
    deletingAccountUid = 'broker';
    pause();
    await tester.pump();
    await tester.pump();
    expect(find.text('Agent desk'), findsOneWidget);
    // Anyone else's pause still closes the desk.
    deletingAccountUid = 'someone else';
    pause();
    await tester.pump();
    await tester.pump();
    expect(find.text('Agent desk'), findsNothing);
  });

  testWidgets('a pending bank is watched until Razorpay verifies it', (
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
          child: const Text('Agent desk'),
        ),
      ),
    );
    profile('approved');
    await tester.pumpAndSettle();
    expect(bankOf(tester), 'pending');
    await tester.pump(const Duration(minutes: 1));
    await tester.pumpAndSettle();
    expect(bankOf(tester), 'verified');
    await tester.pump(const Duration(minutes: 5));
    expect(reads, 1);
    expect(checks, 1);
  });

  test('every mobile property agent path is inside the protected navigator', () {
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

  testWidgets('phone sign-in alone opens the desk, whatever the bank says', (
    tester,
  ) async {
    await start(tester);
    for (final approval in ['pending', 'approved']) {
      for (final bank in ['new', 'pending', 'rejected', 'paused', 'changing']) {
        status = () async => {'state': bank};
        profile(approval);
        await tester.pumpAndSettle();
        expect(find.text('Agent desk'), findsOneWidget);
        await BrokerAccess.of(
          tester.element(find.text('Agent desk')),
        )!.refresh();
        await tester.pumpAndSettle();
        expect(bankOf(tester), bank);
        expect(find.text('Unlock your agent account'), findsNothing);
      }
    }
    expect(mounted, 1, reason: 'the workspace is never torn down');
  });

  testWidgets('a rejected or paused property agent is kept out and can sign out', (
    tester,
  ) async {
    await start(tester);
    profile('approved');
    await tester.pumpAndSettle();
    expect(find.text('Agent desk'), findsOneWidget);
    profile('rejected');
    await tester.pumpAndSettle();
    expect(find.text('Agent desk'), findsNothing);
    expect(find.byType(AccountPausedScreen), findsOneWidget);
    profile('approved');
    await tester.pumpAndSettle();
    profiles.add(
      const BrokerProfile(
        displayName: 'Agent',
        email: '',
        phone: '',
        approvalStatus: 'approved',
        paused: true,
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byType(AccountPausedScreen), findsOneWidget);
  });

  testWidgets('a tenant login does not reach property agent screens', (tester) async {
    await start(tester);
    profiles.add(
      const BrokerProfile(
        displayName: 'Tenant',
        email: '',
        phone: '',
        approvalStatus: 'approved',
        roles: ['tenant'],
      ),
    );
    await tester.pumpAndSettle();
    expect(mounted, 0);
    expect(checks, 0);
    await tester.tap(find.text('Sign out'));
    expect(signedOut, 1);
  });

  testWidgets('a late bank reply cannot follow a rejected account', (
    tester,
  ) async {
    final reply = Completer<Map<String, dynamic>>();
    status = () => reply.future;
    await start(tester);
    profile('approved');
    await tester.pump();
    expect(checks, 1);
    profile('rejected');
    await tester.pump();
    reply.complete({'state': 'verified'});
    await tester.pumpAndSettle();
    expect(find.text('Agent desk'), findsNothing);
  });

  testWidgets('a lost connection keeps a verified bank and the open desk', (
    tester,
  ) async {
    status = () async => {'state': 'verified'};
    await start(tester);
    profile('approved');
    await tester.pumpAndSettle();
    status = () async => throw Exception('offline');
    profiles.addError(Exception('offline'));
    await tester.pumpAndSettle();
    await BrokerAccess.of(tester.element(find.text('Agent desk')))!.refresh();
    await tester.pumpAndSettle();
    expect(checks, 2);
    expect(bankOf(tester), 'verified');
  });

  testWidgets('a profile that cannot load offers another try', (tester) async {
    await start(tester);
    profiles.addError(Exception('offline'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Try again'));
    await tester.pump();
    profile('pending');
    await tester.pumpAndSettle();
    expect(find.text('Agent desk'), findsOneWidget);
  });
}
