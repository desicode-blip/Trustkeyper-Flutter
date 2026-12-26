import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../data/live_visit_gateway.dart';

class BrokerPayoutCard extends StatefulWidget {
  const BrokerPayoutCard({
    super.key,
    required this.status,
    required this.busy,
    required this.refresh,
    required this.submit,
    required this.register,
    this.changeBank,
    this.startEditing = false,
  });
  final LiveRow? status;
  final bool busy;
  final VoidCallback refresh;
  final ValueChanged<LiveRow> submit;
  final ValueChanged<String> register;
  final ValueChanged<LiveRow>? changeBank;
  final bool startEditing;

  @override
  State<BrokerPayoutCard> createState() => _PayoutState();
}

class _PayoutState extends State<BrokerPayoutCard>
    with AutomaticKeepAliveClientMixin {
  final form = GlobalKey<FormState>();
  final fields = {
    for (final key in [
      'name',
      'email',
      'pan',
      'number',
      'confirmNumber',
      'ifsc',
    ])
      key: TextEditingController(),
  };
  late bool editing = widget.startEditing;
  bool agreed = false;

  void toggleEdit(bool enabled) {
    for (final field in fields.values) {
      field.clear();
    }
    setState(() {
      agreed = showConsent = false;
      editing = enabled;
    });
  }

  bool showConsent = false;

  @override
  bool get wantKeepAlive => true;

  @override
  void dispose() {
    for (final field in fields.values) {
      field.dispose();
    }
    super.dispose();
  }

  Widget input(
    String key,
    String label,
    String pattern, {
    bool numeric = false,
    bool upper = false,
    bool hide = false,
  }) {
    return Padding(
      padding: const EdgeInsets.only(top: 14),
      child: TextFormField(
        controller: fields[key],
        enabled: !widget.busy,
        obscureText: hide,
        autocorrect: false,
        enableSuggestions: false,
        autofillHints: null,
        textCapitalization: upper
            ? TextCapitalization.characters
            : TextCapitalization.none,
        keyboardType: numeric
            ? TextInputType.number
            : key == 'email'
            ? TextInputType.emailAddress
            : TextInputType.text,
        inputFormatters: numeric
            ? [FilteringTextInputFormatter.digitsOnly]
            : null,
        decoration: InputDecoration(
          labelText: label,
          border: const OutlineInputBorder(),
        ),
        validator: (value) {
          final text = (value ?? '').trim();
          if (!RegExp(pattern).hasMatch(upper ? text.toUpperCase() : text)) {
            return 'Check the ${label.toLowerCase()}';
          }
          if (key == 'confirmNumber' && text != fields['number']!.text.trim()) {
            return 'The account numbers must match';
          }
          return null;
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final state = widget.status?['state'];
    final last = widget.status?['last2'];
    final ready = state == 'verified';
    final editable =
        ready && widget.changeBank != null && widget.status?['canEdit'] == true;
    final changing = editable && editing;
    final bank = changing || ['new', 'sending', 'correction'].contains(state);
    final register = state == 'register' || state == 'addRole';
    final explanation = switch (state) {
      'register' =>
        'Enter your full name to request a broker profile. TrustKeyper reviews the profile before you can add a bank.',
      'addRole' =>
        'Add the broker role to your current account. Your existing roles stay available.',
      'profile' =>
        'TrustKeyper needs to approve your broker profile. Return here after approval to add your bank.',
      'paused' =>
        'Payouts are paused. Contact TrustKeyper before booking paid visits.',
      'review' =>
        'Contact TrustKeyper for a review. Never send your PAN, account number or OTP in a message.',
      'pending' =>
        'Razorpay is checking the account. Come back and check status to activate payouts. No need to submit again.',
      'sending' =>
        'Submission not confirmed. Check status first. After one minute you can retry with exactly the same details.',
      'correction' =>
        'Check your details and retry after one minute. If already registered, contact TrustKeyper.',
      'new' =>
        'Use your own individual Indian bank account. Your legal name must match your PAN and bank. Sign in by phone within 15 minutes of submitting.',
      'verified' =>
        changing
            ? 'Enter your new bank details under the same legal name. Finish outstanding payments first. Paid visits and payouts pause until Razorpay verifies the new account. Sign in by phone within 15 minutes of submitting.'
            : 'Your bank account is verified for visit payouts.',
      'changing' =>
        'Your bank change is being checked. Payouts are paused. Check status before retrying or contact support if this continues.',
      _ =>
        'Check your broker profile and bank verification to unlock paid visits.',
    };
    final stage = register || state == 'profile'
        ? 1
        : ready
        ? 3
        : 2;
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: form,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Icon(
                    ready
                        ? Icons.verified_outlined
                        : Icons.account_balance_outlined,
                    color: Theme.of(context).colorScheme.primary,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      ready
                          ? changing
                                ? 'Edit bank account'
                                : 'Payouts verified'
                          : stage == 1
                          ? 'Broker approval'
                          : 'Payout setup',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              LinearProgressIndicator(value: state == null ? 0 : stage / 3),
              const SizedBox(height: 8),
              Text('Step $stage of 3   •   Profile → Bank → Paid visits'),
              if (last != null) Text('Bank account ending in $last'),
              const SizedBox(height: 12),
              Text(explanation),
              if (bank || state == 'register')
                input(
                  'name',
                  'Full legal name',
                  r"^[A-Za-z][A-Za-z .'-]{1,99}$",
                ),
              if (editable && !changing)
                FilledButton(
                  onPressed: widget.busy ? null : () => toggleEdit(true),
                  child: const Text('Edit bank account'),
                ),
              if (bank && !changing) ...[
                input('email', 'Email', r'^[^\s@]+@[^\s@]+\.[A-Za-z]{2,24}$'),
                input(
                  'pan',
                  'Individual PAN',
                  r'^[A-Z]{3}P[A-Z][0-9]{4}[A-Z]$',
                  upper: true,
                  hide: true,
                ),
              ],
              if (bank) ...[
                input(
                  'number',
                  'Bank account number',
                  r'^[0-9]{6,20}$',
                  numeric: true,
                  hide: true,
                ),
                input(
                  'confirmNumber',
                  'Re-enter account number',
                  r'^[0-9]{6,20}$',
                  numeric: true,
                ),
                input('ifsc', 'IFSC', r'^[A-Z]{4}0[A-Z0-9]{6}$', upper: true),
                TextButton(
                  onPressed: () => launchUrl(
                    Uri.parse('https://razorpay.com/terms/'),
                    webOnlyWindowName: '_blank',
                  ),
                  child: const Text('Read Razorpay terms'),
                ),
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  controlAffinity: ListTileControlAffinity.leading,
                  value: agreed,
                  onChanged: widget.busy
                      ? null
                      : (v) => setState(() => agreed = v == true),
                  title: const Text(
                    'I own this bank account, accept the Razorpay terms and authorize TrustKeyper to share my verified phone and these details with Razorpay for verification and payouts.',
                  ),
                ),
                if (showConsent && !agreed)
                  Text(
                    'Confirm ownership and consent to continue.',
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
              ],
              if (bank || register)
                FilledButton(
                  onPressed: widget.busy
                      ? null
                      : () {
                          setState(() => showConsent = true);
                          if (!form.currentState!.validate() ||
                              bank && !agreed) {
                            return;
                          }
                          if (register) {
                            widget.register(fields['name']!.text.trim());
                            return;
                          }
                          final data = <String, dynamic>{
                            for (final entry in fields.entries)
                              entry.key: entry.value.text.trim(),
                            'consent': true,
                          };
                          for (final key in ['pan', 'ifsc']) {
                            data[key] = (data[key] as String).toUpperCase();
                          }
                          if (changing) {
                            data.remove('pan');
                            data.remove('email');
                            widget.changeBank!(data);
                          } else {
                            widget.submit(data);
                          }
                        },
                  child: Text(
                    register
                        ? 'Request broker approval'
                        : changing
                        ? 'Verify new bank account'
                        : 'Submit for verification',
                  ),
                ),
              if (changing)
                TextButton(
                  onPressed: widget.busy ? null : () => toggleEdit(false),
                  child: const Text('Cancel edit'),
                )
              else
                OutlinedButton(
                  onPressed: widget.busy ? null : widget.refresh,
                  child: const Text('Check payout status'),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
