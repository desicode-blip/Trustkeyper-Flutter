import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../data/live_visit_gateway.dart';
import 'broker_bank_summary.dart';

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
    for (final key in ['name', 'email', 'number', 'confirmNumber', 'ifsc'])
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
    final info = BankStatus(widget.status ?? {'state': 'loading'});
    final editable = widget.changeBank != null && info.canReplace;
    final changing = editable && editing;
    final bank = changing || ['new', 'correction'].contains(state);
    final register = state == 'register' || state == 'addRole';
    final needsHelp = info.submitted && !editable && !bank;
    final explanation = changing
        ? 'Enter your new account under the same legal name. Property agent tools and payouts lock until Razorpay verifies the replacement. Submit within 15 minutes of phone sign-in.'
        : switch (state) {
            'register' =>
              'Enter your full name to request a property agent profile. TrustKeyper reviews the profile before you can add a bank.',
            'addRole' =>
              'Add the property agent role to your current account. Your existing roles stay available.',
            'new' =>
              'Use your own Indian bank account. Enter your full legal name exactly as it appears on your bank records. Submit within 15 minutes of signing in by phone.',
            _ => info.message,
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
                      changing
                          ? 'Edit bank account'
                          : stage == 1
                          ? 'Agent approval'
                          : ready
                          ? 'Payouts verified'
                          : info.title,
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              LinearProgressIndicator(value: state == null ? 0 : stage / 3),
              const SizedBox(height: 8),
              Text('Step $stage of 3   •   Profile → Bank → Paid visits'),
              if (last is String && RegExp(r'^[0-9]{2}$').hasMatch(last))
                Text('Bank account ending in $last'),
              const SizedBox(height: 12),
              Semantics(liveRegion: true, child: Text(explanation)),
              if (needsHelp && editing) ...[
                const SizedBox(height: 10),
                Text(
                  ready
                      ? 'Your bank is verified. Contact TrustKeyper to change this account. Never share your OTP or bank number with support.'
                      : 'Before editing, refresh the status. If the account is still locked, ask TrustKeyper to check the original registration. Do not share your bank number or OTP.',
                ),
                OutlinedButton.icon(
                  onPressed: widget.busy
                      ? null
                      : () => launchUrl(Uri.parse('tel:+918088516875')),
                  icon: const Icon(Icons.phone_outlined),
                  label: const Text('Call TrustKeyper'),
                ),
              ],
              if (bank || state == 'register')
                input(
                  'name',
                  'Full legal name',
                  bank
                      ? r"^[A-Za-z][A-Za-z .'-]{3,199}$"
                      : r"^[A-Za-z][A-Za-z .'-]{1,99}$",
                ),
              if ((editable || needsHelp) && !editing)
                FilledButton(
                  onPressed: widget.busy ? null : () => toggleEdit(true),
                  child: const Text('Edit bank account'),
                ),
              if (bank && !changing) ...[
                input('email', 'Email', r'^[^\s@]+@[^\s@]+\.[A-Za-z]{2,24}$'),
              ],
              if (bank) ...[
                input(
                  'number',
                  'Bank account number',
                  r'^[0-9]{5,20}$',
                  numeric: true,
                  hide: true,
                ),
                input(
                  'confirmNumber',
                  'Re-enter account number',
                  r'^[0-9]{5,20}$',
                  numeric: true,
                  hide: true,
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
                          data['ifsc'] = fields['ifsc']!.text
                              .trim()
                              .toUpperCase();
                          if (changing) {
                            data.remove('email');
                            widget.changeBank!(data);
                          } else {
                            widget.submit(data);
                          }
                        },
                  child: Text(
                    widget.busy
                        ? 'Submitting…'
                        : register
                        ? 'Request agent approval'
                        : changing
                        ? 'Verify new bank account'
                        : 'Submit for verification',
                  ),
                ),
              if (widget.busy && bank) ...[
                const SizedBox(height: 12),
                const LinearProgressIndicator(),
                Semantics(
                  liveRegion: true,
                  child: const Text(
                    'Checking your submission with Razorpay. Please wait and do not submit again.',
                  ),
                ),
              ],
              if (changing || (needsHelp && editing))
                TextButton(
                  onPressed: widget.busy ? null : () => toggleEdit(false),
                  child: const Text('Cancel edit'),
                ),
              if (!changing && !ready)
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
