import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/primary_button.dart';
import '../../broker/presentation/onboarding_widgets.dart';
import '../data/direct_rent.dart';
import '../data/rent_plan.dart';
import '../data/upi_launch.dart';

/// Pays one rent month to one owner. The payment is written down on the server
/// before any UPI app opens, and the tenant says afterwards what happened.
class RentPayScreen extends StatefulWidget {
  const RentPayScreen({
    required this.gateway,
    required this.invoice,
    this.dailyLimitPaise = 0,
    this.launcher = const UpiLauncher(),
    this.plan,
    this.amount,
    this.lastApp = '',
    this.onApp,
    this.onSent,
    super.key,
  });

  /// Set when this is one of several payments for the month.
  final RentPlan? plan;
  final int? amount;

  /// The UPI app used for the payment before this one.
  final String lastApp;
  final ValueChanged<String>? onApp;
  final VoidCallback? onSent;
  final RentGateway gateway;
  final RentData invoice;
  final int dailyLimitPaise;
  final UpiLauncher launcher;

  @override
  State<RentPayScreen> createState() => _RentPayScreenState();
}

class _RentPayScreenState extends State<RentPayScreen> {
  final typedAmount = TextEditingController(), reference = TextEditingController();
  final scroll = ScrollController();
  String request = rentRequestId();
  List<UpiApp>? apps;
  late int amount = _firstAmount;

  /// The payment already started, or null.
  RentData? attempt;
  String? error, notice, amountError;
  bool busy = false, asking = false, qr = false, checkedChange = false;
  bool changing = false, sent = false;
  bool details = false, otherApps = false, otherWays = false, addReference = false;

  RentPlan? get plan => widget.plan;

  RentData get invoice => widget.invoice;
  bool get bank => invoice.child('payTo').text('type') == 'bank';
  bool get prefilled => invoice.child('payTo').flag('prefilled');
  int get left => invoice.amount('leftPaise');
  bool get changed => invoice.amount('payeeChangedAtMs') > 0;
  int get _firstAmount {
    if (widget.amount != null) return widget.amount!;
    final left = widget.invoice.amount('leftPaise'), limit = widget.dailyLimitPaise;
    return !bank && limit > 0 && left > limit ? limit : left;
  }

  @override
  void initState() {
    super.initState();
    final open = invoice.text('openAttemptId');
    if (open.isNotEmpty) {
      attempt = invoice.rows('attempts').where((row) => row.text('id') == open).firstOrNull;
      if (attempt != null) {
        amount = attempt!.amount('amountPaise');
        asking = true;
      }
    }
    widget.launcher.apps().then((found) {
      if (mounted) setState(() => apps = found);
    });
  }

  /// What changed is always at the top, also when the page was scrolled down.
  void top() {
    if (scroll.hasClients) scroll.jumpTo(0);
  }

  @override
  void dispose() {
    scroll.dispose();
    typedAmount.dispose();
    reference.dispose();
    super.dispose();
  }

