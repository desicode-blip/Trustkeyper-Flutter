import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/payments/data/finance_gateway.dart';
import 'package:trustkeyper/src/features/payments/presentation/finance_screen.dart';

import 'package:trustkeyper/src/features/payments/presentation/visit_payout_status.dart';

class FakeFinance implements FinanceGateway {
  @override
  String? uid = 'tenant';
  final users = StreamController<String?>.broadcast();
  bool fail = false, operator = false, visit = false;
  String payout = 'below_minimum';
  Completer<Map<String, dynamic>>? pending;
  final calls = <String>[];
  final requests = <Map<String, dynamic>>[];
  List<Map<String, dynamic>> contracts = [];
  @override
  Stream<String?> get userChanges => users.stream;
  @override
  Future<String> operation(String purpose) async => 'synthetic-request';
  @override
  Future<void> pay(String invoiceId) async {
    calls.add('pay:$invoiceId');
  }

  @override
  Future<Map<String, dynamic>> call(
    String action,
    Map<String, dynamic> data,
  ) async {
    calls.add(action);
    if (action == 'Status') {
      requests.add(data);
      if (fail) throw const FinanceFailure('Private error');
      return {'mode': 'test', 'liveEnabled': false, 'payoutStatus': payout};
    }
    if (action == 'Onboard') {
      requests.add(data);
      return {
        'mode': 'test',
        'liveEnabled': false,
        'synthetic': true,
        'bankVerification': 'fixture_only',
      };
    }
    if (action == 'CreateInvoice') requests.add(data);
    if (fail) throw const FinanceFailure('Synthetic request unavailable');
    if (action == 'Catalog') {
      return {'contracts': contracts, 'currentPeriod': '2026-12'};
    }
    if (action == 'List') {
      if (pending != null) return pending!.future;
      return {
        'operator': operator,
        'invoices': [
          {
            'id': 'invoice',
            'title': 'Private tenant invoice',
            if (visit) ...{
              'contractId': 'visit_policy',
              'brokerUid': 'broker',
              'brokerEntitlementPaise': 950,
            },
            'purpose': visit ? 'visit' : 'rent',
            'mode': 'test',
            'status': visit ? 'captured' : 'pending',
            'isPayer': true,
            'amountPaise': 13701,
            'refundedPaise': 0,
            'refundStatus': 'not_requested',
            'transfers': [],
          },
        ],
      };
    }
    return {};
  }
}

