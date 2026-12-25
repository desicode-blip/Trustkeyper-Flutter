import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/payments/presentation/broker_payout_card.dart';

void main() {
  Map<String, dynamic>? sent;
  Widget page(String state) => MaterialApp(
    home: Scaffold(
      body: SingleChildScrollView(
        child: SizedBox(
          width: 320,
          child: BrokerPayoutCard(
            key: ValueKey(state),
            status: {'state': state},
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
        if (state == 'verified')
          expect(find.text('Payouts verified'), findsOneWidget);
      }
    },
  );

  testWidgets('Confirmation and consent required before submission', (
    tester,
  ) async {
    await tester.pumpWidget(page('new'));
    final fields = find.byType(TextFormField);
    const values = [
      'Example Broker',
      'broker@example.org',
      'zzzpz1234z',
      '000000000099',
      '000000000098',
      'zzzz0000000',
    ];
    for (var i = 0; i < values.length; i++) {
      await tester.enterText(fields.at(i), values[i]);
    }
    final submit = find.text('Submit for verification');
    Future<void> send() async {
      await tester.ensureVisible(submit);
      await tester.pumpAndSettle();
      await tester.tap(submit);
      await tester.pumpAndSettle();
    }

    await send();
    expect(sent, isNull);
    expect(find.text('The account numbers must match'), findsOneWidget);
    await tester.enterText(fields.at(4), values[3]);
    await send();
    expect(sent, isNull);
    await tester.ensureVisible(find.byType(Checkbox));
    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    await send();
    expect(sent?['consent'], true);
    expect(sent?['ifsc'], 'ZZZZ0000000');
    expect(sent?['pan'], 'ZZZPZ1234Z');
  });
}
