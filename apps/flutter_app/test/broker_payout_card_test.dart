import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/payments/presentation/broker_payout_card.dart';

import 'package:trustkeyper/src/features/payments/presentation/broker_bank_summary.dart';

void main() {
  Map<String, dynamic>? sent, changed;
  Widget page(String state) => MaterialApp(
    home: Scaffold(
      body: SingleChildScrollView(
        child: SizedBox(
          width: 320,
          child: BrokerPayoutCard(
            key: ValueKey(state),
            status: {'state': state, 'canEdit': state == 'verified'},
            changeBank: (data) => changed = data,
            busy: false,
            refresh: () {},
            register: (_) {},
            submit: (data) => sent = data,
          ),
        ),
      ),
    ),
  );

  testWidgets(
    'Only approved brokers without an active application see bank fields',
    (tester) async {
      for (final state in [
        'register',
        'profile',
        'pending',
        'verified',
        'paused',
        'review',
      ]) {
        await tester.pumpWidget(page(state));
        expect(find.text('IFSC'), findsNothing);
        expect(find.text('Submit for verification'), findsNothing);
        if (state == 'verified') {
          expect(find.text('Payouts verified'), findsOneWidget);
        }
      }
    },
  );

  testWidgets('Payments always explains the next bank action', (tester) async {
    var count = 0;
    for (final entry in {
      'new': 'Add bank account',
      'verified': 'Edit bank account',
      'pending': 'Check bank status',
      'changing': 'Check bank status',
      'error': 'Retry bank check',
    }.entries) {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SizedBox(
              width: 300,
              child: BrokerBankSummary(
                bank: {'state': entry.key, 'canEdit': true, 'last2': '99'},
                open: () => count++,
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text(entry.value));
      await tester.pump();
      if (entry.key == 'verified') {
        expect(find.textContaining('ending in 99'), findsOneWidget);
      }
    }
    expect(count, 5);
  });

  testWidgets('Edits require confirmation and do not resubmit PAN or email', (
    tester,
  ) async {
    await tester.pumpWidget(page('verified'));
    await tester.tap(find.text('Edit bank account'));
    await tester.pumpAndSettle();
    final fields = find.byType(TextFormField);
    expect(fields, findsNWidgets(4));
    const values = [
      'Example Broker',
      '000000000099',
      '000000000099',
      'zzzz0000000',
    ];
    for (var i = 0; i < values.length; i++) {
      await tester.enterText(fields.at(i), values[i]);
    }
    final action = find.text('Verify new bank account');
    await tester.ensureVisible(action);
    await tester.pumpAndSettle();
    await tester.tap(action);
    await tester.pumpAndSettle();
    expect(changed, isNull);
    await tester.ensureVisible(find.byType(Checkbox));
    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    await tester.ensureVisible(action);
    await tester.tap(action);
    await tester.pumpAndSettle();
    expect(changed?['ifsc'], 'ZZZZ0000000');
    expect(changed?.containsKey('pan'), false);
    expect(changed?.containsKey('email'), false);
    expect(sent, isNull);
  });

  testWidgets('Confirmation and consent required before submission', (
    tester,
  ) async {
    await tester.pumpWidget(page('new'));
    expect(find.text('Individual PAN'), findsNothing);
    expect(
      tester
          .widgetList<TextField>(find.byType(TextField))
          .where((field) => field.obscureText),
      hasLength(2),
    );
    final fields = find.byType(TextFormField);
    const values = [
      'Example Broker',
      'broker@example.org',
      '000000000099',
      '000000000098',
      'zzzz0000000',
    ];
    for (var i = 0; i < values.length; i++) {
      await tester.enterText(fields.at(i), values[i]);
    }
    final submit = find.text('Submit for verification');
    Future<void> send() async {
      await tester.pumpAndSettle();
      await tester.ensureVisible(submit);
      await tester.pumpAndSettle();
      await tester.tap(submit);
      await tester.pumpAndSettle();
    }

    await send();
    expect(sent, isNull);
    expect(find.text('The account numbers must match'), findsOneWidget);
    await tester.enterText(fields.at(3), values[2]);
    await send();
    expect(sent, isNull);
    await tester.ensureVisible(find.byType(Checkbox));
    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    await send();
    expect(sent?['consent'], true);
    expect(sent?['ifsc'], 'ZZZZ0000000');
    expect(sent?.containsKey('pan'), false);
  });
}
