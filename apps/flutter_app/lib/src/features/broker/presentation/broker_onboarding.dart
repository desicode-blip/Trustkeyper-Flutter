import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../../../core/media/photo_quality.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/primary_button.dart';
import '../../../tk2/tk2_payout.dart'
    show Tk2DirectPayoutScreen, Tk2Payout, Tk2PayoutMethod;
import '../../auth/data/firebase_auth_service.dart';
import '../../auth/presentation/approved_auth_widgets.dart'
    show ApprovedOtpInput, ApprovedPhoneField;
import '../../payments/presentation/broker_bank_summary.dart';
import '../data/broker_papers.dart';
import '../data/private_documents.dart';
import 'broker_access_gate.dart';

// The broker's onboarding, adapted from the Washkrew captain app: a list of
// steps, Aadhaar photos, a selfie, then where the money should go. The app
// works without it. It is asked for when money or a house owner is involved.

typedef TakePhoto =
    Future<Uint8List?> Function({required bool camera, bool front});

/// Camera or gallery. Replaced in tests.
TakePhoto takeOnboardingPhoto = _takePhoto;

Future<Uint8List?> _takePhoto({
  required bool camera,
  bool front = false,
}) async {
  final file = await ImagePicker().pickImage(
    source: camera ? ImageSource.camera : ImageSource.gallery,
    preferredCameraDevice: front ? CameraDevice.front : CameraDevice.rear,
    maxWidth: 2200,
    imageQuality: 85,
  );
  return file?.readAsBytes();
}

enum OnboardingStep { phone, aadhaar, photo, bank }

/// Someone who logged in with an email adds their phone first.
List<OnboardingStep> _steps(BrokerAccess access) => [
  for (final s in OnboardingStep.values)
    if (s != OnboardingStep.phone || access.profile?.phone.isEmpty == true) s,
];

enum StepState { todo, waiting, problem, done }

StepState brokerStepState(BrokerAccess access, OnboardingStep step) {
  final papers = access.papers ?? const <BrokerPaper>{};
  final bank = BankStatus(access.bank);
  return switch (step) {
    OnboardingStep.phone =>
      access.profile?.phone.isNotEmpty == true
          ? StepState.done
          : StepState.todo,
    OnboardingStep.aadhaar =>
      papers.contains(BrokerPaper.aadhaarFront) &&
              papers.contains(BrokerPaper.aadhaarBack)
          ? StepState.done
          : StepState.todo,
    OnboardingStep.photo =>
      papers.contains(BrokerPaper.selfie) ? StepState.done : StepState.todo,
    OnboardingStep.bank =>
      bank.verified || Tk2Payout.saved
          ? StepState.done
          : bank.waiting
          ? StepState.waiting
          : bank.problem && bank.state != 'error'
          ? StepState.problem
          : StepState.todo,
  };
}

int _stepsDone(BrokerAccess access) => _steps(
  access,
).where((s) => brokerStepState(access, s) == StepState.done).length;

/// The values after the last change has reached the page.
Future<BrokerAccess?> _latest(BuildContext context) async {
  await WidgetsBinding.instance.endOfFrame;
  return context.mounted ? BrokerAccess.read(context) : null;
}

/// A house owner gets messages once the onboarding is done: Aadhaar, photo and
/// a UPI ID or bank account. A bank Razorpay verified before is also enough.
/// Opens the onboarding when something is missing and returns the answer
/// afterwards. The staging app asks nothing here.
Future<bool> brokerReady(BuildContext context, {required String reason}) async {
  final first = BrokerAccess.read(context);
  if (first == null) return true;
  bool ready(BrokerAccess? access) =>
      access != null &&
      (access.bankVerified || _stepsDone(access) == _steps(access).length);
  if (ready(first)) return true;
  // The photos or the bank may still be loading.
  await first.readBank();
  if (!context.mounted) return false;
  if (ready(await _latest(context))) return true;
  if (!context.mounted) return false;
  await openBrokerOnboarding(context, reason: reason);
  if (!context.mounted) return false;
  return ready(await _latest(context));
}

