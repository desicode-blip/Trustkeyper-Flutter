import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/approved_navigation.dart';
import '../../../core/widgets/session_bound_screen.dart';
import '../../auth/data/firebase_auth_service.dart';
import '../../auth/presentation/auth_screens.dart';
import '../../payments/data/live_visit_gateway.dart';
import '../../payments/presentation/broker_bank_summary.dart';
import '../../payments/presentation/live_visit_screen.dart';
import '../data/broker_repository.dart';

bool get liveBrokerAccessRequired =>
    const bool.fromEnvironment('TK2_LIVE_VISITS') ||
    (Firebase.apps.isNotEmpty &&
        Firebase.app().options.projectId == 'trustkeyper');

/// One boundary around the entire mobile broker navigator, including deep links.
/// A locked session never mounts the private routes or their stream listeners.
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
                  profiles: FirebaseBrokerRepository().watchProfile,
                  checkBank: LiveVisitGateway(uid).payoutStatus,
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

class BrokerAccess extends InheritedWidget {
  const BrokerAccess({
    super.key,
    required this.bank,
    required this.refresh,
    required super.child,
  });
  final LiveRow bank;
  final VoidCallback refresh;
  static BrokerAccess? of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<BrokerAccess>();
  @override
  bool updateShouldNotify(BrokerAccess oldWidget) => bank != oldWidget.bank;
}

class BrokerAccessGate extends StatefulWidget {
  const BrokerAccessGate({
    super.key,
    required this.profiles,
    required this.checkBank,
    required this.openBank,
    required this.signOut,
    required this.child,
  });
  final Stream<BrokerProfile> Function() profiles;
  final Future<LiveRow> Function() checkBank;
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
  int generation = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    watch();
  }

  void watch() {
    unawaited(subscription?.cancel());
    subscription = widget.profiles().listen(
      (value) {
        if (!mounted) return;
        final wasApproved = profile?.canCreateAgreements == true;
        setState(() {
          profile = value;
          profileError = false;
          if (!value.canCreateAgreements) {
            generation++;
            checking = false;
            bank = const {'state': 'profile'};
          }
        });
        if (!wasApproved && value.canCreateAgreements) unawaited(refresh());
      },
      onError: (Object _) {
        if (!mounted) return;
        setState(() {
          generation++;
          checking = false;
          profileError = true;
          profile = null;
          bank = const {'state': 'error'};
        });
      },
    );
  }

  Future<void> refresh() async {
    if (checking || opening || !mounted) return;
    if (profile?.canCreateAgreements != true) {
      watch();
      return;
    }
    final request = ++generation;
    setState(() => checking = true);
    LiveRow next;
    try {
      next = await widget.checkBank().timeout(const Duration(seconds: 35));
      if (next['state'] is! String ||
          ['profile', 'register', 'addRole'].contains(next['state'])) {
        next = const {'state': 'error'};
      }
    } catch (_) {
      next = const {'state': 'error'};
    }
    if (!mounted || request != generation) return;
    setState(() {
      bank = next;
      checking = false;
    });
  }

  Future<void> openBank() async {
    if (opening || checking || profile?.canCreateAgreements != true) return;
    opening = true;
    try {
      await widget.openBank(context, BankStatus(bank).submitted);
    } finally {
      opening = false;
      if (mounted) await refresh();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) unawaited(refresh());
  }

  @override
  void dispose() {
    generation++;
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
    if (profile?.paused == true) return const AccountPausedScreen();
    final approved = profile?.canCreateAgreements == true;
    if (approved && bank['state'] == 'verified') {
      // Keep unfinished forms mounted across a resume, but block interaction
      // until a fresh server response authorizes this session again.
      return Stack(
        fit: StackFit.expand,
        children: [
          BrokerAccess(bank: bank, refresh: refresh, child: widget.child),
          if (checking)
            const ModalBarrier(dismissible: false, color: Colors.white),
          if (checking) const Center(child: CircularProgressIndicator()),
        ],
      );
    }
    final rejected = profile?.approvalStatus == 'rejected';
    final waiting = profile == null && !profileError;
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: const Text('Payments'),
        actions: [
          TextButton(onPressed: signOut, child: const Text('Sign out')),
        ],
      ),
      bottomNavigationBar: ApprovedBrokerNavigation(
        selectedIndex: 3,
        locked: const {0, 1, 2, 4},
        onSelected: (_) => refresh(),
      ),
      body: SafeArea(
        child: Align(
          alignment: Alignment.topCenter,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 540),
            child: ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
              children: [
                Container(
                  padding: const EdgeInsets.all(18),
                  decoration: BoxDecoration(
                    color: AppColors.primarySoft,
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(
                        Icons.lock_outline,
                        color: AppColors.primaryDark,
                      ),
                      Text(
                        'Unlock your agent account',
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'Complete both checks here in Payments to unlock all property agent tools.',
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(
                    approved
                        ? Icons.check_circle
                        : rejected || profileError
                        ? Icons.error_outline
                        : Icons.schedule,
                    color: approved
                        ? AppColors.success
                        : rejected || profileError
                        ? AppColors.error
                        : AppColors.warning,
                  ),
                  title: const Text('1. TrustKeyper approval'),
                  subtitle: Text(
                    approved
                        ? 'Approved'
                        : profileError
                        ? 'Could not check approval. Try again.'
                        : waiting
                        ? 'Checking approval…'
                        : rejected
                        ? 'Profile not approved. Contact TrustKeyper for help.'
                        : 'Pending. We’ll update this page when the team approves your profile.',
                  ),
                ),
                const Divider(),
                const SizedBox(height: 10),
                Text(
                  '2. Razorpay bank verification',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 12),
                if (approved)
                  Semantics(
                    liveRegion: true,
                    child: BrokerBankSummary(
                      bank: bank,
                      refreshing: checking,
                      open: openBank,
                      refresh: refresh,
                    ),
                  )
                else ...[
                  const Text(
                    'After approval, tap Add bank account here in Payments. Submit your own bank details and return here to check the status.',
                  ),
                  if (waiting || checking)
                    const LinearProgressIndicator()
                  else
                    TextButton.icon(
                      onPressed: refresh,
                      icon: const Icon(Icons.refresh),
                      label: const Text('Refresh status'),
                    ),
                ],
                TextButton.icon(
                  onPressed: () => launchUrl(Uri.parse('tel:+918088516875')),
                  icon: const Icon(Icons.phone_outlined),
                  label: const Text('Call TrustKeyper for help'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
