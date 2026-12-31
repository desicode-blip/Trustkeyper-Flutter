import 'package:flutter/material.dart';

import '../../../core/widgets/primary_button.dart';
import '../../broker/presentation/onboarding_widgets.dart';
import '../data/direct_rent.dart';
import '../data/rent_plan.dart';
import '../data/upi_launch.dart';
import 'rent_pay_screen.dart';

/// Pays one month. With several receivers the tenant sees one total and a row
/// of steps, and the next payment opens by itself after each answer.
class RentPayFlow extends StatefulWidget {
  const RentPayFlow({
    required this.gateway,
    required this.home,
    required this.month,
    this.launcher = const UpiLauncher(),
    super.key,
  });
  final RentGateway gateway;

  /// The answer of "Home", and the month to pay from it.
  final RentData home, month;
  final UpiLauncher launcher;

  @override
  State<RentPayFlow> createState() => _RentPayFlowState();
}

class _RentPayFlowState extends State<RentPayFlow> {
  late RentData home = widget.home;
  String app = '';
  int turn = 0;
  bool everythingNow = false, loading = false, stale = false;

  RentPlan get plan => RentPlan.of(
    [
      for (final row in home.rows('invoices'))
        if (row.text('role') == 'tenant' &&
            row.text('leaseId') == widget.month.text('leaseId') &&
            row.text('month') == widget.month.text('month'))
          row,
    ],
    limit: home.amount('dailyLimitPaise'),
    usedToday: rentUsedToday(home.rows('invoices'), home.amount('nowMs')),
    everythingNow: everythingNow,
  );

  /// The saved answer decides what is left, never this screen's own memory.
  Future<void> refresh() async {
    setState(() {
      loading = true;
      stale = false;
    });
    try {
      final found = await widget.gateway.call('Home');
      if (mounted) home = found;
    } catch (_) {
      stale = true;
    }
    if (mounted) {
      setState(() {
        loading = false;
        turn++;
      });
    }
  }

  void close() => Navigator.of(context).pop(true);

  @override
  Widget build(BuildContext context) {
    final plan = this.plan, next = plan.next;
    if (!loading && !stale && next >= 0) {
      final part = plan.parts[next];
      final several = plan.parts.length > 1;
      return RentPayScreen(
        key: ValueKey('pay-$turn'),
        gateway: widget.gateway,
        invoice: part.invoice,
        dailyLimitPaise: home.amount('dailyLimitPaise'),
        launcher: widget.launcher,
        plan: several ? plan : null,
        amount: several ? part.paise : null,
        lastApp: app,
        onApp: (value) => app = value,
        onSent: several ? refresh : null,
      );
    }
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        top: false,
        child: Column(
          children: [
            RentPayHeader(
              amount: plan.total,
              text:
                  'Rent for ${rentMonth(widget.month.text('month'))}\n${widget.month.text('title')}',
              onBack: close,
              child: RentSteps(plan),
            ),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(24, 24, 24, 24),
                children: loading
                    ? const [LinearProgressIndicator()]
                    : stale
                    ? [
                        const OnbBanner(
                          'Your payment is saved. We need the internet to show what is left.',
                          kind: 'wait',
                          icon: Icons.wifi_off,
                        ),
                        const SizedBox(height: 16),
                        PrimaryButton(label: 'Continue', onPressed: refresh),
                      ]
                    : _end(plan),
              ),
            ),
            if (!loading && !stale)
              Padding(
                padding: const EdgeInsets.fromLTRB(24, 8, 24, 16),
                child: Column(children: _close(plan)),
              ),
          ],
        ),
      ),
    );
  }

  List<Widget> _end(RentPlan plan) {
    final later = plan.paise(RentPartState.later);
    final blocked = plan.paise(RentPartState.notReady);
    final problem = plan.paise(RentPartState.problem);
    final all = later == 0 && blocked == 0;
    return [
      OnbCentered(
        icon: all ? Icons.check : Icons.event_available,
        kind: 'ok',
        title: !all
            ? 'Done for today'
            : plan.sent == 1
            ? 'Payment sent'
            : 'All ${plan.sent} payments sent',
        message: later > 0
            ? '${rentMoney(later)} is left for tomorrow, because UPI usually allows about ${rentMoney(home.amount('dailyLimitPaise'))} a day.'
            : blocked > 0
            ? '${rentMoney(blocked)} is not ready yet. TrustKeyper is checking that account. You can pay it here later.'
            : 'Nothing more to do. This month shows as paid when everyone confirms that the money came.',
      ),
      if (problem > 0) ...[
        const SizedBox(height: 16),
        OnbBanner(
          '${rentMoney(problem)} was not found by the receiver. TrustKeyper is checking. Do not pay it again.',
          kind: 'need',
          icon: Icons.support_agent,
        ),
      ],
      const SizedBox(height: 18),
      OnbCard(
        child: Column(
          children: [
            for (final (index, part) in plan.parts.indexed)
              OnbKeyValue(
                rentMoney(part.paise),
                switch (part.state) {
                  RentPartState.confirmed => 'Received',
                  RentPartState.problem => 'Being checked',
                  RentPartState.later => 'Tomorrow or later',
                  RentPartState.notReady => 'Not ready yet',
                  _ => 'Sent',
                },
                last: index == plan.parts.length - 1,
              ),
          ],
        ),
      ),
    ];
  }

  List<Widget> _close(RentPlan plan) => [
    PrimaryButton(label: 'Done', onPressed: close),
    if (plan.paise(RentPartState.later) > 0)
      TextButton(
        onPressed: () => setState(() {
          everythingNow = true;
          turn++;
        }),
        child: const Text('Pay the rest now anyway'),
      ),
  ];
}
