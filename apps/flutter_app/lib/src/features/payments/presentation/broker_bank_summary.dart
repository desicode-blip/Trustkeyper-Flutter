import 'package:flutter/material.dart';
import '../data/live_visit_gateway.dart';

/// Keep Payments, Home and the detail screen consistent, including legacy replies.
class BankStatus {
  const BankStatus(this.bank);
  final LiveRow bank;
  String get state => bank['state'] as String? ?? 'error';
  bool get verified => state == 'verified';
  bool get waiting => ['pending', 'changing', 'sending'].contains(state);
  bool get problem => [
    'review',
    'error',
    'correction',
    'paused',
    'rejected',
    'unconfirmed',
  ].contains(state);
  bool get submitted => verified || waiting || problem;
  bool get canReplace =>
      ['verified', 'pending', 'rejected'].contains(state) &&
      bank['canEdit'] == true;
  String get title => switch (state) {
    'verified' => 'Verified',
    'pending' => 'Verification pending',
    'changing' => 'Bank update pending',
    'sending' => 'Submission unconfirmed',
    'unconfirmed' => 'Registration unresolved',
    'rejected' => 'Verification failed',
    'review' => 'Review required',
    'error' => 'Status unavailable',
    'correction' => 'Registration failed',
    'profile' => 'Waiting for TrustKeyper',
    'paused' => 'Payouts paused',
    'loading' => 'Checking status…',
    'new' => 'Bank account needed',
    _ => 'Check bank status',
  };

  String get message {
    final reason = bank['reason'];
    if ((problem || waiting) && reason is String && reason.isNotEmpty) {
      if (reason.startsWith(
        'Razorpay did not return one settlement bank account.',
      )) {
        return 'We could not confirm a single payout bank. Refresh after 15 minutes. If this continues, contact TrustKeyper. Do not register again.';
      }
      return reason;
    }
    return switch (state) {
      'verified' =>
        'Your payout bank is verified. You only need to verify again if you change it.',
      'profile' => 'TrustKeyper checks your account before visit payments start. Call us if this takes long.',
      'pending' =>
        'Razorpay is checking your bank. This can take 15 minutes or more. You can keep using the app.',
      'changing' =>
        'We are waiting for confirmation of the change. Payouts are paused.',
      'review' =>
        'TrustKeyper needs to check the account link before payouts can start.',
      'paused' => 'Contact TrustKeyper to review your payout access.',
      'sending' || 'unconfirmed' =>
        'We could not confirm whether Razorpay created your account. Do not register again.',
      'correction' =>
        'Razorpay did not accept registration. Check your details before submitting again.',
      'rejected' =>
        'Razorpay could not verify the bank. Check the name, account number and IFSC.',
      'error' =>
        'The latest status could not be loaded. Check your connection and refresh.',
      'loading' => 'Getting your payout details.',
      _ => 'Add your bank account to receive visit payments.',
    };
  }
}

class BrokerBankSummary extends StatelessWidget {
  const BrokerBankSummary({
    super.key,
    required this.bank,
    required this.open,
    this.refresh,
    this.refreshing = false,
  });
  final LiveRow bank;
  final VoidCallback open;
  final VoidCallback? refresh;
  final bool refreshing;
  static String label(LiveRow bank) =>
      bank['state'] == 'new' ? 'Add bank account' : BankStatus(bank).title;

  @override
  Widget build(BuildContext context) {
    final status = BankStatus(bank);
    final end = bank['last2'];
    final colors = Theme.of(context).colorScheme;
    final tone = status.verified
        ? const Color(0xff116847)
        : status.problem
        ? colors.error
        : status.waiting
        ? const Color(0xff875000)
        : colors.primary;
    final icon = status.verified
        ? Icons.verified_outlined
        : status.problem
        ? Icons.error_outline
        : status.waiting
        ? Icons.schedule
        : Icons.account_balance_outlined;
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(Icons.account_balance_outlined, color: colors.primary),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    'Payout bank account',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Semantics(
              liveRegion: true,
              child: Row(
                children: [
                  Icon(icon, color: tone, size: 20),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      status.title,
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                        color: tone,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            if (end is String && RegExp(r'^[0-9]{2}$').hasMatch(end))
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text('Account ending in $end'),
              ),
            const SizedBox(height: 6),
            Text(status.message),
            if (refreshing || status.state == 'loading')
              const Padding(
                padding: EdgeInsets.only(top: 12),
                child: LinearProgressIndicator(),
              ),
            if (status.submitted) ...[
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: refreshing ? null : open,
                icon: const Icon(Icons.edit_outlined, size: 18),
                label: const Text('Edit bank account'),
              ),
              if (!status.verified)
                TextButton.icon(
                  onPressed: refreshing ? null : refresh ?? open,
                  icon: const Icon(Icons.refresh, size: 18),
                  label: const Text('Refresh status'),
                ),
            ] else if (status.state == 'new') ...[
              const SizedBox(height: 12),
              FilledButton(
                onPressed: refreshing ? null : open,
                child: const Text('Add bank account'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