/// Before a home goes to a tenant: the onboarding, then the bank saved there is
/// passed on to Razorpay. Tenants can only book visits once Razorpay has
/// checked it, so the broker is told when that is still open. [sendAnyway] is
/// false where the link itself cannot be made without it.
Future<bool> tenantLinkReady(
  BuildContext context, {
  required String reason,
  bool sendAnyway = true,
}) async {
  final first = BrokerAccess.read(context);
  if (first == null || first.bankVerified) return true;
  if (!await brokerReady(context, reason: reason) || !context.mounted) {
    return false;
  }
  await _passOnBank(context);
  if (!context.mounted) return false;
  final access = await _latest(context);
  if (access == null || !context.mounted) return false;
  if (access.bankVerified) return true;
  final bank = BankStatus(access.bank);
  final open = ['new', 'correction'].contains(bank.state);
  final hasBank = _savedBank != null;
  final choice = await showDialog<bool>(
    context: context,
    builder: (dialog) => AlertDialog(
      title: const Text('Tenants can’t book visits yet'),
      content: Text(switch (bank.state) {
        'new' when !hasBank =>
          'They can see the home. To let them book visits, add a bank account too.',
        'new' || 'correction' =>
          'They can see the home. They can book visits after Razorpay checks your bank.',
        'profile' =>
          'They can see the home. They can book visits after TrustKeyper approves your account and Razorpay checks your bank.',
        _ =>
          'They can see the home. They can’t book visits until your bank is checked. Status now: ${bank.title}.',
      }),
      actions: [
        if (open)
          TextButton(
            onPressed: () => Navigator.pop(dialog, false),
            child: Text(hasBank ? 'Finish bank check' : 'Add bank'),
          ),
        FilledButton(
          onPressed: () => Navigator.pop(dialog, sendAnyway),
          child: Text(sendAnyway ? 'Send anyway' : 'OK'),
        ),
      ],
    ),
  );
  if (choice == true) return true;
  if (choice == null || !open || !context.mounted) return false;
  await access.openBank?.call(context, false);
  if (!context.mounted) return false;
  return (await _latest(context))?.bankVerified == true;
}

Tk2PayoutMethod? get _savedBank => Tk2Payout.live == null
    ? null
    : Tk2Payout.of(
        Tk2Payout.live!.account,
      ).methods.where((m) => m.isBank).firstOrNull;

/// The bank from the onboarding goes to Razorpay as it is. Only with the
/// consent given there, and only while Razorpay has none.
Future<void> _passOnBank(BuildContext context) async {
  final access = await _latest(context);
  final bank = _savedBank, store = Tk2Payout.live;
  if (access?.submitBank == null || bank == null || store == null) return;
  if (access!.bank['state'] != 'new' || bank.data['consentAt'] == null) return;
  final own = access.profile?.email ?? '';
  final email = own.isNotEmpty ? own : store.account['email'] as String? ?? '';
  if (email.isEmpty) return;
  await access.submitBank!({
    'name': bank.holder,
    'email': email,
    'number': bank.number,
    'confirmNumber': bank.number,
    'ifsc': bank.ifsc,
    'consent': true,
  });
}

Future<void> openBrokerOnboarding(BuildContext context, {String? reason}) =>
    Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => BrokerOnboardingScreen(reason: reason)),
    );

/// Profile's "Bank for my money": the onboarding first, then the saved UPI IDs
/// and bank accounts.
Future<void> openBrokerBank(BuildContext context) async {
  final access = BrokerAccess.read(context);
  if (access == null) return;
  final store = Tk2Payout.live;
  if (Tk2Payout.saved && store != null) {
    await Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => Tk2DirectPayoutScreen(store: store)),
    );
  } else if (BankStatus(access.bank).submitted) {
    await access.openBank?.call(context, true);
  } else {
    await openBrokerOnboarding(context);
  }
}

/// The Payments page's bank card is about visit fees, so it opens Razorpay's
/// bank page once the onboarding is done.
Future<void> openVisitBank(BuildContext context) async {
  await _passOnBank(context);
  if (!context.mounted) return;
  final access = BrokerAccess.read(context);
  if (access == null) return;
  final submitted = BankStatus(access.bank).submitted;
  if (submitted || _stepsDone(access) == _steps(access).length) {
    await access.openBank?.call(context, submitted);
  } else {
    await openBrokerOnboarding(context);
  }
}

/// Stays on Home and Payments until every step is done.
class OnboardingBanner extends StatelessWidget {
  const OnboardingBanner({super.key});

