import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../data/finance_gateway.dart';

List<Map<String, dynamic>> financeRows(Object? value) => value is List
    ? value
          .whereType<Map>()
          .map((row) => Map<String, dynamic>.from(row))
          .toList()
    : [];

String financeMoney(Object? value) => NumberFormat.currency(
  locale: 'en_IN',
  symbol: '₹',
  decimalDigits: 2,
).format((value is int ? value : 0) / 100);

class FinanceScreen extends StatefulWidget {
  const FinanceScreen({this.gateway, super.key});
  final FinanceGateway? gateway;
  @override
  State<FinanceScreen> createState() => _FinanceScreenState();
}

class _FinanceScreenState extends State<FinanceScreen> {
  late final gateway = widget.gateway ?? FirebaseFinanceGateway();
  StreamSubscription<String?>? session;
  Map<String, dynamic> catalog = {}, records = {};
  String? error, activeUid;
  bool loading = true, busy = false;
  int generation = 0;

  @override
  void initState() {
    super.initState();
    activeUid = gateway.uid;
    session = gateway.userChanges.listen((uid) {
      if (uid != activeUid && mounted) {
        generation++;
        setState(() {
          activeUid = uid;
          catalog = {};
          records = {};
          error = null;
          busy = false;
        });
        unawaited(load());
      }
    });
    unawaited(load());
  }

  @override
  void dispose() {
    session?.cancel();
    generation++;
    super.dispose();
  }

  Future<void> load() async {
    final revision = ++generation, uid = gateway.uid;
    if (!mounted) return;
    setState(() {
      loading = true;
      error = null;
      catalog = {};
      records = {};
    });
    try {
      if (uid == null) {
        throw const FinanceFailure('Verify your phone to open Test payments.');
      }
      final values = await Future.wait([
        gateway.call('Catalog', {}),
        gateway.call('List', {}),
      ]);
      if (!mounted || revision != generation || gateway.uid != uid) return;
      setState(() {
        catalog = values[0];
        records = values[1];
        loading = false;
      });
    } catch (failure) {
      if (!mounted || revision != generation || gateway.uid != uid) return;
      setState(() {
        error = failure.toString();
        loading = false;
        catalog = {};
        records = {};
      });
    }
  }

