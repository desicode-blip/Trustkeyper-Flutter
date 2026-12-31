import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/media/photo_quality.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/primary_button.dart';
import '../../../tk2/tk2_payout.dart' show Tk2LiveUpiRow, Tk2Payout;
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

enum OnboardingStep { aadhaar, photo, bank }

enum StepState { todo, waiting, problem, done }

StepState brokerStepState(BrokerAccess access, OnboardingStep step) {
  final papers = access.papers ?? const <BrokerPaper>{};
  final bank = BankStatus(access.bank);
  return switch (step) {
    OnboardingStep.aadhaar =>
      papers.contains(BrokerPaper.aadhaarFront) &&
              papers.contains(BrokerPaper.aadhaarBack)
          ? StepState.done
          : StepState.todo,
    OnboardingStep.photo =>
      papers.contains(BrokerPaper.selfie) ? StepState.done : StepState.todo,
    OnboardingStep.bank =>
      bank.verified
          ? StepState.done
          : bank.waiting
          ? StepState.waiting
          : bank.problem && bank.state != 'error'
          ? StepState.problem
          : StepState.todo,
  };
}

int _stepsDone(BrokerAccess access) => OnboardingStep.values
    .where((s) => brokerStepState(access, s) == StepState.done)
    .length;

/// The values after the last change has reached the page.
Future<BrokerAccess?> _latest(BuildContext context) async {
  await WidgetsBinding.instance.endOfFrame;
  return context.mounted ? BrokerAccess.read(context) : null;
}

/// True when this broker's payouts are verified. Otherwise opens the
/// onboarding and returns the answer afterwards. The staging app has no live
/// bank, so nothing is asked there.
Future<bool> brokerReady(BuildContext context, {required String reason}) async {
  final first = BrokerAccess.read(context);
  if (first == null || first.bankVerified) return true;
  // The bank may have been verified since the app opened, or still be loading.
  await first.readBank();
  if (!context.mounted) return false;
  if ((await _latest(context))?.bankVerified == true) return true;
  if (!context.mounted) return false;
  await openBrokerOnboarding(context, reason: reason);
  if (!context.mounted) return false;
  return (await _latest(context))?.bankVerified == true;
}

Future<void> openBrokerOnboarding(BuildContext context, {String? reason}) =>
    Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => BrokerOnboardingScreen(reason: reason)),
    );

/// Bank rows in Payments and Profile: the onboarding first, the bank page
/// once a bank was submitted.
Future<void> openBrokerBank(BuildContext context) async {
  final access = BrokerAccess.read(context);
  if (access == null) return;
  if (BankStatus(access.bank).submitted) {
    await access.openBank?.call(context, true);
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
    final state = access.bank['state'];
    // Nothing to say until both answers are in.
    if (access.papers == null || ['loading', 'error'].contains(state)) {
      return const SizedBox.shrink();
    }
    final done = _stepsDone(access);
    if (done == OnboardingStep.values.length) return const SizedBox.shrink();
    final bank = brokerStepState(access, OnboardingStep.bank);
    final checking =
        bank == StepState.waiting && done == OnboardingStep.values.length - 1;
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
                            : '$done of ${OnboardingStep.values.length} done · Aadhaar, photo, bank',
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

  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Step $filled of ${OnboardingStep.values.length}',
    child: Row(
      children: [
        for (var i = 0; i < OnboardingStep.values.length; i++)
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
        final next = OnboardingStep.values
            .where((s) => brokerStepState(access, s) != StepState.done)
            .firstOrNull;
        if (next == null) {
          Navigator.of(context).pop();
          return;
        }
        if (next == OnboardingStep.bank) {
          // A failed bank opens as a form again, one being checked as its
          // status.
          await access.openBank?.call(
            context,
            brokerStepState(access, next) == StepState.problem,
          );
          if (!mounted) return;
          final after = await _latest(context);
          if (after == null || !mounted) return;
          final status = BankStatus(after.bank);
          if (!status.verified && !status.waiting) return;
          final navigator = Navigator.of(context);
          await _showSubmitted(context, status.verified);
          if (mounted) navigator.pop();
          return;
        }
        final saved = await Navigator.of(context).push<bool>(
          MaterialPageRoute(
            builder: (_) => next == OnboardingStep.aadhaar
                ? const AadhaarStepScreen()
                : const SelfieStepScreen(),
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
    final current = OnboardingStep.values
        .where((s) => states[s] != StepState.done)
        .firstOrNull;
    final loading = access.papers == null || access.bank['state'] == 'loading';
    (IconData, String, String) info(OnboardingStep s) => switch (s) {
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
        'Bank account',
        switch (states[s]!) {
          StepState.waiting => 'Submitted. Razorpay is checking it',
          StepState.problem => 'One thing to fix',
          StepState.done => 'Verified by Razorpay',
          StepState.todo =>
            Tk2Payout.live != null && Tk2LiveUpiRow.saved(Tk2Payout.live!)
                ? 'UPI is saved. Add a bank to get paid now'
                : 'Where your visit money comes',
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
            : states[current] == StepState.waiting
            ? 'Check bank status'
            : states[current] == StepState.problem
            ? 'Fix bank details'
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
          '3 steps to get paid',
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
        for (final (i, s) in OnboardingStep.values.indexed)
          IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Column(
                  children: [
                    _Marker(info(s).$1, states[s]!, current: s == current),
                    if (i < OnboardingStep.values.length - 1)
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

Future<void> _showSubmitted(
  BuildContext context,
  bool verified,
) => showDialog<void>(
  context: context,
  builder: (dialog) => AlertDialog(
    icon: Icon(
      verified ? Icons.verified_outlined : Icons.schedule,
      size: 44,
      color: verified ? AppColors.success : AppColors.warning,
    ),
    title: Text(verified ? 'You’re all set' : 'Details submitted'),
    content: Text(
      verified
          ? 'Razorpay verified your bank. You can take visit payments and send properties to house owners.'
          : 'Razorpay is checking your bank. This can take 15 minutes or more. Keep using the app. We’ll update this when it is done.',
    ),
    actions: [
      if (!verified)
        TextButton(
          onPressed: () => launchUrl(Uri.parse('tel:+918088516875')),
          child: const Text('Call us'),
        ),
      FilledButton(
        onPressed: () => Navigator.pop(dialog),
        child: const Text('OK'),
      ),
    ],
  ),
);