  @override
  Widget build(BuildContext context) {
    final access = BrokerAccess.of(context);
    if (access == null) return const SizedBox.shrink();
    return ListenableBuilder(
      listenable: Tk2Payout.live ?? const AlwaysStoppedAnimation(0),
      builder: (context, _) => _banner(context, access),
    );
  }

  Widget _banner(BuildContext context, BrokerAccess access) {
    final state = access.bank['state'];
    // Nothing to say until both answers are in.
    if (access.papers == null ||
        !Tk2Payout.saved && ['loading', 'error'].contains(state)) {
      return const SizedBox.shrink();
    }
    final done = _stepsDone(access);
    final total = _steps(access).length;
    if (done == total) return const SizedBox.shrink();
    final bank = brokerStepState(access, OnboardingStep.bank);
    final checking = bank == StepState.waiting && done == total - 1;
    return Padding(
      padding: const EdgeInsets.only(bottom: 20),
      child: Material(
        key: const ValueKey('onboarding-banner'),
        color: AppColors.warningSoft,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: const BorderSide(color: Color(0xFFF3C98B)),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: () => openBrokerOnboarding(context),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 24,
                  backgroundColor: Colors.white,
                  foregroundColor: AppColors.warning,
                  child: Icon(
                    checking ? Icons.schedule : Icons.badge_outlined,
                    size: 24,
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        checking
                            ? 'Razorpay is checking your bank'
                            : bank == StepState.problem
                            ? 'Your bank needs attention'
                            : 'Complete your onboarding',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 2),
                      Text(
                        checking
                            ? 'You can keep using the app'
                            : '$done of $total done · Aadhaar, photo, bank or UPI',
                        style: const TextStyle(
                          fontSize: 15,
                          height: 20 / 15,
                          color: AppColors.warning,
                        ),
                      ),
                    ],
                  ),
                ),
                const Icon(Icons.chevron_right, color: AppColors.warning),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Page extends StatelessWidget {
  const _Page({required this.title, required this.children, this.footer});
  final String title;
  final List<Widget> children;
  final Widget? footer;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(title), centerTitle: true),
    body: SafeArea(
      child: Column(
        children: [
          Expanded(
            child: ListView(
              padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
              children: children,
            ),
          ),
          if (footer != null)
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 8, 24, 16),
              child: footer,
            ),
        ],
      ),
    ),
  );
}

/// The dashes at the top of each step: how far along you are.
class OnboardingBar extends StatelessWidget {
  const OnboardingBar({required this.filled, super.key});
  final int filled;
  static const _bars = 3;

  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Step $filled of $_bars',
    child: Row(
      children: [
        for (var i = 0; i < _bars; i++)
          Expanded(
            child: Container(
              height: 5,
              margin: EdgeInsets.only(left: i == 0 ? 0 : 6),
              decoration: BoxDecoration(
                color: i < filled ? AppColors.primary : AppColors.border,
                borderRadius: BorderRadius.circular(3),
              ),
            ),
          ),
      ],
    ),
  );
}

/// "3 steps to get paid": what is done, what is next, then one step after
/// the other without coming back here in between.
class BrokerOnboardingScreen extends StatefulWidget {
  const BrokerOnboardingScreen({this.reason, super.key});

  /// Why it opened, when a tap on something else brought the broker here.
  final String? reason;

  @override
  State<BrokerOnboardingScreen> createState() => _BrokerOnboardingState();
}

class _BrokerOnboardingState extends State<BrokerOnboardingScreen> {
  bool running = false;