  Future<void> run(Future<void> Function() work) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
      notice = null;
    });
    try {
      await work();
    } catch (failure) {
      if (mounted) {
        setState(
          () => error = failure is RentFailure
              ? failure.message
              : 'No connection. Check the payment status before you pay again.',
        );
      }
    } finally {
      if (mounted) {
        setState(() => busy = false);
        top();
      }
    }
  }

  void ask() {
    setState(() => asking = true);
    top();
  }

  /// Same request until it is answered, so a second tap never makes a second payment.
  Future<RentData> start(String method, [String app = '']) async {
    final row = await widget.gateway.call('Begin', {
      'invoiceId': invoice.text('id'),
      'amountPaise': amount,
      'payeeMark': invoice.child('payTo').text('mark'),
      'method': method,
      'app': app,
      'requestId': request,
    });
    if (row.text('state') != 'initiated') {
      throw const RentFailure('This payment was already answered. Go back and open the rent again.');
    }
    if (mounted) setState(() => attempt = row);
    return row;
  }

  Future<void> openApp(UpiApp app) => run(() async {
    final row = await start('upi_app', app.id);
    final opened = await widget.launcher.open(app, row.text('link'));
    if (opened) widget.onApp?.call(app.id);
    if (!mounted) return;
    setState(() {
      asking = true;
      if (!opened) {
        asking = false;
        notice =
            '${app.id == 'any' ? 'No UPI app' : app.name} opened. No money moved. Use the QR code or copy the UPI ID.';
      }
    });
  });

  Future<void> showQr() => run(() async {
    await start('upi_qr');
    if (mounted) setState(() => qr = true);
  });

  Future<void> copy(String text, String said, {String? method}) =>
      run(() async {
        if (method != null) await start(method);
        await Clipboard.setData(ClipboardData(text: text));
        if (mounted) setState(() => notice = said);
      });

  Future<void> answer(String outcome) => run(() async {
    final row = await widget.gateway.call('Report', {
      'attemptId': attempt!.text('id'),
      'outcome': outcome,
      if (outcome == 'paid' && reference.text.trim().isNotEmpty)
        'bankReference': reference.text.trim(),
    });
    if (!mounted) return;
    if (outcome == 'paid' && widget.onSent != null) {
      widget.onSent!();
      return;
    }
    setState(() {
      if (outcome == 'paid') {
        attempt = row;
        sent = true;
      } else {
        attempt = null;
        request = rentRequestId();
        asking = qr = false;
        notice = outcome == 'failed'
            ? 'Marked as failed. If money left your bank, do not pay again. Wait for your bank to return it, or tell us it went through.'
            : 'Payment cancelled. You can try again.';
      }
    });
  });

  @override
  Widget build(BuildContext context) => Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        top: false,
        child: Column(
          children: [
            _header(context),
            Expanded(
              child: ListView(
                controller: scroll,
                padding: const EdgeInsets.fromLTRB(24, 20, 24, 24),
                children: [
                  if (busy) const LinearProgressIndicator(),
                  if (error != null) ...[
                    OnbBanner(error!, kind: 'need', icon: Icons.error_outline),
                    const SizedBox(height: 14),
                  ],
                  if (notice != null) ...[
                    OnbBanner(notice!, kind: 'info', icon: Icons.info_outline),
                    const SizedBox(height: 14),
                  ],
                  if (sent)
                    ..._sent(context)
                  else if (asking)
                    ..._question()
                  else
                    ..._ways(),
                ],
              ),
            ),
          ],
        ),
      ),
  );

  Widget _header(BuildContext context) => RentPayHeader(
    amount: plan?.total ?? amount,
    text:
        'Rent for ${rentMonth(invoice.text('month'))}\n${invoice.text('title')}'
        '${plan == null && amount != left && attempt == null ? '\nPart of ${rentMoney(left)} left to pay' : ''}',
    onBack: () => Navigator.of(context).maybePop(sent),
    child: plan == null ? null : RentSteps(plan!),
  );

  /// Enough to trust the payment and to recognise the name in the UPI app.
  Widget _short() => OnbCard(
    padding: const EdgeInsets.fromLTRB(16, 14, 8, 14),
    child: Row(
      children: [
        const Icon(Icons.verified_user_outlined, color: AppColors.success),
        const SizedBox(width: 12),
        Expanded(
          child: Text.rich(
            TextSpan(
              text: '${rentMoney(amount)} now\n',
              style: const TextStyle(
                fontSize: 19,
                height: 27 / 19,
                fontWeight: FontWeight.w700,
                color: AppColors.heading,
              ),
              children: [
                TextSpan(
                  text:
                      'Your UPI app will show ${invoice.child('payTo').text('name')}',
                  style: const TextStyle(
                    fontSize: 15,
                    height: 21 / 15,
                    fontWeight: FontWeight.w400,
                    color: AppColors.muted,
                  ),
                ),
              ],
            ),
          ),
        ),
        TextButton(
          onPressed: () => setState(() => details = true),
          child: const Text('Details'),
        ),
      ],
    ),
  );

  Widget _recipient() {
    final to = invoice.child('payTo');
    if (plan != null && prefilled && !bank && !changed && !details) return _short();
    return OnbCard(
      child: Column(
        children: [
          if (plan != null) OnbKeyValue('Pay now', rentMoney(amount)),
          OnbKeyValue('Goes to', to.text('name')),
          if (bank) ...[
            OnbKeyValue('Account', to.child('bank').text('number')),
            OnbKeyValue('IFSC', to.child('bank').text('ifsc')),
          ] else
            OnbKeyValue('UPI ID', to.text('upiId')),
          const OnbKeyValue('Checked by', 'TrustKeyper office', last: true),
        ],
      ),
    );
  }

  List<Widget> _ways() {
    final blocked = busy || changed && !checkedChange;
    final phone = widget.launcher.isPhone;
    final list = apps ?? const <UpiApp>[];
    final again = plan == null || otherApps
        ? null
        : list.where((app) => app.id == widget.lastApp).firstOrNull;
    final direct = !bank && prefilled && phone && list.isNotEmpty;
    // With an app to open, the other ways stay one tap away.
    final short = plan != null && direct && !otherWays;
    return [
      if (changed) ...[
        OnbBanner(
          "The owner's payment details changed on ${rentTime(invoice.amount('payeeChangedAtMs'))}. Check the name below. If you are not sure, call the owner first.",
          kind: 'wait',
          icon: Icons.swap_horiz,
        ),
        CheckboxListTile(
          contentPadding: EdgeInsets.zero,
          controlAffinity: ListTileControlAffinity.leading,
          value: checkedChange,
          onChanged: (value) => setState(() => checkedChange = value == true),
          title: const Text('I checked the new name'),
        ),
        const SizedBox(height: 8),
      ],
      _recipient(),
      const SizedBox(height: 16),
      if (qr && attempt != null) ...[
        Center(
          child: Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              border: Border.all(color: AppColors.border),
              borderRadius: BorderRadius.circular(20),
            ),
            child: QrImageView(
              data: attempt!.text('link'),
              size: 220,
              semanticsLabel: 'UPI QR code',
            ),
          ),
        ),
        const SizedBox(height: 10),
        const Text(
          'Scan this with a UPI app on another phone. The amount and the reference are inside.',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.muted),
        ),
        const SizedBox(height: 16),
        PrimaryButton(
          label: 'I have paid',
          onPressed: busy ? null : ask,
        ),
      ] else if (bank) ...[
        PrimaryButton(
          label: 'Copy account number',
          icon: Icons.copy,
          iconBeforeLabel: true,
          onPressed: blocked
              ? null
              : () => copy(
                  invoice.child('payTo').child('bank').text('number'),
                  'Account number copied. Open your bank app and send ${rentMoney(amount)}.',
                  method: 'bank',
                ),
        ),
        const SizedBox(height: 8),
        _small(
          'Copy IFSC code',
          Icons.copy,
          blocked
              ? null
              : () => copy(
                  invoice.child('payTo').child('bank').text('ifsc'),
                  'IFSC code copied.',
                ),
        ),
      ] else ...[
        if (prefilled && phone) ...[
          if (again != null) ...[
            PrimaryButton(
              label: again.id == 'any'
                  ? 'Pay ${rentMoney(amount)} by UPI'
                  : 'Pay ${rentMoney(amount)} with ${again.name}',
              icon: Icons.chevron_right,
              onPressed: blocked ? null : () => openApp(again),
            ),
            if (list.length > 1)
              TextButton(
                onPressed: () => setState(() => otherApps = true),
                child: const Text('Use another app'),
              ),
          ] else if (list.length == 1 && widget.launcher.isAndroid)
            PrimaryButton(
              label: plan == null
                  ? 'Pay Rent via UPI'
                  : 'Pay ${rentMoney(amount)} by UPI',
              icon: Icons.chevron_right,
              onPressed: blocked ? null : () => openApp(list.single),
            )
          else if (list.isNotEmpty) ...[
            Text(
              plan == null ? 'Pay Rent via UPI' : 'Pay ${rentMoney(amount)} with',
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: AppColors.heading,
              ),
            ),
            for (final app in list)
              OnbRow(
                icon: Icons.account_balance_wallet_outlined,
                picture: UpiLogo(app.id),
                title: app.name,
                onTap: blocked ? null : () => openApp(app),
              ),
          ] else if (apps != null)
            const OnbBanner(
              'We did not find a UPI app on this phone. Use the QR code or copy the UPI ID.',
              kind: 'wait',
              icon: Icons.info_outline,
            ),
          const SizedBox(height: 8),
          const Text(
            'Your UPI app opens with everything filled in. Check the name there, then enter your PIN only in that app.',
            style: TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted),
          ),
          const SizedBox(height: 12),
        ] else if (!prefilled) ...[
          PrimaryButton(
            label: 'Copy UPI ID',
            icon: Icons.copy,
            iconBeforeLabel: true,
            onPressed: blocked
                ? null
                : () => copy(
                    invoice.child('payTo').text('upiId'),
                    'UPI ID copied. Open your UPI app, paste it and send ${rentMoney(amount)}.',
                    method: 'upi_copy',
                  ),
          ),
          const SizedBox(height: 8),
          const Text(
            "This is a personal UPI ID. UPI apps do not let other apps fill in a payment to it, so paste the UPI ID in your UPI app.",
            style: TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted),
          ),
          const SizedBox(height: 12),
        ],
        if (short)
          TextButton(
            onPressed: () => setState(() => otherWays = true),
            child: const Text('Other ways to pay'),
          )
        else
          _small('Show QR code', Icons.qr_code_2, blocked ? null : showQr),
        if (prefilled && !short)
          _small(
            'Copy UPI ID',
            Icons.copy,
            blocked
                ? null
                : () => copy(
                    invoice.child('payTo').text('upiId'),
                    'UPI ID copied. Open your UPI app, paste it and send ${rentMoney(amount)}.',
                    method: 'upi_copy',
                  ),
          ),
      ],
      if (!qr) ...[
        if (!short) _small(
          'Copy the amount',
          Icons.currency_rupee,
          blocked
              ? null
              : () => copy(
                  (amount / 100).toStringAsFixed(amount % 100 == 0 ? 0 : 2),
                  'Amount copied.',
                ),
        ),
        if (attempt != null) ...[
          const SizedBox(height: 8),
          PrimaryButton(
            label: 'I have paid',
            onPressed: busy ? null : ask,
          ),
        ] else if (plan == null)
          _part(),
      ],
      const SizedBox(height: 10),
      if (plan == null && !bank && widget.dailyLimitPaise > 0 && left > widget.dailyLimitPaise)
        OnbBanner(
          'Most banks allow about ${rentMoney(widget.dailyLimitPaise)} a day by UPI, across all your UPI apps. Pay ${rentMoney(widget.dailyLimitPaise)} today and the rest tomorrow, or ask the owner for a bank account.',
          kind: 'info',
          icon: Icons.info_outline,
        ),
      const SizedBox(height: 10),
      Text(
        plan != null
            ? 'Each payment goes straight to the right account. We never ask for your PIN or a code.'
            : invoice.text('kind') == 'fee'
            ? 'This part comes to TrustKeyper. We never ask for your PIN or a code.'
            : 'The money goes straight to the owner. TrustKeyper does not receive it and never asks for your PIN or a code.',
        style: const TextStyle(fontSize: 14, height: 20 / 14, color: AppColors.muted),
      ),
    ];
  }

  Widget _small(String label, IconData icon, VoidCallback? tap) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: OutlinedButton.icon(
      onPressed: tap,
      icon: Icon(icon, size: 20),
      label: Text(label),
      style: OutlinedButton.styleFrom(
        minimumSize: const Size.fromHeight(50),
        shape: const StadiumBorder(),
      ),
    ),
  );

  Widget _part() => changing
      ? Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 6),
            OnbTextField(
              key: const ValueKey('rent-amount'),
              label: 'Amount to pay now',
              controller: typedAmount,
              error: amountError,
              prefix: '₹ ',
              keyboard: const TextInputType.numberWithOptions(decimal: true),
            ),
            TextButton(
              onPressed: () {
                final value = rentPaise(typedAmount.text);
                setState(() {
                  if (value == null || value > left) {
                    amountError = 'Write an amount up to ${rentMoney(left)}.';
                  } else {
                    amount = value;
                    changing = false;
                    amountError = null;
                    top();
                  }
                });
              },
              child: const Text('Use this amount'),
            ),
          ],
        )
      : TextButton(
          onPressed: busy ? null : () => setState(() => changing = true),
          child: const Text('Pay only a part now'),
        );

  List<Widget> _question() => [
    Text(
      'Did ${rentMoney(attempt!.amount('amountPaise'))} go through?',
      style: const TextStyle(
        fontSize: 22,
        fontWeight: FontWeight.w700,
        color: AppColors.heading,
      ),
    ),
    const SizedBox(height: 6),
    const Text(
      'Look in your UPI or bank app first. If it says pending, wait and come back. Do not pay again.',
      style: TextStyle(fontSize: 15.5, height: 22 / 15.5, color: AppColors.muted),
    ),
    const SizedBox(height: 16),
    if (plan == null || addReference) ...[
      OnbTextField(
        key: const ValueKey('rent-reference'),
        label: bank ? 'Bank reference (UTR)' : 'UPI reference, 12 digits',
        controller: reference,
      ),
      const SizedBox(height: 6),
      const Text(
        'You can leave this empty. It helps to find your money faster.',
        style: TextStyle(fontSize: 14, color: AppColors.muted),
      ),
      const SizedBox(height: 16),
    ],
    PrimaryButton(
      label: 'Yes, it went through',
      loading: busy,
      onPressed: busy ? null : () => answer('paid'),
    ),
    const SizedBox(height: 10),
    Row(
      children: [
        Expanded(child: _small('It failed', Icons.close, busy ? null : () => answer('failed'))),
        const SizedBox(width: 10),
        Expanded(
          child: _small('I did not pay', Icons.undo, busy ? null : () => answer('cancelled')),
        ),
      ],
    ),
    Center(
      child: TextButton(
        onPressed: busy ? null : () => setState(() => asking = false),
        child: const Text('Show the ways to pay again'),
      ),
    ),
    if (plan != null && !addReference)
      Center(
        child: TextButton(
          onPressed: () => setState(() => addReference = true),
          child: const Text('Add the bank reference'),
        ),
      ),
    Center(
      child: Text(
        'Our reference: ${attempt!.text('reference')}',
        style: const TextStyle(fontSize: 13.5, color: AppColors.muted),
      ),
    ),
  ];

  List<Widget> _sent(BuildContext context) => [
    OnbCentered(
      icon: Icons.hourglass_top,
      kind: 'wait',
      title: 'Waiting for the owner',
      message:
          '${invoice.text('ownerName')} checks the bank account and confirms ${rentMoney(attempt!.amount('amountPaise'))}. Until then this rent is not marked as paid. Do not pay again.',
    ),
    const SizedBox(height: 16),
    PrimaryButton(label: 'Done', onPressed: () => Navigator.of(context).pop(true)),
  ];
}

