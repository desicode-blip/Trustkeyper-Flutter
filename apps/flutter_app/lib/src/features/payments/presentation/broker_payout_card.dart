import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/widgets/primary_button.dart' show WaitingLabel;
import '../../../core/media/cheque_reader.dart';
import '../../../core/theme/app_colors.dart';
import '../../../tk2/tk2_payout.dart'
    show
        Tk2LiveUpiRow,
        Tk2NameWarning,
        Tk2Payout,
        Tk2PayoutMethod,
        tk2IfscError,
        tk2LookupIfsc,
        tk2SameName;
import '../../../tk2/tk2_manage_screens.dart' show Tk2ConfidentialPanel;
import '../../../tk2/tk2_store.dart' show Tk2Store;
import '../../broker/presentation/broker_onboarding.dart'
    show takeOnboardingPhoto;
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
    this.legalName,
    this.email,
    this.upiStore,
    this.direct = false,
    this.lookup = tk2LookupIfsc,
  });
  final LiveRow? status;
  final bool busy;
  final VoidCallback refresh;
  final ValueChanged<LiveRow> submit;
  final ValueChanged<String> register;
  final ValueChanged<LiveRow>? changeBank;
  final bool startEditing;

  /// Already known from sign-up, so the broker only checks them.
  final String? legalName, email;

  /// The onboarding's version: save the details on the profile. They are
  /// passed on to Razorpay from there, so nobody types them twice.
  final bool direct;

  /// Where a UPI ID is kept. Null hides UPI.
  final Tk2Store? upiStore;
  final Future<({String bank, String branch, String city})?> Function(
    String ifsc,
  )
  lookup;

  @override
  State<BrokerPayoutCard> createState() => _PayoutState();
}

final _mail = RegExp(r'^[^\s@]+@[^\s@]+\.[A-Za-z]{2,24}$');

