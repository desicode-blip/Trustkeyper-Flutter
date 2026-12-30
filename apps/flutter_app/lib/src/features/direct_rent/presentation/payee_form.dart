import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/primary_button.dart';
import '../../../tk2/tk2_payout.dart';
import '../../broker/presentation/onboarding_widgets.dart';
import '../data/direct_rent.dart';

/// Where the owner's rent goes: a UPI ID, a UPI QR photo or a bank account.
/// Used by the owner and by the TrustKeyper office. Sending it changes nothing
/// by itself: the office checks the account first.
class PayeeForm extends StatefulWidget {
  const PayeeForm({
    required this.onSave,
    this.ownerName = '',
    this.office = false,
    this.pickQr,
    super.key,
  });
  final Future<void> Function(Map<String, dynamic> details) onSave;
  final String ownerName;
  final bool office;

  /// The text inside a QR photo. Replaced in tests only.
  final Future<String?> Function()? pickQr;

  @override
  State<PayeeForm> createState() => _PayeeFormState();
}

class _PayeeFormState extends State<PayeeForm> {
  final request = rentRequestId();
  final upi = TextEditingController(), number = TextEditingController();
  final again = TextEditingController(), ifsc = TextEditingController();
  final bank = TextEditingController();
  late final name = TextEditingController(text: widget.ownerName);
  String type = 'upi', kind = '', account = '', qrText = '', qrName = '';
  String? error;
  bool busy = false, tried = false;

  @override
  void dispose() {
    for (final field in [upi, number, again, ifsc, bank, name]) {
      field.dispose();
    }
    super.dispose();
  }

  Future<void> readQr() async {
    setState(() {
      busy = true;
      error = null;
    });
    String? text;
    try {
      if (widget.pickQr != null) {
        text = await widget.pickQr!();
      } else {
        final photo = await ImagePicker().pickImage(
          source: ImageSource.gallery,
          maxWidth: 2400,
        );
        if (photo == null) {
          if (mounted) setState(() => busy = false);
          return;
        }
        text = await tk2ReadQr(await photo.readAsBytes());
      }
    } catch (_) {
      text = null;
    }
    if (!mounted) return;
    final found = text == null ? null : tk2ParseUpiQr(text);
    setState(() {
      busy = false;
      if (found == null) {
        error =
            'We could not find a UPI ID in this photo. Try a clear photo, or type the UPI ID.';
        return;
      }
      qrText = text!;
      qrName = found.name;
      upi.text = found.upiId;
      if (found.name.isNotEmpty) name.text = found.name;
      if (RegExp(r'[?&]mc=(?!0000)\d{4}(&|$)', caseSensitive: false).hasMatch(text)) {
        kind = 'business';
      }
    });
  }

  String? get upiError => tk2UpiError(upi.text.trim().toLowerCase());
  String? get againError =>
      again.text.trim() == number.text.trim() ? null : 'The two numbers are different';
  String? get nameError =>
      name.text.trim().length < 3 ? 'Write the name on the bank account' : null;