/// The app's own logo, only to show which app opens. "any" is the UPI mark.
class UpiLogo extends StatelessWidget {
  const UpiLogo(this.app, {super.key});
  final String app;

  @override
  Widget build(BuildContext context) => Container(
    width: 44,
    height: 44,
    alignment: Alignment.center,
    decoration: BoxDecoration(
      color: app == 'phonepe' ? const Color(0xFF5F259F) : Colors.white,
      borderRadius: BorderRadius.circular(14),
      border: Border.all(
        color: app == 'phonepe' ? const Color(0xFF5F259F) : AppColors.border,
      ),
    ),
    child: SvgPicture.asset(
      'assets/upi/$app.svg',
      width: switch (app) {
        'phonepe' => 42,
        'gpay' => 28,
        _ => 36,
      },
      excludeFromSemantics: true,
    ),
  );
}

/// Blue top of every pay page: the amount, the month and the house.
class RentPayHeader extends StatelessWidget {
  const RentPayHeader({
    required this.amount,
    required this.text,
    required this.onBack,
    this.child,
    super.key,
  });
  final int amount;
  final String text;
  final VoidCallback onBack;
  final Widget? child;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    color: AppColors.primary,
    padding: EdgeInsets.fromLTRB(
      12,
      MediaQuery.paddingOf(context).top + 8,
      24,
      22,
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            IconButton(
              tooltip: 'Back',
              onPressed: onBack,
              icon: const Icon(Icons.arrow_back, color: Colors.white),
            ),
            const Expanded(
              child: Text(
                'Pay rent',
                style: TextStyle(fontSize: 18, color: Colors.white),
              ),
            ),
          ],
        ),
        Padding(
          padding: const EdgeInsets.only(left: 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                rentMoney(amount),
                style: const TextStyle(
                  fontSize: 38,
                  fontWeight: FontWeight.w700,
                  color: Colors.white,
                ),
              ),
              Text(
                text,
                style: const TextStyle(
                  fontSize: 16,
                  height: 23 / 16,
                  color: Colors.white,
                ),
              ),
              if (child != null) ...[const SizedBox(height: 16), child!],
            ],
          ),
        ),
      ],
    ),
  );
}

