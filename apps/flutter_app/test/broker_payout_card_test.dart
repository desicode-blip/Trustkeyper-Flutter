import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/payments/presentation/broker_payout_card.dart';

import 'package:trustkeyper/src/features/payments/presentation/broker_bank_summary.dart';

void main() {
  testWidgets(
    'submission displays progress and disables repeated submissions',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: BrokerPayoutCard(
                status: const {'state': 'new'},
                busy: true,
                register: (_) {},
                submit: (_) => fail('Submitted twice'),
                refresh: () {},
              ),
            ),
          ),
        ),
      );
      expect(find.text('Submitting…'), findsOneWidget);
      expect(find.textContaining('do not submit again'), findsOneWidget);
      expect(
        tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
        isNull,
      );
    },
  );

  test('pending and legacy verification replies give safe next steps', () {
    expect(
      const BankStatus({
        'state': 'pending',
        'reason': 'Refresh later.',
      }).message,
      'Refresh later.',
    );
    const old = BankStatus({
      'state': 'review',
      'reason':
          'Razorpay did not return one settlement bank account. Contact TrustKeyper to check the link.',
    });
    expect(old.message, contains('Do not register again'));
    expect(old.verified || old.canReplace, isFalse);
  });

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
    'Only approved property agents without an active application see bank fields',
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
          expect(find.text('Check payout status'), findsNothing);
        }
      }
    },
  );

  testWidgets(
    'Payments shows a distinct status, edit and refresh for each outcome',
    (tester) async {
      var edits = 0, refreshes = 0;
      for (final entry in {
        'new': 'Bank account needed',
        'verified': 'Verified',
        'pending': 'Verification pending',
        'changing': 'Bank update pending',
        'error': 'Status unavailable',
        'sending': 'Submission unconfirmed',
        'review': 'Review required',
        'unconfirmed': 'Registration unresolved',
        'correction': 'Registration failed',
        'rejected': 'Verification failed',
      }.entries) {
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SizedBox(
                width: 300,
                child: BrokerBankSummary(
                  bank: {
                    'state': entry.key,
                    'last2': '99',
                    if (entry.key == 'correction') 'reason': 'Check your IFSC.',
                  },
                  open: () => edits++,
                  refresh: () => refreshes++,
                ),
              ),
            ),
          ),
        );
        expect(find.text(entry.value), findsOneWidget);
        if (entry.key == 'correction') {
          expect(find.text('Check your IFSC.'), findsOneWidget);
        }
        if (entry.key == 'verified') {
          expect(find.text('Refresh status'), findsNothing);
        } else if (entry.key != 'new') {
          await tester.tap(find.text('Refresh status'));
          await tester.pump();
        }
        await tester.tap(
          find.text(
            entry.key == 'new' ? 'Add bank account' : 'Edit bank account',
          ),
        );
        await tester.pump();
      }
      expect(edits, 10);
      expect(refreshes, 8);
    },
  );

  testWidgets('An unresolved request cannot silently create another account', (
    tester,
  ) async {
    await tester.pumpWidget(page('unconfirmed'));
    await tester.tap(find.text('Edit bank account'));
    await tester.pumpAndSettle();
    expect(find.text('Call TrustKeyper'), findsOneWidget);
    expect(find.text('Submit for verification'), findsNothing);
    expect(find.byType(TextFormField), findsNothing);
  });

  testWidgets(
    'Matched pending and rejected banks use replacement, not registration',
    (tester) async {
      for (final state in ['pending', 'rejected']) {
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: BrokerPayoutCard(
                  key: ValueKey(state),
                  status: {'state': state, 'canEdit': true},
                  busy: false,
                  refresh: () {},
                  submit: (_) => fail('duplicate registration'),
                  changeBank: (_) {},
                  register: (_) {},
                  startEditing: true,
                ),
              ),
            ),
          ),
        );
        expect(find.text('Verify new bank account'), findsOneWidget);
        expect(find.byType(TextFormField), findsNWidgets(4));
        expect(find.text('Submit for verification'), findsNothing);
      }
    },
  );

  testWidgets('Edits require confirmation and do not resubmit PAN or email', (
    tester,
  ) async {
    await tester.pumpWidget(page('verified'));
    await tester.tap(find.text('Edit bank account'));
    await tester.pumpAndSettle();
    final fields = find.byType(TextFormField);
    expect(fields, findsNWidgets(4));
    const values = [
      'Example Agent',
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
      'Example Agent',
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
