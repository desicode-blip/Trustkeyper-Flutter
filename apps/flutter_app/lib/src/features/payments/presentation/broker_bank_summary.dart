import 'package:flutter/material.dart';
import '../data/live_visit_gateway.dart';

class BrokerBankSummary extends StatelessWidget {
  const BrokerBankSummary({super.key, required this.bank, required this.open});
  final LiveRow bank;
  final VoidCallback open;

  static String label(LiveRow bank) => switch (bank['state']) {
    'new' => 'Add bank account',
    'verified' =>
      bank['canEdit'] == true ? 'Edit bank account' : 'View bank account',
    'loading' => 'Checking bank account…',
    'profile' => 'Broker approval pending',
    'correction' => 'Correct bank details',
    'error' => 'Retry bank check',
    _ => 'Check bank status',
  };

  @override
  Widget build(BuildContext context) {
    final state = bank['state'];
    final verified = state == 'verified';
    final ending = bank['last2'];
    final message = switch (state) {
      'verified' =>
        ending == null
            ? 'Verified for visit payouts'
            : 'Verified account ending in $ending',
      'profile' => 'You can add a bank account after broker approval.',
      'pending' ||
      'changing' => 'Razorpay verification in progress. Payouts are paused.',
      'review' || 'paused' => 'Payouts are paused. Check what to do next.',
      'sending' => 'Check whether Razorpay received your details.',
      'error' => 'Could not check your bank account.',
      'loading' => 'Checking bank account…',
      _ => 'Add your bank account to receive visit payments.',
    };
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(
                  verified
                      ? Icons.verified_outlined
                      : Icons.account_balance_outlined,
                  color: Theme.of(context).colorScheme.primary,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Payout bank account',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(message),
            if (state != 'loading' && state != 'profile') ...[
              const SizedBox(height: 12),
              if (verified)
                OutlinedButton(onPressed: open, child: Text(label(bank)))
              else
                FilledButton(onPressed: open, child: Text(label(bank))),
            ],
          ],
        ),
      ),
    );
  }
}