/// One circle for each payment: a tick when sent, then the one to do now.
class RentSteps extends StatelessWidget {
  const RentSteps(this.plan, {super.key});
  final RentPlan plan;

  @override
  Widget build(BuildContext context) {
    final parts = plan.parts, next = plan.next;
    final caption = next < 0
        ? '${plan.sent} of ${parts.length} sent'
        : 'Payment ${next + 1} of ${parts.length}';
    return Semantics(
      container: true,
      label: '$caption. ${plan.sent} already sent.',
      excludeSemantics: true,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (parts.length > 8)
            LinearProgressIndicator(
              value: plan.sent / parts.length,
              minHeight: 8,
              borderRadius: BorderRadius.circular(8),
              color: Colors.white,
              backgroundColor: Colors.white30,
            )
          else
            Row(
              children: [
                for (final (index, part) in parts.indexed) ...[
                  if (index > 0)
                    Expanded(
                      child: Container(
                        height: 3,
                        color: part.done || index == next
                            ? Colors.white
                            : Colors.white30,
                      ),
                    ),
                  _circle(index, part, index == next),
                ],
              ],
            ),
          const SizedBox(height: 10),
          Text(
            caption,
            style: const TextStyle(
              fontSize: 15.5,
              fontWeight: FontWeight.w600,
              color: Colors.white,
            ),
          ),
        ],
      ),
    );
  }

  Widget _circle(int index, RentPart part, bool now) => Container(
    width: 30,
    height: 30,
    alignment: Alignment.center,
    decoration: BoxDecoration(
      shape: BoxShape.circle,
      color: part.done ? Colors.white : null,
      border: Border.all(
        color: part.done || now ? Colors.white : Colors.white54,
        width: now ? 3 : 1.5,
      ),
    ),
    child: part.done
        ? Icon(
            part.state == RentPartState.problem
                ? Icons.priority_high
                : Icons.check,
            size: 19,
            color: AppColors.primary,
          )
        : Text(
            '${index + 1}',
            textScaler: TextScaler.noScaling,
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w700,
              color: now ? Colors.white : Colors.white70,
            ),
          ),
  );
}