void main() {
  testWidgets(
    'receipt refresh is read only, handles failures and distinguishes settlement',
    (tester) async {
      final gateway = FakeFinance();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: VisitPayoutStatus(visitId: 'visit', gateway: gateway),
          ),
        ),
      );
      Future<void> refresh() async {
        await tester.tap(find.text('Check Test payout'));
        await tester.pumpAndSettle();
        expect(gateway.requests.last, {'visitId': 'visit'});
      }

      await refresh();
      expect(find.textContaining('below the ₹1'), findsOneWidget);
      gateway.payout = 'refund_access_denied';
      await refresh();
      expect(find.textContaining('The transfer is paused'), findsOneWidget);
      gateway.payout = 'not_linked';
      await refresh();
      expect(find.textContaining('No Test account linked'), findsOneWidget);
      gateway.fail = true;
      await refresh();
      expect(find.textContaining('Status unavailable'), findsOneWidget);
      gateway.fail = false;
      gateway.payout = 'settled';
      await refresh();
      expect(find.textContaining('No real bank credit'), findsOneWidget);
      expect(gateway.calls, everyElement('Status'));
      await gateway.users.close();
    },
  );

  testWidgets('only operators can explicitly set up the invoice property agent', (
    tester,
  ) async {
    final gateway = FakeFinance()..visit = true;
    await tester.pumpWidget(MaterialApp(home: FinanceScreen(gateway: gateway)));
    await tester.pumpAndSettle();
    final button = find.text('Set up or check Test property agent');
    expect(button, findsNothing);
    gateway.operator = true;
    await tester.pumpWidget(const SizedBox());
    await tester.pumpWidget(MaterialApp(home: FinanceScreen(gateway: gateway)));
    await tester.pumpAndSettle();
    await tester.ensureVisible(button);
    await tester.pumpAndSettle();
    await tester.tap(button);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(gateway.requests, isEmpty);
    await tester.tap(find.text('Set up Test account'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(gateway.requests.first, {
      'contractId': 'visit_policy',
      'recipientUid': 'broker',
      'role': 'broker',
      'requestId': 'synthetic-request',
    });
    expect(gateway.requests.last['checkOnly'], true);
    expect(gateway.calls, isNot(contains('Process')));
    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    await tester.pumpWidget(const SizedBox());
    await gateway.users.close();
  });

  testWidgets('pay ahead sends only selected months and no client prices', (
    tester,
  ) async {
    final gateway = FakeFinance()
      ..contracts = [
        {
          'id': 'contract',
          'title': 'Synthetic contract',
          'tenant': {'uid': 'tenant'},
          'startDate': '2026-12-01',
          'endDate': '2027-03-31',
        },
      ];
    await tester.pumpWidget(MaterialApp(home: FinanceScreen(gateway: gateway)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Choose rental months / pay ahead'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('2027-01'));
    await tester.tap(find.text('2027-02'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Create selected Test invoice'));
    await tester.pumpAndSettle();
    expect(gateway.requests.single['periods'], ['2027-01', '2027-02']);
    expect(gateway.requests.single.containsKey('amountPaise'), isFalse);
    await tester.pumpWidget(const SizedBox());
    await gateway.users.close();
  });
  test('money preserves odd paise', () {
    expect(financeMoney(13701), contains('137.01'));
    expect(financeRows([{}, 'bad', null]), hasLength(1));
  });

  testWidgets(
    'checking an owner account cannot create a bank or claim real verification',
    (tester) async {
      final gateway = FakeFinance()
        ..uid = 'owner'
        ..contracts = [
          {'id': 'sample', 'title': 'Sample'},
        ];
      await tester.pumpWidget(
        MaterialApp(home: FinanceScreen(gateway: gateway)),
      );
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Check my Test bank'));
      await tester.tap(find.text('Check my Test bank'));
      // The busy indicator stays animated until the status dialog closes.
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 350));
      expect(gateway.requests.single, {
        'contractId': 'sample',
        'checkOnly': true,
        'role': 'mine',
      });
      expect(find.textContaining('no verified bank account'), findsOneWidget);
      await tester.tap(find.text('Close'));
      await tester.pumpAndSettle();
      await tester.pumpWidget(const SizedBox());
      await gateway.users.close();
    },
  );

  testWidgets(
    'shows Test-only amounts and checkout without claiming real bank credit',
    (tester) async {
      final gateway = FakeFinance();
      await tester.pumpWidget(
        MaterialApp(home: FinanceScreen(gateway: gateway)),
      );
      await tester.pumpAndSettle();
      expect(
        find.textContaining('No real money or bank credit'),
        findsOneWidget,
      );
      expect(find.textContaining('137.01'), findsOneWidget);
      await tester.tap(find.text('Pay / resume in Razorpay Test'));
      await tester.pumpAndSettle();
      expect(
        gateway.calls.where((action) => action == 'pay:invoice'),
        hasLength(1),
      );
      await tester.pumpWidget(const SizedBox());
      await gateway.users.close();
    },
  );

  testWidgets('request errors hide previously fetched private financial data', (
    tester,
  ) async {
    final gateway = FakeFinance();
    await tester.pumpWidget(MaterialApp(home: FinanceScreen(gateway: gateway)));
    await tester.pumpAndSettle();
    gateway.fail = true;
    await tester.tap(find.byTooltip('Refresh'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Private tenant invoice'), findsNothing);
    expect(find.text('Synthetic request unavailable'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await gateway.users.close();
  });

  testWidgets('account changes clear data and discard late replies', (
    tester,
  ) async {
    final gateway = FakeFinance()..pending = Completer<Map<String, dynamic>>();
    await tester.pumpWidget(MaterialApp(home: FinanceScreen(gateway: gateway)));
    await tester.pump();
    gateway.uid = null;
    gateway.users.add(null);
    await tester.pump();
    gateway.pending!.complete({
      'invoices': [
        {'title': 'Old private data'},
      ],
    });
    await tester.pumpAndSettle();
    expect(find.textContaining('Old private data'), findsNothing);
    expect(find.textContaining('Verify your phone'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    await gateway.users.close();
  });

  testWidgets('operator alone sees opt-in synthetic scenario creation', (
    tester,
  ) async {
    final gateway = FakeFinance()..operator = true;
    await tester.pumpWidget(MaterialApp(home: FinanceScreen(gateway: gateway)));
    await tester.pumpAndSettle();
    expect(find.text('Create synthetic Test scenario'), findsOneWidget);
    await tester.tap(find.text('Create synthetic Test scenario'));
    await tester.pumpAndSettle();
    expect(
      find.textContaining('No real money moves and no real bank'),
      findsOneWidget,
    );
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(gateway.calls, isNot(contains('SeedScenario')));
    await tester.pumpWidget(const SizedBox());
    await gateway.users.close();
  });
}