  Future<void> _go() async {
    if (running) return;
    setState(() => running = true);
    try {
      while (true) {
        if (!mounted) return;
        final access = await _latest(context);
        if (access == null || !mounted) return;
        final next = _steps(access)
            .where((s) => brokerStepState(access, s) != StepState.done)
            .firstOrNull;
        if (next == null) {
          Navigator.of(context).pop();
          return;
        }
        final store = Tk2Payout.live;
        if (next == OnboardingStep.bank) {
          final navigator = Navigator.of(context);
          if (store == null) return;
          await navigator.push<void>(
            MaterialPageRoute(
              builder: (_) => Tk2DirectPayoutScreen(store: store),
            ),
          );
          if (!mounted || !Tk2Payout.saved) return;
          await _passOnBank(context);
          if (!mounted) return;
          await _showDone(context);
          if (mounted) navigator.pop();
          return;
        }
        final saved = await Navigator.of(context).push<bool>(
          MaterialPageRoute(
            builder: (_) => switch (next) {
              OnboardingStep.phone => const PhoneStepScreen(),
              OnboardingStep.aadhaar => const AadhaarStepScreen(),
              _ => const SelfieStepScreen(),
            },
          ),
        );
        if (saved != true) return;
      }
    } finally {
      if (mounted) setState(() => running = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final access = BrokerAccess.of(context)!;
    final states = {
      for (final s in OnboardingStep.values) s: brokerStepState(access, s),
    };
    final steps = _steps(access);
    final current = steps.where((s) => states[s] != StepState.done).firstOrNull;
    final loading =
        access.papers == null ||
        access.bank['state'] == 'loading' && !Tk2Payout.saved;
    (IconData, String, String) info(OnboardingStep s) => switch (s) {
      OnboardingStep.phone => (
        Icons.phone_outlined,
        'Mobile number',
        'One code, so owners and tenants can reach you',
      ),
      OnboardingStep.aadhaar => (
        Icons.badge_outlined,
        'Aadhaar',
        'Photo of the front and back',
      ),
      OnboardingStep.photo => (
        Icons.face_outlined,
        'Your photo',
        'A quick selfie to match your Aadhaar',
      ),
      OnboardingStep.bank => (
        Icons.account_balance_outlined,
        'Bank or UPI',
        switch (states[s]!) {
          StepState.waiting => 'Razorpay is checking your bank',
          StepState.problem => 'One thing to fix',
          StepState.done =>
            access.bankVerified ? 'Verified by Razorpay' : 'Saved',
          StepState.todo => 'Where your money comes',
        },
      ),
    };
    return _Page(
      title: 'Complete onboarding',
      footer: PrimaryButton(
        label: current == null
            ? 'Done'
            : loading && !access.checking
            ? 'Try again'
            : states[current] == StepState.waiting ||
                  states[current] == StepState.problem
            ? 'Add bank or UPI'
            : _stepsDone(access) == 0
            ? 'Start'
            : 'Continue',
        loading: running || loading && access.checking,
        onPressed: loading
            ? access.readBank
            : current == null
            ? () => Navigator.of(context).pop()
            : _go,
      ),
      children: [
        if (widget.reason != null)
          Container(
            margin: const EdgeInsets.only(bottom: 20),
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppColors.warningSoft,
              borderRadius: BorderRadius.circular(14),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(
                  Icons.lock_outline,
                  size: 20,
                  color: AppColors.warning,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    '${widget.reason} You do this only once.',
                    style: const TextStyle(color: AppColors.warning),
                  ),
                ),
              ],
            ),
          ),
        Text(
          '${steps.length} steps to get paid',
          style: Theme.of(context).textTheme.displaySmall,
        ),
        const SizedBox(height: 6),
        Text(
          'Here’s what comes next. We’ll take you through each one.',
          style: Theme.of(
            context,
          ).textTheme.bodyLarge?.copyWith(color: AppColors.muted),
        ),
        const SizedBox(height: 28),
        for (final (i, s) in steps.indexed)
          IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Column(
                  children: [
                    _Marker(info(s).$1, states[s]!, current: s == current),
                    if (i < steps.length - 1)
                      Expanded(
                        child: Container(
                          width: 2,
                          constraints: const BoxConstraints(minHeight: 34),
                          color: states[s] == StepState.done
                              ? AppColors.success
                              : AppColors.border,
                        ),
                      ),
                  ],
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.only(top: 2, bottom: 24),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Step ${i + 1}',
                          style: const TextStyle(
                            fontSize: 14,
                            color: AppColors.muted,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          info(s).$2,
                          style: Theme.of(context).textTheme.titleLarge
                              ?.copyWith(
                                fontSize: 19,
                                color: s == current
                                    ? AppColors.heading
                                    : AppColors.muted,
                              ),
                        ),
                        const SizedBox(height: 2),
                        Text(info(s).$3),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        const _PrivateNote(
          'Only for you. Your photos are private and never shown to owners or tenants.',
        ),
      ],
    );
  }
}

