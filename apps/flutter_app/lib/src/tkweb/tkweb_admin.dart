import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/theme/app_colors.dart';
import '../core/theme/app_theme.dart';
import '../core/widgets/tap_away_keyboard.dart';
import '../features/admin/data/broker_portal.dart';
import '../features/admin/presentation/admin_auth_screen.dart';
import '../features/admin/presentation/admin_dashboard_screen.dart';
import '../features/admin/presentation/broker_portal_screen.dart';
import '../features/broker/presentation/signing_requests_screen.dart';
import '../features/direct_rent/data/direct_rent.dart';
import '../features/owner/presentation/owner_property_checks_screen.dart';
import '../tk2/tk2_cloud.dart';

/// The office side of the web app, opened with #admin. The login and the old
/// tools are the main app's admin panel; the broker pages open first.
class TkwAdminApp extends StatefulWidget {
  const TkwAdminApp({super.key, this.auth, this.gateway, this.oldTools, this.rent});

  /// Replaced in tests only.
  final AdminAuthGateway? auth;
  final BrokerPortalGateway? gateway;
  final Widget? oldTools;
  final RentGateway? rent;

  @override
  State<TkwAdminApp> createState() => _TkwAdminAppState();
}

class _TkwAdminAppState extends State<TkwAdminApp> {
  late final AdminAuthGateway _auth = widget.auth ?? FirebaseAdminAuthGateway();
  late final BrokerPortalGateway _gateway = widget.gateway ?? CallableBrokerPortalGateway();

  Widget _gate(Widget child) => _AdminOnly(auth: _auth, child: child);

  late final GoRouter _router = GoRouter(
    initialLocation: '/admin',
    routes: [
      GoRoute(
        path: '/admin/login',
        builder: (context, state) =>
            AdminLoginScreen(gateway: _auth, google: _auth is AdminGoogleSignIn ? _auth as AdminGoogleSignIn : null),
      ),
      GoRoute(
        path: '/admin',
        builder: (context, state) => _gate(
          BrokerPortalScreen(
            gateway: _gateway,
            rent: widget.rent ?? (FirebaseRentGateway.available ? FirebaseRentGateway() : null),
            adminName: Tk2Cloud.on ? Tk2Cloud.auth.currentUser?.displayName : null,
            onOpenOldTools: () => context.push('/admin/tools'),
            onLogout: () async {
              await _auth.signOut();
              _router.go('/admin/login');
            },
          ),
        ),
      ),
      GoRoute(
        path: '/admin/tools',
        builder: (context, state) => _gate(_OldTools(child: widget.oldTools ?? const AdminDashboardScreen())),
      ),
      // Opened from inside the old tools.
      GoRoute(
        path: '/admin/signing-requests',
        builder: (context, state) => _gate(const SigningRequestsScreen(admin: true)),
      ),
      GoRoute(
        path: '/admin/owner-property-checks',
        builder: (context, state) => _gate(const OwnerPropertyChecksScreen()),
      ),
    ],
  );

  @override
  void dispose() {
    _router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp.router(
    title: 'TrustKeyper Admin',
    debugShowCheckedModeBanner: false,
    theme: AppTheme.light,
    routerConfig: _router,
    builder: (context, child) => TkTapAwayKeyboard(child: child!),
  );
}

/// Sends anyone who is not an admin to the login page. A real page change, so
/// the pages behind it start fresh after the login.
class _AdminOnly extends StatefulWidget {
  const _AdminOnly({required this.auth, required this.child});

  final AdminAuthGateway auth;
  final Widget child;

  @override
  State<_AdminOnly> createState() => _AdminOnlyState();
}

class _AdminOnlyState extends State<_AdminOnly> {
  bool _allowed = false;

  @override
  void initState() {
    super.initState();
    _check();
  }

  Future<void> _check() async {
    final allowed = await widget.auth.hasAdminAccess().catchError((Object _) => false);
    if (!mounted) return;
    if (allowed) {
      setState(() => _allowed = true);
    } else {
      context.go('/admin/login');
    }
  }

  @override
  Widget build(BuildContext context) =>
      _allowed ? widget.child : const Scaffold(body: Center(child: CircularProgressIndicator()));
}

/// The old panel has no way back, so it gets one here.
class _OldTools extends StatelessWidget {
  const _OldTools({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Material(
        color: AppColors.primary,
        child: SafeArea(
          bottom: false,
          child: SizedBox(
            height: 48,
            child: Row(
              children: [
                TextButton.icon(
                  onPressed: () => context.go('/admin'),
                  icon: const Icon(Icons.arrow_back, color: Colors.white),
                  label: const Text('Back to brokers', style: TextStyle(color: Colors.white, fontSize: 16)),
                ),
              ],
            ),
          ),
        ),
      ),
      Expanded(child: child),
    ],
  );
}