  Future<void> act(Future<void> Function() work) async {
    if (busy) return;
    final uid = gateway.uid;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await work();
    } catch (failure) {
      if (mounted && gateway.uid == uid) {
        setState(() => error = failure.toString());
      }
    } finally {
      if (mounted && gateway.uid == uid) {
        final message = error;
        await load();
        if (mounted && gateway.uid == uid) {
          setState(() {
            busy = false;
            error = message ?? error;
          });
        }
      }
    }
  }

  Future<void> checkBank(
    Map<String, dynamic> contract,
    String role, [
    String? recipient,
  ]) async {
    final current = gateway.uid;
    final result = await gateway.call('Onboard', {
      'contractId': contract['id'],
      'checkOnly': true,
      'role': role,
      'recipientUid': ?recipient,
    });
    if (!mounted || current != gateway.uid) return;
    if (result['mode'] != 'test' || result['liveEnabled'] != false) {
      throw const FinanceFailure('Could not confirm the Test destination.');
    }
    final message = switch (result['bankVerification']) {
      'test_verified' when result['ready'] == true =>
        'Razorpay confirmed one active Test bank destination. This does not verify a real bank account.',
      'fixture_only' =>
        'This is a sandbox fixture. There is no verified bank account.',
      'not_linked' => 'No Test destination is linked to this role yet.',
      'onboarding_pending' => 'Razorpay Test onboarding is incomplete.',
      _ => 'Verification pending. Keep the transfer on hold.',
    };
    await showDialog<void>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('Test bank status'),
        content: Text(message),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  Future<void> setupVisitBroker(Map<String, dynamic> row) async {
    final current = gateway.uid;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('Set up Test agent?'),
        content: const Text(
          'Create or verify a synthetic Razorpay Route account for this visit’s property agent. This can unlock queued Test transfers for that agent. No real bank details or funds are used.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: const Text('Set up Test account'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted || current != gateway.uid) return;
    final requestId = await gateway.operation(
      'visit.broker.${row['contractId']}',
    );
    if (!mounted || current != gateway.uid) return;
    final result = await gateway.call('Onboard', {
      'contractId': row['contractId'],
      'recipientUid': row['brokerUid'],
      'role': 'broker',
      'requestId': requestId,
    });
    if (!mounted || current != gateway.uid) return;
    if (result['mode'] != 'test' || result['synthetic'] != true) {
      throw const FinanceFailure('Could not confirm Test account setup.');
    }
    await checkBank(
      {'id': row['contractId']},
      'broker',
      row['brokerUid'] as String,
    );
  }

  Future<void> createInvoice(
    Map<String, dynamic> contract,
    String purpose, {
    List<String>? selectedPeriods,
  }) async {
    final period = catalog['currentPeriod'] as String? ?? '';
    final periods = purpose == 'rent'
        ? (selectedPeriods ?? [period])
        : <String>[];
    final request = await gateway.operation(
      'invoice.${contract['id']}.$purpose.${periods.join(',')}',
    );
    await gateway.call('CreateInvoice', {
      'contractId': contract['id'],
      'purpose': purpose,
      'requestId': request,
      'periods': periods,
    });
  }

  Future<void> chooseMonths(Map<String, dynamic> contract) async {
    final current = DateTime.tryParse('${catalog['currentPeriod']}-01');
    final start = DateTime.tryParse('${contract['startDate']}');
    final end = DateTime.tryParse('${contract['endDate']}');
    if (current == null || start == null || end == null) return;
    final choices = <String>[];
    for (var i = 0; i < 12; i++) {
      final month = DateTime(current.year, current.month + i);
      if (month.year * 12 + month.month >= start.year * 12 + start.month &&
          month.year * 12 + month.month <= end.year * 12 + end.month) {
        choices.add(DateFormat('yyyy-MM').format(month));
      }
    }
    final chosen = <String>{};
    final result = await showDialog<List<String>>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, update) => AlertDialog(
          title: const Text('Choose Test rental months'),
          content: SizedBox(
            width: 400,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text(
                    'Complete the current first invoice before paying ahead. Already invoiced months cannot be charged twice.',
                  ),
                  for (final period in choices)
                    CheckboxListTile(
                      title: Text(period),
                      value: chosen.contains(period),
                      onChanged: (checked) => update(() {
                        if (checked == true) {
                          chosen.add(period);
                        } else {
                          chosen.remove(period);
                        }
                      }),
                    ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: chosen.isEmpty
                  ? null
                  : () => Navigator.pop(context, chosen.toList()..sort()),
              child: const Text('Create selected Test invoice'),
            ),
          ],
        ),
      ),
    );
    if (result != null && mounted) {
      await act(() => createInvoice(contract, 'rent', selectedPeriods: result));
    }
  }

  Future<void> seed() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Create a sandbox scenario?'),
        content: const Text(
          'Creates synthetic owner/broker records with sample rent, deposit and fees. The sample 5% commission is for testing. No real money moves and no real bank or legal signature is verified.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Create Test scenario'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    await act(() async {
      await gateway.call('SeedScenario', {
        'requestId': await gateway.operation(
          'scenario.${catalog['currentPeriod']}',
        ),
        'acknowledgeTestOnly': true,
      });
    });
  }

  Future<void> refund(Map<String, dynamic> invoice) async {
    final lines = financeRows(invoice['lines']);
    final refunded = Map<String, dynamic>.from(
      invoice['refundsByComponent'] as Map? ?? {},
    );
    final controllers = [
      for (var i = 0; i < lines.length; i++) TextEditingController(text: '0'),
    ];
    final reason = TextEditingController();
    Map<String, dynamic>? result;
    try {
      result = await showDialog<Map<String, dynamic>>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Refund Test invoice components'),
          content: SizedBox(
            width: 420,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text(
                    'Enter exact amounts in paise. Transfers are reversed before the customer refund.',
                  ),
                  for (var i = 0; i < lines.length; i++)
                    TextField(
                      controller: controllers[i],
                      keyboardType: TextInputType.number,
                      decoration: InputDecoration(
                        labelText:
                            '${lines[i]['kind']} · remaining ${financeMoney((lines[i]['amountPaise'] as int) - (refunded['$i'] as int? ?? 0))}',
                        suffixText: 'paise',
                      ),
                    ),
                  TextField(
                    controller: reason,
                    decoration: const InputDecoration(
                      labelText: 'Approval/reason',
                    ),
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () {
                final components = <String, int>{};
                for (var i = 0; i < controllers.length; i++) {
                  final value = int.tryParse(controllers[i].text);
                  if (value == null || value < 0) return;
                  if (value > 0) components['$i'] = value;
                }
                if (components.isEmpty || reason.text.trim().length < 5) return;
                Navigator.pop(context, {
                  'components': components,
                  'reason': reason.text.trim(),
                });
              },
              child: const Text('Reverse and refund Test funds'),
            ),
          ],
        ),
      );
      if (result != null && mounted) {
        await act(() async {
          await gateway.call('Refund', {
            'invoiceId': invoice['id'],
            ...result!,
            'requestId': await gateway.operation(
              'refund.${invoice['id']}.${invoice['refundedPaise']}.${result['components']}',
            ),
          });
        });
      }
    } finally {
      // Dialog text fields are disposed after their route has completed removal.
      WidgetsBinding.instance.addPostFrameCallback((_) {
        for (final controller in controllers) {
          controller.dispose();
        }
        reason.dispose();
      });
    }
  }

  Widget invoiceCard(Map<String, dynamic> row, bool operator) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '${row['title'] ?? 'Test invoice'} · ${row['purpose']}',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),
          Text('TEST · ${row['status']}'),
          if (row['brokerSharePaise'] is int)
            Text(
              'Property agent share of TrustKeyper’s fee · ${financeMoney(row['brokerSharePaise'])}',
            ),
          if (row['commissionPaise'] is int)
            Text(
              'TrustKeyper commission · ${financeMoney(row['commissionPaise'])}',
            ),
          if (row['amountPaise'] is int)
            Text(
              'Customer payment ${financeMoney(row['amountPaise'])} · refunded ${financeMoney(row['refundedPaise'])}',
            ),
          if ((row['review'] as String? ?? '').isNotEmpty)
            Text(
              'Finance review: ${row['review']}',
              style: const TextStyle(color: Colors.red),
            ),
          if ((row['processingIssue'] as String? ?? '').isNotEmpty)
            Text('${row['processingIssue']}'),
          if (row['refundStatus'] != 'not_requested')
            Text('Refund: ${row['refundStatus']}'),
          for (final transfer in financeRows(row['transfers']))
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${transfer['kind']} · ${financeMoney(transfer['amountPaise'])} · Test ${transfer['state']}',
                  ),
                  if (operator && transfer['state'] == 'failed')
                    TextButton(
                      onPressed: busy
                          ? null
                          : () => act(() async {
                              await gateway.call('RetryTransfer', {
                                'invoiceId': row['id'],
                                'lineId': transfer['lineId'],
                                'requestId': await gateway.operation(
                                  'retry.${transfer['lineId']}.${transfer['retryCount']}',
                                ),
                              });
                            }),
                      child: const Text('Retry confirmed failed Test transfer'),
                    ),
                ],
              ),
            ),
          if (row['isPayer'] == true &&
              [
                'draft',
                'pending',
                'creating_order',
                'order_unknown',
              ].contains(row['status']))
            FilledButton(
              onPressed: busy
                  ? null
                  : () => act(() => gateway.pay(row['id'] as String)),
              child: const Text('Pay / resume in Razorpay Test'),
            ),
          if (operator &&
              row['purpose'] == 'visit' &&
              row['mode'] == 'test' &&
              row['status'] == 'captured' &&
              row['contractId'] is String &&
              row['brokerUid'] is String &&
              row['brokerEntitlementPaise'] is int &&
              (row['brokerEntitlementPaise'] as int) >= 100 &&
              (row['review'] ?? '') == '' &&
              row['activeRefundId'] == null &&
              (row['transfers'] as List).every(
                (line) => line['state'] == 'reserved',
              ))
            TextButton(
              onPressed: busy ? null : () => act(() => setupVisitBroker(row)),
              child: const Text('Set up or check Test property agent'),
            ),
          if (operator && row['status'] == 'captured')
            Wrap(
              spacing: 8,
              children: [
                TextButton(
                  onPressed: busy
                      ? null
                      : () => act(() async {
                          await gateway.call('Process', {
                            'invoiceId': row['id'],
                          });
                        }),
                  child: const Text('Create / reconcile held transfers'),
                ),
                TextButton(
                  onPressed: busy
                      ? null
                      : () => act(() async {
                          await gateway.call('Process', {
                            'invoiceId': row['id'],
                            'release': true,
                          });
                        }),
                  child: const Text('Release due Test transfers'),
                ),
                TextButton(
                  onPressed: busy ? null : () => refund(row),
                  child: const Text('Refund components'),
                ),
                if (row['refundStatus'] == 'failed')
                  TextButton(
                    onPressed: busy
                        ? null
                        : () => act(() async {
                            await gateway.call('RetryRefund', {
                              'invoiceId': row['id'],
                              'reason': 'Reviewed confirmed failed Test refund',
                              'requestId': await gateway.operation(
                                'retryrefund.${row['activeRefundId']}',
                              ),
                            });
                          }),
                    child: const Text('Retry confirmed failed refund'),
                  ),
              ],
            ),
        ],
      ),
    ),
  );

  @override
  Widget build(BuildContext context) {
    final operator = records['operator'] == true;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Test payments & payouts'),
        actions: [
          IconButton(
            onPressed: loading || busy ? null : load,
            tooltip: 'Refresh',
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(
                    'RAZORPAY TEST MODE · No real money or bank credit. These payments do not release keys, establish legal signing or verify a real beneficiary.',
                  ),
                ),
              ),
              if (busy || loading) const LinearProgressIndicator(),
              if (error != null)
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: Text(
                    error!,
                    key: const Key('finance-error'),
                    style: const TextStyle(color: Colors.red),
                  ),
                ),
              if (!loading && !operator)
                const Text(
                  'Your assigned Test invoices and own payout records appear here. Finance operations require a server-approved Test operator.',
                ),
              if (gateway.uid != null)
                TextButton(
                  onPressed: () =>
                      Clipboard.setData(ClipboardData(text: gateway.uid!)),
                  child: const Text('Copy my app identity for Test access'),
                ),
              if (operator)
                FilledButton(
                  onPressed: busy || loading ? null : seed,
                  child: const Text('Create synthetic Test scenario'),
                ),
              for (final contract in financeRows(catalog['contracts']))
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('${contract['title']} · Test contract'),
                        Wrap(
                          spacing: 8,
                          children: [
                            if (operator && contract['brokerUid'] is String)
                              TextButton(
                                onPressed: busy
                                    ? null
                                    : () => act(
                                        () => checkBank(
                                          contract,
                                          'broker',
                                          contract['brokerUid'] as String,
                                        ),
                                      ),
                                child: const Text('Check agent bank'),
                              ),
                            if (operator)
                              for (final owner in financeRows(
                                contract['owners'],
                              ).indexed)
                                if (owner.$2['uid'] is String)
                                  TextButton(
                                    onPressed: busy
                                        ? null
                                        : () => act(
                                            () => checkBank(
                                              contract,
                                              'owner',
                                              owner.$2['uid'] as String,
                                            ),
                                          ),
                                    child: Text(
                                      'Check owner ${owner.$1 + 1} bank',
                                    ),
                                  ),
                            if (!operator && contract['tenant'] == null)
                              TextButton(
                                onPressed: busy
                                    ? null
                                    : () => act(
                                        () => checkBank(contract, 'mine'),
                                      ),
                                child: const Text('Check my Test bank'),
                              ),
                            if (contract['tenant'] != null ||
                                (contract['tenants'] is List &&
                                    financeRows(
                                      contract['tenants'],
                                    ).any((row) => row['uid'] == gateway.uid)))
                              TextButton(
                                onPressed: busy
                                    ? null
                                    : () => act(
                                        () => createInvoice(contract, 'rent'),
                                      ),
                                child: const Text(
                                  'Create current rent + deposit invoice',
                                ),
                              ),
                            if (contract['tenant'] != null ||
                                financeRows(
                                  contract['tenants'],
                                ).any((row) => row['uid'] == gateway.uid))
                              TextButton(
                                onPressed: busy
                                    ? null
                                    : () => chooseMonths(contract),
                                child: const Text(
                                  'Choose rental months / pay ahead',
                                ),
                              ),
                            for (final purpose in ['brokerage', 'consultancy'])
                              if (financeRows(contract['separateFees']).any(
                                (fee) =>
                                    fee['kind'] == purpose &&
                                    fee['payerUid'] == gateway.uid,
                              ))
                                TextButton(
                                  onPressed: busy
                                      ? null
                                      : () => act(
                                          () =>
                                              createInvoice(contract, purpose),
                                        ),
                                  child: Text(
                                    'Create separate $purpose invoice',
                                  ),
                                ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              for (final invoice in financeRows(records['invoices']))
                invoiceCard(invoice, operator),
              if (!loading && financeRows(records['invoices']).isEmpty)
                const Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('No assigned Test invoices yet.'),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
