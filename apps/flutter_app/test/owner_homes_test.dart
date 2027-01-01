import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/core/testing/owner_homes_fixture.dart';
import 'package:trustkeyper/src/core/testing/participant_fixture.dart';
import 'package:trustkeyper/src/core/theme/app_theme.dart';
import 'package:trustkeyper/src/features/auth/data/account_roles.dart';
import 'package:trustkeyper/src/features/auth/data/firebase_auth_service.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_desk_gate.dart';
import 'package:trustkeyper/src/features/owner/data/owner_homes.dart';
import 'package:trustkeyper/src/features/participants/presentation/participant_workspace_screen.dart';

class _Agent implements AccountRoleGateway {
  @override
  Future<AccountRoles> read() async => const AccountRoles(name: 'Asha', roles: ['broker']);
  @override
  Future<String> select(String role) async => '/broker';
  @override
  Future<String> add(String role) async => '/broker';
}

void main() {
  Future<void> open(WidgetTester tester, OfflineOwnerHomes homes, {int tab = 0, double width = 390}) async {
    tester.view.physicalSize = Size(width, 6000);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final fixture = OfflineParticipantFixture(empty: true);
    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.light,
        home: ParticipantWorkspaceScreen(
          repository: fixture,
          role: 'owner',
          identity: OfflineParticipantFixture.owner,
          homes: homes,
          initialTab: tab,
          now: DateTime(2026, 10, 9),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  for (final width in [320.0, 390.0, 1280.0]) {
    testWidgets('owner sees vacant, occupied and this month at $width px', (tester) async {
      await open(tester, OfflineOwnerHomes(), width: width);
      expect(find.text('2 homes · 1 occupied · 1 vacant'), findsOneWidget);
      expect(find.text('Occupied'), findsOneWidget);
      expect(find.text('Vacant'), findsOneWidget);
      expect(find.text('Received in October'), findsOneWidget);
      expect(find.text('₹25,000'), findsOneWidget);
      expect(find.textContaining('No linked records'), findsNothing);
      expect(tester.takeException(), isNull);
      await tester.tap(find.text('2 BHK · Sunrise Residency'));
      await tester.pumpAndSettle();
      expect(find.text('₹25,000 a month'), findsOneWidget);
      expect(find.text('Confidential · only for you'), findsOneWidget);
      expect(find.text('Part received'), findsOneWidget);
      expect(find.text('Flat 402, Sunrise Residency, Kondapur, Hyderabad'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('money lists every month and says who marked it', (tester) async {
    await open(tester, OfflineOwnerHomes(), tab: 2);
    expect(find.text('September 2026'), findsOneWidget);
    expect(find.text('With your agent'), findsOneWidget);
    expect(find.textContaining('not a bank record'), findsOneWidget);
  });

  testWidgets('a vacant home shows no money received', (tester) async {
    await open(tester, OfflineOwnerHomes('vacant'));
    expect(find.textContaining('Received in'), findsNothing);
    expect(find.text('₹42,000 a month expected'), findsOneWidget);
  });

  testWidgets('no homes, unfinished link, and a failed load that is tried again', (tester) async {
    await open(tester, OfflineOwnerHomes('empty'));
    expect(find.textContaining('No homes here yet'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await open(tester, OfflineOwnerHomes('waiting'));
    expect(find.text('Green Villa · details not sent yet'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    final homes = OfflineOwnerHomes('fail');
    await open(tester, homes);
    expect(find.textContaining('Could not load your homes'), findsOneWidget);
    homes.kind = 'all';
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.text('Occupied'), findsOneWidget);
  });

  testWidgets('a person who is not an approved agent but has a home goes to the owner page', (tester) async {
    for (final (kind, goes) in [('all', true), ('waiting', true), ('empty', false), ('fail', false)]) {
      var owner = false;
      await tester.pumpWidget(
        MaterialApp(
          key: ValueKey(kind),
          home: BrokerDeskGate(gateway: _Agent(), homes: OfflineOwnerHomes(kind), onOwner: () => owner = true),
        ),
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));
      expect(owner, goes, reason: kind);
      expect(find.text('You are not authorised as a property agent yet'), goes ? findsNothing : findsOneWidget);
    }
  });

  test('unknown or missing values never break the page', () {
    final home = OwnerHomes.fromJson({
      'homes': [
        {'id': 'x', 'state': 'new', 'months': [{'month': 'bad'}], 'details': null},
      ],
    }).homes.single;
    expect(home.title, 'Your home');
    expect(home.state, OwnerHomeState.vacant);
    expect(OwnerHomes.fromJson(null).isEmpty, isTrue);
    expect(FirebaseAuthService.ownerEntry, isFalse);
  });
}