class _PayoutState extends State<BrokerPayoutCard>
    with AutomaticKeepAliveClientMixin {
  final form = GlobalKey<FormState>();
  final ifscField = GlobalKey<FormFieldState<String>>();
  final fields = {
    for (final key in ['name', 'email', 'number', 'confirmNumber', 'ifsc'])
      key: TextEditingController(),
  };
  late bool editing = widget.startEditing;
  bool agreed = false, showNumber = false;

  /// The form is open: typed by hand, or filled from a cheque.
  late bool typing = widget.startEditing || known != null;
  Uint8List? cheque;
  String? chequeNote, nameOk;
  bool reading = false;

  /// IFSC lookup: idle, busy, found, missing or offline.
  String branch = 'idle', found = '', looked = '';

  /// The bank saved in the onboarding, when Razorpay has none yet.
  Tk2PayoutMethod? get known =>
      widget.direct ||
          widget.upiStore == null ||
          !['new', 'correction'].contains(widget.status?['state'])
      ? null
      : Tk2Payout.of(
          widget.upiStore!.account,
        ).methods.where((m) => m.isBank).firstOrNull;

  @override
  void initState() {
    super.initState();
    fillKnown();
    final saved = known;
    if (saved == null) return;
    fields['name']!.text = saved.holder;
    fields['number']!.text = fields['confirmNumber']!.text = saved.number;
    fields['ifsc']!.text = saved.ifsc;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(_findBranch());
    });
  }

  @override
  void didUpdateWidget(BrokerPayoutCard old) {
    super.didUpdateWidget(old);
    if (old.busy && !widget.busy && widget.status?['state'] == 'correction') {
      WidgetsBinding.instance.addPostFrameCallback((_) => _refused());
    }
  }

  /// "Bank could not confirm": check what was typed, or use a cheque.
  Future<void> _refused() async {
    if (!mounted) return;
    final useCheque = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        icon: const Icon(Icons.error_outline, size: 40, color: AppColors.error),
        title: const Text('Bank could not confirm'),
        content: Text(BankStatus(widget.status!).message),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: const Text('Upload cheque instead'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: const Text('Check details'),
          ),
        ],
      ),
    );
    if (useCheque == true && mounted) await _cheque();
  }

  Future<void> _cheque() async {
    final camera = await showModalBottomSheet<bool>(
      context: context,
      showDragHandle: true,
      backgroundColor: Colors.white,
      builder: (sheet) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Padding(
              padding: EdgeInsets.fromLTRB(24, 0, 24, 8),
              child: Text(
                'A cheque of your own account with CANCELLED written across it. Account number and IFSC must show.',
              ),
            ),
            ListTile(
              leading: const Icon(Icons.photo_camera_outlined),
              title: const Text('Take photo'),
              onTap: () => Navigator.pop(sheet, true),
            ),
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: const Text('Choose from gallery'),
              onTap: () => Navigator.pop(sheet, false),
            ),
          ],
        ),
      ),
    );
    if (camera == null || !mounted) return;
    Uint8List? photo;
    try {
      photo = await takeOnboardingPhoto(camera: camera);
    } catch (_) {
      if (mounted) {
        setState(
          () => chequeNote =
              'Allow ${camera ? 'Camera' : 'Photos'} for TrustKeyper in your phone settings, or type the details.',
        );
      }
      return;
    }
    if (photo == null || !mounted) return;
    setState(() => reading = true);
    final read = await readCheque(photo);
    if (!mounted) return;
    setState(() {
      reading = false;
      typing = true;
      cheque = photo;
      final number = read?.number, ifsc = read?.ifsc;
      if (number != null) {
        fields['number']!.text = number;
        fields['confirmNumber']!.clear();
        showNumber = true;
      }
      if (ifsc != null) fields['ifsc']!.text = ifsc;
      chequeNote = read == null
          ? 'This phone cannot read cheques. Type the details below.'
          : number != null && ifsc != null
          ? 'Check the details below'
          : number == null && ifsc == null
          ? 'We could not read it. Take it again in good light, or type the details below.'
          : 'We could not read the ${number == null ? 'account number' : 'IFSC'}. Type it below.';
    });
    unawaited(_findBranch());
  }

  Future<void> _findBranch() async {
    final code = fields['ifsc']!.text.trim().toUpperCase();
    if (code == looked) return;
    looked = code;
    if (tk2IfscError(code) != null) {
      setState(() => branch = 'idle');
      return;
    }
    setState(() => branch = 'busy');
    String next;
    try {
      final row = await widget.lookup(code);
      next = row == null ? 'missing' : 'found';
      if (row != null && looked == code) {
        found = 'Found: ${row.bank}, ${row.branch} branch';
      }
    } catch (_) {
      // Razorpay checks the code again when it is submitted.
      next = 'offline';
    }
    if (!mounted || looked != code) return;
    setState(() => branch = next);
    ifscField.currentState?.validate();
  }

  bool get nameDiffers {
    final name = fields['name']!.text.trim(), own = widget.legalName ?? '';
    return name.isNotEmpty && nameOk != name && !tk2SameName(name, own);
  }

  void fillKnown() {
    fields['name']!.text = widget.legalName?.trim() ?? '';
    fields['email']!.text = widget.email?.trim() ?? '';
  }

  void toggleEdit(bool enabled) {
    for (final field in fields.values) {
      field.clear();
    }
    fillKnown();
    setState(() {
      agreed = showConsent = showNumber = false;
      editing = typing = enabled;
      cheque = null;
      chequeNote = nameOk = null;
      branch = 'idle';
      looked = '';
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
      // Rows appear and disappear between the boxes; each keeps its own text.
      key: ValueKey('payout-field-$key'),
      padding: const EdgeInsets.only(top: 14),
      child: TextFormField(
        key: key == 'ifsc' ? ifscField : null,
        controller: fields[key],
        enabled: !widget.busy,
        obscureText: hide && !showNumber,
        onChanged: (_) {
          if (key == 'ifsc') unawaited(_findBranch());
          if (key == 'name') setState(() {});
        },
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
          errorMaxLines: 2,
          helperText: key == 'ifsc'
              ? switch (branch) {
                  'busy' => 'Finding your bank…',
                  'found' => found,
                  _ => '11 letters and numbers, like HDFC0001234',
                }
              : null,
          helperStyle: key == 'ifsc' && branch == 'found'
              ? const TextStyle(color: AppColors.success)
              : null,
          suffix: key == 'ifsc' && branch == 'busy'
              ? const SizedBox.square(
                  dimension: 16,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : null,
          suffixIcon: key == 'number'
              ? IconButton(
                  tooltip: showNumber ? 'Hide number' : 'Show number',
                  onPressed: () => setState(() => showNumber = !showNumber),
                  icon: Icon(
                    showNumber
                        ? Icons.visibility_off_outlined
                        : Icons.visibility_outlined,
                  ),
                )
              : null,
        ),
        validator: (value) {
          final text = (value ?? '').trim();
          if (!RegExp(pattern).hasMatch(upper ? text.toUpperCase() : text)) {
            return key == 'ifsc'
                ? 'IFSC has 11 letters and numbers. Check it.'
                : key == 'email'
                ? 'Check the email'
                : key == 'confirmNumber'
                ? 'Type the account number again'
                : 'Check the ${label.toLowerCase()}';
          }
          if (key == 'ifsc' && branch == 'missing') {
            return 'IFSC not found. Check it on your cheque or passbook.';
          }
          if (key == 'confirmNumber' && text != fields['number']!.text.trim()) {
            return 'Numbers are not the same. Check again.';
          }
          return null;
        },
      ),
    );
  }

  Widget _chequeBox() => Material(
    color: AppColors.primarySoft,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(20),
      side: const BorderSide(color: AppColors.primary, width: 2),
    ),
    clipBehavior: Clip.antiAlias,
    child: InkWell(
      key: const ValueKey('payout-cheque'),
      onTap: widget.busy || reading ? null : _cheque,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 22),
        child: Column(
          children: [
            CircleAvatar(
              radius: 32,
              backgroundColor: AppColors.primary,
              foregroundColor: Colors.white,
              child: reading
                  ? const CircularProgressIndicator(color: Colors.white)
                  : const Icon(Icons.photo_camera_outlined, size: 30),
            ),
            const SizedBox(height: 12),
            Text(
              reading ? 'Reading your cheque…' : 'Upload cancelled cheque',
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: AppColors.heading,
              ),
            ),
            const SizedBox(height: 6),
            const Text(
              'We read the bank details from it on your phone',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 15, color: AppColors.muted),
            ),
            const SizedBox(height: 10),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(16),
              ),
              child: const Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(Icons.check, size: 14, color: AppColors.primaryDark),
                  SizedBox(width: 6),
                  Text(
                    'Fastest',
                    style: TextStyle(
                      fontSize: 13,
                      color: AppColors.primaryDark,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    ),
  );

  Widget _tile(String title, String sub, IconData icon, VoidCallback onTap) =>
      Expanded(
        child: Material(
          color: Colors.white,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(20),
            side: const BorderSide(color: AppColors.border),
          ),
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            key: ValueKey('payout-$title'),
            onTap: widget.busy || reading ? null : onTap,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 18),
              child: Column(
                children: [
                  CircleAvatar(
                    radius: 26,
                    backgroundColor: AppColors.surfaceMuted,
                    foregroundColor: AppColors.primaryDark,
                    child: Icon(icon, size: 26),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w600,
                      color: AppColors.heading,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    sub,
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontSize: 14,
                      color: AppColors.muted,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      );

  Widget _chequeAdded() => Container(
    padding: const EdgeInsets.fromLTRB(12, 10, 4, 10),
    decoration: BoxDecoration(
      color: AppColors.successSoft,
      borderRadius: BorderRadius.circular(16),
    ),
    child: Row(
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(8),
          child: Image.memory(
            cheque!,
            width: 64,
            height: 40,
            fit: BoxFit.cover,
            errorBuilder: (_, _, _) =>
                const SizedBox(width: 64, height: 40, child: Icon(Icons.image)),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Cheque added',
                style: TextStyle(
                  fontWeight: FontWeight.w600,
                  color: AppColors.success,
                ),
              ),
              Text(chequeNote ?? '', style: const TextStyle(fontSize: 14)),
            ],
          ),
        ),
        IconButton(
          tooltip: 'Take the cheque photo again',
          onPressed: widget.busy || reading ? null : _cheque,
          icon: const Icon(Icons.refresh, color: AppColors.primaryDark),
        ),
      ],
    ),
  );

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
    final typed = bank && typing;
    final upiStore = widget.upiStore;
    final register = state == 'register' || state == 'addRole';
    final needsHelp = info.submitted && !editable && !bank;
    final explanation = changing
        ? 'Enter your new account under the same legal name. Payouts and sending to house owners stop until Razorpay verifies the new account. For your safety, log in with your phone again just before changing it.'
        : switch (state) {
            'register' =>
              'Enter your full name to set up your property agent profile. Then add your bank.',
            'addRole' =>
              'Add the property agent role to your current account. Your existing roles stay available.',
            'new' =>
              'Use your own bank account. The name must match your bank records.',
            _ => info.message,
          };
    final stage = register || state == 'profile' ? 1 : 2;
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: form,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (bank) ...[
                const Align(
                  alignment: Alignment.centerLeft,
                  child: Icon(
                    Icons.currency_rupee,
                    size: 28,
                    color: AppColors.primaryDark,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  changing
                      ? 'Where should we send your money now?'
                      : 'Where should we send your money?',
                  style: Theme.of(context).textTheme.displaySmall,
                ),
                const SizedBox(height: 18),
                if (typed && cheque == null)
                  Align(
                    alignment: Alignment.centerLeft,
                    child: TextButton.icon(
                      onPressed: widget.busy || reading ? null : _cheque,
                      icon: reading
                          ? null
                          : const Icon(Icons.photo_camera_outlined),
                      label: reading
                          ? const WaitingLabel('Reading your cheque…')
                          : const Text('Upload cheque instead'),
                    ),
                  ),
                if (typed && cheque != null) _chequeAdded(),
                if (!typed) ...[
                  _chequeBox(),
                  const SizedBox(height: 18),
                  const Row(
                    children: [
                      Expanded(child: Divider()),
                      Padding(
                        padding: EdgeInsets.symmetric(horizontal: 12),
                        child: Text(
                          'or type details',
                          style: TextStyle(color: AppColors.muted),
                        ),
                      ),
                      Expanded(child: Divider()),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Row(
                    children: [
                      _tile(
                        'Bank',
                        'Account no. + IFSC',
                        Icons.account_balance_outlined,
                        () => setState(() => typing = true),
                      ),
                      if (upiStore != null) ...[
                        const SizedBox(width: 12),
                        _tile(
                          'UPI',
                          'UPI ID or QR',
                          Icons.qr_code,
                          () => Tk2LiveUpiRow.edit(context, upiStore),
                        ),
                      ],
                    ],
                  ),
                  if (chequeNote != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Text(
                        chequeNote!,
                        style: const TextStyle(color: AppColors.error),
                      ),
                    ),
                ],
              ] else ...[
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
                        stage == 1
                            ? 'Agent profile'
                            : ready
                            ? 'Payouts verified'
                            : info.title,
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
              ],
              if (last is String && RegExp(r'^[0-9]{2}$').hasMatch(last))
                Text('Bank account ending in $last'),
              const SizedBox(height: 12),
              if (!bank || typed || state == 'correction')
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
              if (typed || state == 'register')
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
              if (typed && nameDiffers)
                Padding(
                  padding: const EdgeInsets.only(top: 14),
                  child: Tk2NameWarning(
                    text:
                        'Not the same as your name, ${widget.legalName}. Is this right?',
                    fix: 'Fix name',
                    keep: 'Yes, it is right',
                    onFix: () => setState(
                      () => fields['name']!.text = widget.legalName ?? '',
                    ),
                    onKeep: () =>
                        setState(() => nameOk = fields['name']!.text.trim()),
                  ),
                ),
              if (typed &&
                  !changing &&
                  !(widget.direct && _mail.hasMatch(widget.email ?? ''))) ...[
                input('email', 'Email', r'^[^\s@]+@[^\s@]+\.[A-Za-z]{2,24}$'),
              ],
              if (typed) ...[
                const _SafeLine(),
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
              if (typed || register)
                FilledButton(
                  onPressed: widget.busy
                      ? null
                      : () {
                          setState(() => showConsent = true);
                          if (!form.currentState!.validate() ||
                              bank && (!agreed || nameDiffers)) {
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
                  child: widget.busy
                      ? const WaitingLabel('Submitting…')
                      : Text(
                          register
                              ? 'Continue'
                              : changing
                              ? 'Verify new bank account'
                              : widget.direct
                              ? 'Save bank account'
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
              if (typed && !changing)
                TextButton(
                  onPressed: widget.busy
                      ? null
                      : () => setState(() => typing = false),
                  child: const Text('Back'),
                ),
              if (!bank && !register && upiStore != null) ...[
                const SizedBox(height: 14),
                Tk2LiveUpiRow(store: upiStore, hasBank: true),
              ] else if (bank && !typed && upiStore != null)
                ListenableBuilder(
                  listenable: upiStore,
                  builder: (_, _) => Tk2LiveUpiRow.saved(upiStore)
                      ? Padding(
                          padding: const EdgeInsets.only(top: 14),
                          child: Tk2LiveUpiRow(store: upiStore),
                        )
                      : const SizedBox.shrink(),
                ),
              if (!changing && !ready && !bank)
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

/// The same promise as on the UPI page, in one line.
class _SafeLine extends StatelessWidget {
  const _SafeLine();

  @override
  Widget build(BuildContext context) => const Padding(
    padding: EdgeInsets.only(bottom: 16),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(Icons.lock_outline, size: 20, color: AppColors.success),
        SizedBox(width: 10),
        Expanded(
          child: Text(
            '${Tk2ConfidentialPanel.safeTitle}. ${Tk2ConfidentialPanel.safeNote}',
            style: TextStyle(color: AppColors.success),
          ),
        ),
      ],
    ),
  );
}
