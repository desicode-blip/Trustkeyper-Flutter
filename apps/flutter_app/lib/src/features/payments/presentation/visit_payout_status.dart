import 'package:flutter/material.dart';

import '../data/finance_gateway.dart';

/// A deliberate refresh never initiates an onboarding, payment or transfer.
class VisitPayoutStatus extends StatefulWidget {
  const VisitPayoutStatus({super.key, required this.visitId, this.gateway});

  final String visitId;
  final FinanceGateway? gateway;

  @override
  State<VisitPayoutStatus> createState() => _VisitPayoutStatusState();
}

class _VisitPayoutStatusState extends State<VisitPayoutStatus> {
  bool busy = false;
  String? message;

  Future<void> refresh() async {
    if (busy) return;
    setState(() {
      busy = true;
      message = null;
    });
    final visitId = widget.visitId;
    String result =
        'Status unavailable. Refresh later. Do not repeat the payment.';
    try {
      final gateway = widget.gateway ?? FirebaseFinanceGateway();
      final row = await gateway.call('Status', {'visitId': visitId});
      if (row['mode'] == 'test' && row['liveEnabled'] == false) {
        result = switch (row['payoutStatus']) {
          'awaiting_visit' =>
            'Waiting for the visit outcome. Confirm with the tenant’s code after the visit.',
          'refund_pending' =>
            'Refund pending. Transfers wait for Razorpay confirmation.',
          'refund_access_denied' =>
            'Razorpay blocked the Test refund check. The transfer is paused. We will check again automatically. Do not pay again.',
          'refund_failed' =>
            'Refund failed. Contact support before trying again.',
          'fee_pending' => 'Waiting for Razorpay to confirm charges.',
          'no_share' => 'No property agent payment is due for this visit.',
          'below_minimum' =>
            'Your share is below the ₹1 Route minimum. No transfer sent. Use a ₹10 Test booking to test transfers.',
          'not_linked' =>
            'No Test account linked. Ask a Test finance operator to set up the property agent on this visit invoice.',
          'route_access_denied' =>
            'Razorpay denied Test account setup. Support must check Route access.',
          'onboarding_pending' =>
            'Test destination verification is pending. Ask a Test finance operator to check it.',
          'expired' =>
            'Sandbox verification expired. A Test finance operator must refresh it.',
          'queued' => 'Queued for verification. Refresh in a few minutes.',
          'held' => 'Test transfer on hold. Release checks are pending.',
          'failed' =>
            'Test transfer failed. A finance operator must verify it before retrying.',
          'unknown' ||
          'posting' ||
          'processing' ||
          'releasing' => 'Checking transfer with Razorpay. Do not pay again.',
          'awaiting_settlement' =>
            'Test transfer released. Waiting for settlement confirmation.',
          'settled' => 'Test settlement confirmed. No real bank credit.',
          'reversed' => 'Test transfer reversed.',
          'cancelled' => 'Test transfer cancelled.',
          _ => 'Support needs to review this transfer. Do not pay again.',
        };
      }
    } catch (_) {
      // Keep provider details out of the broker receipt.
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
          if (visitId == widget.visitId) message = result;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      OutlinedButton.icon(
        onPressed: busy ? null : refresh,
        icon: const Icon(Icons.sync),
        label: Text(busy ? 'Checking…' : 'Check Test payout'),
      ),
      if (message != null) Semantics(liveRegion: true, child: Text(message!)),
    ],
  );
}