class _Marker extends StatelessWidget {
  const _Marker(this.icon, this.state, {required this.current});
  final IconData icon;
  final StepState state;
  final bool current;

  @override
  Widget build(BuildContext context) {
    final (Color back, Color front, IconData shown) = switch (state) {
      StepState.done => (AppColors.success, Colors.white, Icons.check),
      StepState.problem => (
        AppColors.errorSoft,
        AppColors.error,
        Icons.warning_amber_rounded,
      ),
      StepState.waiting => (
        AppColors.warningSoft,
        AppColors.warning,
        Icons.schedule,
      ),
      StepState.todo when current => (AppColors.primary, Colors.white, icon),
      StepState.todo => (AppColors.surfaceMuted, AppColors.muted, icon),
    };
    return Container(
      width: 48,
      height: 48,
      decoration: BoxDecoration(
        color: back,
        shape: BoxShape.circle,
        border: state == StepState.todo && !current
            ? Border.all(color: AppColors.border, width: 1.5)
            : null,
      ),
      child: Icon(shown, color: front, size: 22),
    );
  }
}

/// The app's standard green "only for you" panel.
class _PrivateNote extends StatelessWidget {
  const _PrivateNote(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: AppColors.successSoft,
      borderRadius: BorderRadius.circular(14),
    ),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Icon(Icons.lock_outline, size: 20, color: AppColors.success),
        const SizedBox(width: 12),
        Expanded(
          child: Text(text, style: const TextStyle(color: AppColors.success)),
        ),
      ],
    ),
  );
}

String _issue(PhotoIssue issue) => switch (issue) {
  PhotoIssue.tooDark => 'Too dark',
  PhotoIssue.tooSmall => 'Too far',
  PhotoIssue.obscured => 'Covered',
  PhotoIssue.unreadable => 'Can’t read',
};

enum _View { start, checking, clear, unclear }

/// Front, then back: pick a photo, see it checked, take it again if needed.
class AadhaarStepScreen extends StatefulWidget {
  const AadhaarStepScreen({super.key});

  @override
  State<AadhaarStepScreen> createState() => _AadhaarStepState();
}

class _AadhaarStepState extends State<AadhaarStepScreen> {
  late BrokerPaper side =
      BrokerAccess.read(context)?.papers?.contains(BrokerPaper.aadhaarFront) ==
          true
      ? BrokerPaper.aadhaarBack
      : BrokerPaper.aadhaarFront;
  _View view = _View.start;
  Uint8List? photo;
  PhotoIssue? issue;
  String? error;

  String get word => side == BrokerPaper.aadhaarFront ? 'front' : 'back';

