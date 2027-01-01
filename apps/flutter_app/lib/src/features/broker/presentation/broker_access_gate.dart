import 'dart:async';

import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/widgets/session_bound_screen.dart';
import '../../account/data/account_gateway.dart';
import '../../auth/data/firebase_auth_service.dart';
import '../../auth/presentation/auth_screens.dart';
import '../../payments/data/live_visit_gateway.dart';
import '../../payments/presentation/live_visit_screen.dart';
import '../../../tk2/tk2_payout.dart' show Tk2Payout;
import '../data/broker_papers.dart';
import '../data/broker_repository.dart';
import '../data/bank_push.dart';
import '../data/private_documents.dart';

bool get liveBrokerAccessRequired =>
    const bool.fromEnvironment('TK2_LIVE_VISITS') ||
    (Firebase.apps.isNotEmpty &&
        Firebase.app().options.projectId == 'trustkeyper');

/// One boundary around the entire mobile broker navigator, including deep links.
/// Brokers get in with their phone code. Only a paused or closed account is
/// kept out. The bank is asked for later, in [BrokerOnboardingScreen].
List<RouteBase> protectBrokerRoutes(List<RouteBase> routes) {
  if (kIsWeb) return routes;
  bool isBroker(RouteBase r) =>
      r is GoRoute && (r.path == '/broker' || r.path.startsWith('/broker/'));
  return [
    ...routes.where((r) => !isBroker(r)),
    ShellRoute(
      routes: routes.where(isBroker).toList(),
      builder: (context, state, child) {
        if (!liveBrokerAccessRequired) return child;
        final uid = FirebaseAuth.instance.currentUser?.uid;
        return SessionBoundScreen(
          expectedUid: uid,
          onSessionEnded: () {
            if (context.mounted) context.go('/login');
          },
          child: uid == null
              ? const SizedBox.shrink()
              : BrokerAccessGate(
                  key: ValueKey(uid),
                  pushUid: uid,
                  profiles: FirebaseBrokerRepository().watchProfile,
                  readBank: LiveVisitGateway(uid).payoutStatus,
                  checkBank: LiveVisitGateway(uid).payoutStatus,
                  pendingSnapshot: () =>
                      LiveVisitGateway(uid).payoutStatus(savedOnly: true),
                  papers: BrokerPapers.firebase(uid),
                  submitBank: (data) =>
                      LiveVisitGateway(uid).call('onboard', data),
                  approve: () => FirebaseFunctions.instanceFor(
                    region: 'asia-south1',
                  ).httpsCallable('approveAfterOnboarding').call<void>({}),
                  signOut: FirebaseAuthService.instance.signOut,
                  openBank: (context, edit) => Navigator.of(context).push<void>(
                    MaterialPageRoute(
                      builder: (_) => SessionBoundScreen(
                        expectedUid: uid,
                        child: LiveVisitScreen(
                          listingId: '',
                          embedded: true,
                          bankOnly: true,
                          editBank: edit,
                          legalName: BrokerAccess.read(
                            context,
                          )?.profile?.displayName,
                          email: _knownEmail(context),
                        ),
                      ),
                    ),
                  ),
                  child: child,
                ),
        );
      },
    ),
  ];
}

/// Asked once: the login's email, or the one typed with the bank details.
String? _knownEmail(BuildContext context) {
  final own = BrokerAccess.read(context)?.profile?.email ?? '';
  return own.isNotEmpty ? own : Tk2Payout.live?.account['email'] as String?;
}

class BrokerAccess extends InheritedWidget {
  const BrokerAccess({
    super.key,
    this.profile,
    required this.bank,
    required this.refresh,
    required this.readBank,
    this.papers,
    this.savePaper,
    this.openBank,
    this.submitBank,
    this.approve,
    this.checking = false,
    required super.child,
  });
  final BrokerProfile? profile;
  final LiveRow bank;

  /// Asks Razorpay again. [readBank] reads our last saved answer.
  final Future<void> Function() refresh, readBank;

  /// Onboarding photos already saved. Null while unknown.
  final Set<BrokerPaper>? papers;
  final Future<void> Function(BrokerPaper, DocumentFile)? savePaper;

  /// The bank form, or with `true` the page to change a submitted bank.
  final Future<void> Function(BuildContext, bool edit)? openBank;