  Future<void> save() async {
    setState(() {
      tried = true;
      error = null;
    });
    final wrong =
        nameError != null ||
        account.isEmpty ||
        (type == 'upi'
            ? upiError != null || kind.isEmpty
            : tk2AccountNumberError(number.text.trim()) != null ||
                  againError != null ||
                  tk2IfscError(ifsc.text.trim().toUpperCase()) != null);
    if (wrong) {
      setState(() => error = 'Something is missing. Check the red lines above.');
      return;
    }
    final summary = type == 'upi'
        ? upi.text.trim().toLowerCase()
        : '${number.text.trim()} · ${ifsc.text.trim().toUpperCase()}';
    final sure = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        backgroundColor: Colors.white,
        title: const Text('Check once more'),
        content: Text(
          'Rent will go to:\n\n${name.text.trim()}\n$summary\n\n'
          'Money sent to a wrong account is hard to get back.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: const Text('Change'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialog, true),
            child: const Text('This is correct'),
          ),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    setState(() => busy = true);
    try {
      await widget.onSave({
        'requestId': request,
        'type': type,
        'name': name.text.trim(),
        'accountKind': account,
        if (type == 'upi') ...{
          'upiId': upi.text.trim().toLowerCase(),
          'upiKind': kind,
          if (qrText.isNotEmpty) 'qrText': qrText,
        } else
          'bank': {
            'number': number.text.trim(),
            'ifsc': ifsc.text.trim().toUpperCase(),
            'bank': bank.text.trim(),
          },
      });
      if (mounted) Navigator.pop(context, true);
    } catch (failure) {
      if (mounted) {
        setState(() {
          busy = false;
          error = failure.toString();
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => OnbPage(
    title: widget.office ? "Owner's payment details" : 'Where your rent comes',
    subtitle: widget.office
        ? widget.ownerName
        : 'Tenants pay you directly. TrustKeyper never holds the money.',
    onBack: () => Navigator.of(context).maybePop(),
    footer: [
      PrimaryButton(
        label: widget.office ? 'Save details' : 'Send for checking',
        loading: busy,
        onPressed: busy ? null : save,
      ),
    ],
    children: [
      RentChoice(
        options: const {'upi': 'UPI ID or QR', 'bank': 'Bank account'},
        value: type,
        onPick: (value) => setState(() => type = value),
      ),
      const SizedBox(height: 18),
      RentLockPanel(
        children: [
          if (type == 'upi') ...[
            OutlinedButton.icon(
              onPressed: busy ? null : readQr,
              icon: const Icon(Icons.qr_code_2),
              label: const Text('Add a photo of the UPI QR'),
              style: OutlinedButton.styleFrom(
                backgroundColor: Colors.white,
                minimumSize: const Size.fromHeight(52),
              ),
            ),
            if (qrText.isNotEmpty) ...[
              const SizedBox(height: 10),
              OnbBanner(
                'Found in the QR: ${upi.text}${qrName.isEmpty ? '' : '\nName: $qrName'}\nCheck that this is the right person.',
                kind: 'info',
                icon: Icons.qr_code_scanner,
              ),
            ],
            const SizedBox(height: 14),
            _field(
              'UPI ID',
              upi,
              key: 'upi',
              hint: 'name@bank',
              keyboard: TextInputType.emailAddress,
              error: tried ? upiError : null,
              onChanged: (_) => setState(() => qrText = ''),
            ),
            const SizedBox(height: 14),
            _question('Is it a personal or a business UPI ID?', {
              'personal': 'Personal',
              'business': 'Business',
            }, kind, (value) => kind = value),
          ] else ...[
            _field(
              'Account number',
              number,
              key: 'number',
              keyboard: TextInputType.number,
              error: tried ? tk2AccountNumberError(number.text.trim()) : null,
            ),
            const SizedBox(height: 14),
            _field(
              'Account number again',
              again,
              key: 'again',
              keyboard: TextInputType.number,
              error: tried ? againError : null,
            ),
            const SizedBox(height: 14),
            _field(
              'IFSC code',
              ifsc,
              key: 'ifsc',
              error: tried
                  ? tk2IfscError(ifsc.text.trim().toUpperCase())
                  : null,
            ),
            const SizedBox(height: 14),
            _field('Bank name', bank, key: 'bank'),
          ],
          const SizedBox(height: 14),
          _field(
            'Name on the bank account',
            name,
            key: 'name',
            error: tried ? nameError : null,
          ),
          const SizedBox(height: 14),
          _question('Which kind of account is it?', {
            'resident': 'Normal',
            'nro': 'NRO (NRI)',
            'nre': 'NRE (NRI)',
          }, account, (value) => account = value),
        ],
      ),
      const SizedBox(height: 14),
      OnbBanner(
        widget.office
            ? 'Saving does not start payments. Check the account name first, then approve it.'
            : 'We check the account name before any tenant can pay. We never ask for your UPI PIN or a code.',
        kind: 'info',
        icon: Icons.verified_user_outlined,
      ),
      if (error != null) ...[
        const SizedBox(height: 12),
        OnbBanner(error!, kind: 'need', icon: Icons.error_outline),
      ],
    ],
  );

  Widget _field(
    String label,
    TextEditingController controller, {
    required String key,
    String? hint,
    String? error,
    TextInputType? keyboard,
    ValueChanged<String>? onChanged,
  }) => DecoratedBox(
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
    ),
    child: OnbTextField(
      key: ValueKey('payee-$key'),
      label: label,
      controller: controller,
      hint: hint,
      error: error,
      keyboard: keyboard,
      formatters: keyboard == TextInputType.number
          ? [FilteringTextInputFormatter.digitsOnly]
          : null,
      onChanged: onChanged,
    ),
  );

  Widget _question(
    String title,
    Map<String, String> options,
    String value,
    ValueChanged<String> pick,
  ) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(title, style: const TextStyle(fontSize: 16, color: AppColors.body)),
      const SizedBox(height: 8),
      RentChoice(
        options: options,
        value: value,
        onPick: (picked) => setState(() => pick(picked)),
      ),
      if (tried && value.isEmpty)
        const Padding(
          padding: EdgeInsets.only(top: 6),
          child: Text(
            'Choose one',
            style: TextStyle(fontSize: 13.5, color: AppColors.error),
          ),
        ),
    ],
  );
}

/// A few choices next to each other, one picked.
class RentChoice extends StatelessWidget {
  const RentChoice({
    required this.options,
    required this.value,
    required this.onPick,
    super.key,
  });
  final Map<String, String> options;
  final String value;
  final ValueChanged<String> onPick;

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: 8,
    runSpacing: 8,
    children: [
      for (final option in options.entries)
        ChoiceChip(
          label: Text(option.value),
          selected: value == option.key,
          onSelected: (_) => onPick(option.key),
          showCheckmark: false,
          backgroundColor: Colors.white,
          selectedColor: AppColors.primary,
          side: BorderSide(
            color: value == option.key ? AppColors.primary : AppColors.border,
          ),
          labelStyle: TextStyle(
            fontSize: 15.5,
            color: value == option.key ? Colors.white : AppColors.body,
          ),
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 10),
          shape: const StadiumBorder(),
        ),
    ],
  );
}

/// The standard green "Confidential" panel, saying truthfully who sees this.
class RentLockPanel extends StatelessWidget {
  const RentLockPanel({
    required this.children,
    this.title = 'Confidential',
    this.note =
        'Only the owner, the TrustKeyper office and the tenants who pay this rent see it.',
    super.key,
  });
  final List<Widget> children;
  final String title;
  final String note;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: AppColors.successSoft,
      borderRadius: BorderRadius.circular(20),
      border: Border.all(color: const Color(0xFFBFE6CF)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(Icons.lock_outline, color: AppColors.success),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w700,
                      color: AppColors.success,
                    ),
                  ),
                  Text(
                    note,
                    style: const TextStyle(
                      fontSize: 14,
                      height: 20 / 14,
                      color: AppColors.success,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        ...children,
      ],
    ),
  );
}