  Future<void> _choose() async {
    final camera = await showModalBottomSheet<bool>(
      context: context,
      showDragHandle: true,
      backgroundColor: Colors.white,
      builder: (sheet) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 0, 24, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'Aadhaar $word photo',
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 4),
              Text('The $word of the card, all 4 corners inside.'),
              const SizedBox(height: 12),
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.photo_camera_outlined),
                title: const Text('Take photo'),
                onTap: () => Navigator.pop(sheet, true),
              ),
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.photo_library_outlined),
                title: const Text('Choose from gallery'),
                onTap: () => Navigator.pop(sheet, false),
              ),
            ],
          ),
        ),
      ),
    );
    if (camera == null || !mounted) return;
    Uint8List? bytes;
    try {
      bytes = await takeOnboardingPhoto(camera: camera);
    } catch (_) {
      if (mounted) {
        setState(
          () => error = camera
              ? 'Allow Camera for TrustKeyper in your phone settings.'
              : 'Allow Photos for TrustKeyper in your phone settings.',
        );
      }
      return;
    }
    if (bytes == null || !mounted) return;
    setState(() {
      photo = bytes;
      error = issue = null;
      view = _View.checking;
    });
    final found = await checkPhotoQuality(bytes);
    if (!mounted) return;
    if (found != null) {
      setState(() {
        issue = found;
        view = _View.unclear;
      });
      return;
    }
    try {
      await BrokerAccess.read(context)!.savePaper!(
        side,
        DocumentFile(name: '${side.file}.jpg', bytes: bytes),
      );
      if (mounted) setState(() => view = _View.clear);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        view = _View.start;
        error = e is DocumentFailure
            ? e.message
            : 'The photo was not saved. Check your internet and try again.';
      });
    }
  }

  void _continue() {
    if (side == BrokerPaper.aadhaarBack) {
      Navigator.of(context).pop(true);
      return;
    }
    setState(() {
      side = BrokerPaper.aadhaarBack;
      view = _View.start;
      photo = null;
    });
  }

  Widget _tip(IconData icon, String text) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: Row(
      children: [
        Icon(icon, size: 20, color: AppColors.primaryDark),
        const SizedBox(width: 12),
        Expanded(
          child: Text(text, style: Theme.of(context).textTheme.titleMedium),
        ),
      ],
    ),
  );

  Widget _frame(Color border, {String? badge, IconData? icon}) => Container(
    height: 200,
    clipBehavior: Clip.antiAlias,
    decoration: BoxDecoration(
      color: AppColors.surfaceMuted,
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: border, width: 2),
    ),
    child: Stack(
      fit: StackFit.expand,
      children: [
        Image.memory(
          photo!,
          fit: BoxFit.cover,
          errorBuilder: (_, _, _) => const Icon(
            Icons.badge_outlined,
            size: 40,
            color: AppColors.muted,
          ),
        ),
        if (view == _View.checking) ...[
          const ColoredBox(color: Color(0x8022282D)),
          const Center(child: CircularProgressIndicator(color: Colors.white)),
        ],
        if (badge != null)
          Positioned(
            left: 12,
            top: 12,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(20),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(icon, size: 16, color: border),
                  const SizedBox(width: 6),
                  Text(
                    badge,
                    style: TextStyle(
                      fontWeight: FontWeight.w600,
                      color: border,
                    ),
                  ),
                ],
              ),
            ),
          ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    final heading = Theme.of(context).textTheme.displaySmall;
    return PopScope(
      canPop: view != _View.checking,
      child: _Page(
        title: 'Aadhaar',
        footer: switch (view) {
          _View.start => PrimaryButton(
            label: 'Add photo of the $word',
            onPressed: _choose,
          ),
          _View.checking => const PrimaryButton(
            label: 'Checking…',
            onPressed: null,
          ),
          _View.clear => PrimaryButton(
            label: side == BrokerPaper.aadhaarFront
                ? 'Next: back of the card'
                : 'Continue',
            onPressed: _continue,
          ),
          _View.unclear => PrimaryButton(
            label: 'Take again',
            icon: Icons.photo_camera_outlined,
            iconBeforeLabel: true,
            onPressed: _choose,
          ),
        },
        children: [
          const OnboardingBar(filled: 1),
          const SizedBox(height: 24),
          ...switch (view) {
            _View.start => [
              const Align(
                alignment: Alignment.centerLeft,
                child: Icon(
                  Icons.badge_outlined,
                  size: 30,
                  color: AppColors.primaryDark,
                ),
              ),
              const SizedBox(height: 8),
              Text('Aadhaar, $word side', style: heading),
              const SizedBox(height: 6),
              Text(
                'Add a clear photo of the $word of your own card.',
                style: Theme.of(context).textTheme.bodyLarge,
              ),
              const SizedBox(height: 24),
              _tip(Icons.wb_sunny_outlined, 'Stand in light'),
              _tip(Icons.crop_free, 'All 4 corners inside'),
              _tip(Icons.do_not_touch_outlined, 'No finger on the card'),
              const SizedBox(height: 10),
              const _PrivateNote(
                'Only for you. This photo is private and never shown to owners or tenants.',
              ),
            ],
            _View.checking => [
              Text('Checking your photo', style: heading),
              const SizedBox(height: 6),
              const Text(
                'Making sure the card is clear, then saving it. This takes a few seconds.',
              ),
              const SizedBox(height: 16),
              _frame(AppColors.primary),
            ],
            _View.clear => [
              Text('Photo is clear', style: heading),
              const SizedBox(height: 6),
              Text('The $word of your Aadhaar is saved.'),
              const SizedBox(height: 16),
              _frame(AppColors.success, badge: 'Clear', icon: Icons.check),
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton(
                  onPressed: _choose,
                  child: const Text('Use a different photo'),
                ),
              ),
            ],
            _View.unclear => [
              Text('Photo is not clear', style: heading),
              const SizedBox(height: 16),
              _frame(AppColors.error, badge: _issue(issue!), icon: Icons.close),
              const SizedBox(height: 22),
              _tip(Icons.wb_sunny_outlined, 'Stand in light'),
              _tip(Icons.crop_free, 'All 4 corners inside'),
              _tip(Icons.do_not_touch_outlined, 'No finger on the card'),
            ],
          },
          if (error != null) ...[
            const SizedBox(height: 16),
            Semantics(
              liveRegion: true,
              child: Text(
                error!,
                style: const TextStyle(color: AppColors.error),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

/// Adds a phone to an account that logged in with email. Replaced in tests.
FirebaseAuthService Function() onboardingAuth = () =>
    FirebaseAuthService.instance;

class PhoneStepScreen extends StatefulWidget {
  const PhoneStepScreen({super.key});

  @override
  State<PhoneStepScreen> createState() => _PhoneStepState();
}

class _PhoneStepState extends State<PhoneStepScreen> {
  final number = TextEditingController(), code = TextEditingController();
  bool sent = false, busy = false;

  /// The field shows the number with a space.
  String get digits => number.text.replaceAll(RegExp(r'\D'), '');
  String? error;

  @override
  void dispose() {
    number.dispose();
    code.dispose();
    super.dispose();
  }

  void _stop(String? message, {bool? codeSent}) {
    if (!mounted) return;
    setState(() {
      busy = false;
      error = message;
      sent = codeSent ?? sent;
    });
  }

  Future<void> _done() async {
    try {
      await onboardingAuth().saveLinkedPhone();
    } catch (_) {
      return _stop(
        'Your number is checked, but did not save. Check your internet and try again.',
        codeSent: false,
      );
    }
    final store = Tk2Payout.live;
    final phone = onboardingAuth().currentUser?.phoneNumber;
    if (store != null && phone != null) {
      await store.setBroker(store.brokerName, phone);
    }
    if (mounted) Navigator.of(context).pop(true);
  }

  Future<void> _send() async {
    if (busy) return;
    // Linked before, but the profile did not save: no second code.
    if (onboardingAuth().currentUser?.phoneNumber != null) return _done();
    if (!RegExp(r'^[6-9]\d{9}$').hasMatch(digits)) {
      return _stop('Enter a valid 10-digit mobile number');
    }
    setState(() {
      busy = true;
      error = null;
      code.clear();
    });
    await onboardingAuth().requestPhoneOtp(
      phoneNumber: digits,
      linkToCurrentUser: true,
      onCodeSent: () => _stop(null, codeSent: true),
      onError: _stop,
      onAutoVerified: (_) => _done(),
    );
  }

  Future<void> _verify() async {
    if (busy) return;
    if (code.text.length != 6) return _stop('Type the 6-digit code');
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await onboardingAuth().verifyPhoneOtp(code.text, linkToCurrentUser: true);
      await _done();
    } on FirebaseAuthFailure catch (e) {
      _stop(e.message);
    } catch (_) {
      _stop('Could not check the code. Check your internet and try again.');
    }
  }

  @override
  Widget build(BuildContext context) => _Page(
    title: 'Mobile number',
    footer: PrimaryButton(
      label: sent ? 'Continue' : 'Get OTP',
      loading: busy,
      onPressed: sent ? _verify : _send,
    ),
    children: [
      Text(
        sent ? 'Type the code' : 'What is your mobile number?',
        style: Theme.of(context).textTheme.displaySmall,
      ),
      const SizedBox(height: 6),
      Text(
        sent
            ? 'Sent to +91 ${number.text.trim()}'
            : 'You can log in with it or your email later.',
        style: Theme.of(context).textTheme.bodyLarge,
      ),
      const SizedBox(height: 24),
      if (sent)
        ApprovedOtpInput(controller: code)
      else
        ApprovedPhoneField(controller: number, enabled: !busy),
      if (sent)
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton(
            onPressed: busy ? null : () => _stop(null, codeSent: false),
            child: const Text('Change number or send again'),
          ),
        ),
      if (error != null) ...[
        const SizedBox(height: 14),
        Semantics(
          liveRegion: true,
          child: Text(error!, style: const TextStyle(color: AppColors.error)),
        ),
      ],
    ],
  );
}

class SelfieStepScreen extends StatefulWidget {
  const SelfieStepScreen({super.key});

  @override
  State<SelfieStepScreen> createState() => _SelfieStepState();
}

class _SelfieStepState extends State<SelfieStepScreen> {
  Uint8List? photo;
  bool busy = false;
  String? error;

  Future<void> _shoot() async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    String? problem;
    try {
      final bytes = await takeOnboardingPhoto(camera: true, front: true);
      if (!mounted || bytes == null) return;
      setState(() => photo = bytes);
      final issue = await checkPhotoQuality(bytes);
      if (!mounted) return;
      if (issue != null) {
        problem = '${_issue(issue)}. Stand in light and take it again.';
        return;
      }
      await BrokerAccess.read(context)!.savePaper!(
        BrokerPaper.selfie,
        DocumentFile(name: 'selfie.jpg', bytes: bytes),
      );
      if (mounted) Navigator.of(context).pop(true);
    } on DocumentFailure catch (e) {
      problem = e.message;
    } catch (_) {
      problem = photo == null
          ? 'Allow Camera for TrustKeyper in your phone settings.'
          : 'The photo was not saved. Check your internet and try again.';
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
          error = problem;
          if (problem != null) photo = null;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: !busy,
    child: Scaffold(
      backgroundColor: const Color(0xFF11181F),
      appBar: AppBar(
        title: const Text('Your photo'),
        centerTitle: true,
        backgroundColor: const Color(0xFF11181F),
        foregroundColor: Colors.white,
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
          child: Column(
            children: [
              const OnboardingBar(filled: 2),
              Expanded(
                child: Center(
                  child: FittedBox(
                    child: SizedBox(
                      width: 226,
                      height: 296,
                      child: CustomPaint(
                        foregroundPainter: _Oval(),
                        child: photo == null
                            ? const Icon(
                                Icons.face_outlined,
                                size: 72,
                                color: Colors.white70,
                              )
                            : ClipOval(
                                child: Image.memory(photo!, fit: BoxFit.cover),
                              ),
                      ),
                    ),
                  ),
                ),
              ),
              Semantics(
                liveRegion: true,
                child: Text(
                  error ??
                      (busy && photo != null
                          ? 'Saving your photo…'
                          : 'Face inside the oval. No cap, no mask.'),
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 17,
                    height: 24 / 17,
                    color: error == null
                        ? Colors.white
                        : const Color(0xFFFFB4AB),
                  ),
                ),
              ),
              if (busy && photo != null) ...[
                const SizedBox(height: 14),
                const SizedBox.square(
                  dimension: 24,
                  child: CircularProgressIndicator(
                    strokeWidth: 2.5,
                    color: Colors.white,
                  ),
                ),
              ],
              const SizedBox(height: 22),
              Semantics(
                button: true,
                label: 'Take photo',
                child: InkResponse(
                  key: const ValueKey('take-selfie'),
                  onTap: busy ? null : _shoot,
                  radius: 48,
                  child: Container(
                    width: 84,
                    height: 84,
                    padding: const EdgeInsets.all(5),
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      border: Border.all(color: Colors.white, width: 5),
                    ),
                    child: DecoratedBox(
                      decoration: const BoxDecoration(
                        color: Colors.white,
                        shape: BoxShape.circle,
                      ),
                      child: busy
                          ? const Padding(
                              padding: EdgeInsets.all(18),
                              child: CircularProgressIndicator(strokeWidth: 3),
                            )
                          : null,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class _Oval extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final path = Path()..addOval(Offset.zero & size);
    final paint = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3;
    for (final m in path.computeMetrics()) {
      for (double d = 0; d < m.length; d += 13) {
        canvas.drawPath(m.extractPath(d, d + 7), paint);
      }
    }
  }

  @override
  bool shouldRepaint(_Oval oldDelegate) => false;
}

Future<void> _showDone(BuildContext context) => showDialog<void>(
  context: context,
  builder: (dialog) => AlertDialog(
    icon: const Icon(
      Icons.check_circle_outline,
      size: 44,
      color: AppColors.success,
    ),
    title: const Text('You’re all set'),
    content: const Text('You can now send properties to house owners.'),
    actions: [
      FilledButton(
        onPressed: () => Navigator.pop(dialog),
        child: const Text('OK'),
      ),
    ],
  ),
);