  /// Passes the bank saved in the onboarding to Razorpay, so that nobody types
  /// it twice. Quiet when it cannot be passed on yet.
  final Future<void> Function(LiveRow)? submitBank;

  /// Asks the server to approve a finished onboarding. Quiet when it can't.
  final Future<void> Function()? approve;
  final bool checking;

  bool get bankVerified => bank['state'] == 'verified';

  static BrokerAccess? of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<BrokerAccess>();

  /// The latest values, for button taps.
  static BrokerAccess? read(BuildContext context) =>
      context.getInheritedWidgetOfExactType<BrokerAccess>();

  @override
  bool updateShouldNotify(BrokerAccess oldWidget) =>
      bank != oldWidget.bank ||
      profile != oldWidget.profile ||
      papers != oldWidget.papers ||
      checking != oldWidget.checking;
}

class BrokerAccessGate extends StatefulWidget {
  const BrokerAccessGate({
    super.key,
    required this.profiles,
    required this.checkBank,
    this.readBank,
    this.pendingSnapshot,
    this.pushUid,
    this.papers,
    this.submitBank,
    this.approve,
    required this.openBank,
    required this.signOut,
    required this.child,
  });
  final Stream<BrokerProfile> Function() profiles;
  final Future<LiveRow> Function() checkBank;
  final Future<LiveRow> Function()? readBank, pendingSnapshot;
  final String? pushUid;
  final BrokerPapers? papers;
  final Future<LiveRow> Function(LiveRow)? submitBank;
  final Future<void> Function()? approve;
  final Future<void> Function(BuildContext, bool) openBank;
  final Future<void> Function() signOut;
  final Widget child;
  @override
  State<BrokerAccessGate> createState() => _BrokerAccessGateState();
}

class _BrokerAccessGateState extends State<BrokerAccessGate>
    with WidgetsBindingObserver {
  StreamSubscription<BrokerProfile>? subscription;
  BrokerProfile? profile;
  LiveRow bank = const {'state': 'loading'};
  bool checking = false, opening = false, profileError = false;
  Set<BrokerPaper>? papers;
  Future<void>? reading;
  int generation = 0;
  Timer? pendingTimer;
  BankPush? pendingPush;

  void syncPendingPush() {
    final uid = widget.pushUid;
    if (bank['state'] != 'pending' || uid == null || !BankPush.supported) {
      pendingPush?.dispose();
      pendingPush = null;
      return;
    }
    final push = pendingPush ??= BankPush(uid)
      ..onAlert = () {
        if (mounted && bank['state'] == 'pending') unawaited(readBank());
      };
    unawaited(push.prepare());
  }

  // Only watch the saved decision while waiting. The server owns provider retries.
  void observePending([int remaining = 30]) {
    pendingTimer?.cancel();
    final snapshot = widget.pendingSnapshot;
    if (remaining <= 0 || snapshot == null || bank['state'] != 'pending') {
      return;
    }
    final request = generation;
    pendingTimer = Timer(const Duration(minutes: 1), () async {
      if (!mounted || request != generation || opening || checking) return;
      try {
        final result = await snapshot().timeout(const Duration(seconds: 20));
        if (!mounted || request != generation || opening || checking) return;
        if (result['state'] == 'verified') {
          setState(() => bank = result);
          syncPendingPush();
          return;
        }
      } catch (_) {
        // Try again at the next minute.
      }
      if (mounted && request == generation) observePending(remaining - 1);
    });
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    watch();
  }

  bool get usable => profile?.canUseApp == true;

  void watch() {
    unawaited(subscription?.cancel());
    subscription = widget.profiles().listen(
      (value) {
        if (!mounted) return;
        final was = usable;
        if (was &&
            !value.canUseApp &&
            deletingAccountUid.isNotEmpty &&
            deletingAccountUid == widget.pushUid) {
          return;
        }
        setState(() {
          profile = value;
          profileError = false;
          if (!value.canUseApp) {
            generation++;
            checking = false;
            bank = const {'state': 'profile'};
          }
        });
        if (!usable) syncPendingPush();
        if (!was && usable) {
          unawaited(readBank());
          unawaited(readPapers());
        }
      },
      onError: (Object _) {
        // A dropped connection must not throw an open workspace away.
        if (mounted && profile == null) setState(() => profileError = true);
      },
    );
  }

  Future<void> readPapers() async {
    final source = widget.papers;
    if (source == null) return;
    try {
      final found = await source.saved().timeout(const Duration(seconds: 20));
      if (mounted) setState(() => papers = found);
    } catch (_) {
      // Unknown. The onboarding page reads them again.
    }
  }

  Future<void> savePaper(BrokerPaper paper, DocumentFile file) async {
    await widget.papers!.save(paper, file).timeout(const Duration(seconds: 90));
    if (mounted) setState(() => papers = {...?papers, paper});
  }

  Future<void> readBank() async {
    if (papers == null) unawaited(readPapers());
    await refresh(saved: true);
  }

  Future<void> refresh({bool saved = false}) async {
    if (opening || !mounted || !usable) return;
    if (checking) return reading;
    return reading = _read(saved);
  }

  Future<void> _read(bool saved) async {
    final request = ++generation;
    setState(() => checking = true);
    LiveRow next;
    try {
      final check = saved
          ? widget.readBank ?? widget.checkBank
          : widget.checkBank;
      next = await check().timeout(const Duration(seconds: 35));
      if (next['state'] is! String ||
          ['register', 'addRole'].contains(next['state'])) {
        next = const {'state': 'error'};
      }
    } catch (_) {
      next = const {'state': 'error'};
    }
    // A dropped connection does not undo a bank Razorpay already verified.
    if (next['state'] == 'error' && bank['state'] == 'verified') next = bank;
    if (!mounted || request != generation) return;
    setState(() {
      bank = next;
      checking = false;
    });
    syncPendingPush();
    observePending();
  }

  Future<void> submitBank(LiveRow data) async {
    if (!usable || bank['state'] != 'new') return;
    await reading;
    try {
      await widget.submitBank!(data).timeout(const Duration(seconds: 60));
    } catch (_) {
      // An answer can get lost after Razorpay accepted it: never send twice,
      // read what was saved instead.
    }
    if (mounted) await readBank();
  }

  Future<void> approve() async {
    if (!usable) return;
    await reading;
    if (bank['state'] != 'profile') return;
    try {
      await widget.approve!().timeout(const Duration(seconds: 30));
    } catch (_) {
      // Still waiting for approval; the notice says so. Asked again next time.
      return;
    }
    if (mounted) await readBank();
  }

  Future<void> openBank(BuildContext from, bool edit) async {
    if (opening || !usable) return;
    opening = true;
    try {
      await widget.openBank(from, edit);
    } finally {
      opening = false;
      if (mounted) {
        await reading;
        await readBank();
      }
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed) pendingTimer?.cancel();
    if (state == AppLifecycleState.resumed && bank['state'] != 'verified') {
      unawaited(readBank());
    }
  }

  @override
  void dispose() {
    generation++;
    pendingTimer?.cancel();
    pendingPush?.dispose();
    WidgetsBinding.instance.removeObserver(this);
    unawaited(subscription?.cancel());
    super.dispose();
  }

  Future<void> signOut() async {
    try {
      await widget.signOut();
      if (mounted) context.go('/login');
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Could not sign out. Please try again.'),
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final current = profile;
    if (current != null && current.canUseApp) {
      return BrokerAccess(
        profile: current,
        bank: bank,
        refresh: refresh,
        readBank: readBank,
        papers: papers,
        savePaper: widget.papers == null ? null : savePaper,
        openBank: openBank,
        submitBank: widget.submitBank == null ? null : submitBank,
        approve: widget.approve == null ? null : approve,
        checking: checking,
        child: widget.child,
      );
    }
    if (current != null &&
        (current.paused || current.approvalStatus == 'rejected')) {
      return const AccountPausedScreen();
    }
    // No broker role on this login, or the profile could not be read.
    final stopped = current != null || profileError;
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: !stopped
              ? const CircularProgressIndicator()
              : Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      current == null
                          ? 'Could not open your account. Check your internet.'
                          : 'This login is not set up as a property agent.',
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: current == null
                          ? () {
                              setState(() => profileError = false);
                              watch();
                            }
                          : () => context.go('/'),
                      child: Text(current == null ? 'Try again' : 'Continue'),
                    ),
                    TextButton(
                      onPressed: signOut,
                      child: const Text('Sign out'),
                    ),
                  ],
                ),
        ),
      ),
    );
  }
}
