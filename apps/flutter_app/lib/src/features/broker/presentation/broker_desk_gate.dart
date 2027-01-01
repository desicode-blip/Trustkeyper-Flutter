import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/app_brand.dart';
import '../../../core/widgets/primary_button.dart';
import '../../auth/data/account_roles.dart';
import '../../owner/data/owner_homes.dart';

const rentalDeskUrl = 'https://desk.trustkeyper.com';
const adminPhoneDisplay = '+91 8088516875';
const adminPhoneDigits = '918088516875';

/// Web only. A person who chose "broker" lands here after logging in.
/// Approved (by TrustKeyper staff) -> straight to the Rental Desk.
/// Not an agent but has a home with one -> their owner page.
/// Anyone else -> told they are not authorised and shown who to contact.
class BrokerDeskGate extends StatefulWidget {
  const BrokerDeskGate({this.gateway, this.openLink, this.homes, this.onOwner, super.key});
  final OwnerHomesGateway? homes;
  final VoidCallback? onOwner;
  final AccountRoleGateway? gateway;
  final Future<bool> Function(Uri)? openLink;
  @override
  State<BrokerDeskGate> createState() => _BrokerDeskGateState();
}

enum _GateState { checking, opening, notAuthorised, failed }

class _BrokerDeskGateState extends State<BrokerDeskGate> {
  late final AccountRoleGateway gateway =
      widget.gateway ?? FirebaseAccountRoleGateway();
  _GateState state = _GateState.checking;
  @override
  void initState() {
    super.initState();
    _check();
  }

  Future<bool> _open(Uri uri) =>
      widget.openLink?.call(uri) ?? launchUrl(uri, webOnlyWindowName: '_self');

  Future<void> _check() async {
    if (state != _GateState.checking) {
      setState(() => state = _GateState.checking);
    }
    try {
      final account = await gateway.read();
      if (!mounted) return;
      if (account.deskAccess) {
        setState(() => state = _GateState.opening);
        await _open(Uri.parse(rentalDeskUrl));
      } else if (await _ownsHomes()) {
        if (!mounted) return;
        widget.onOwner != null ? widget.onOwner!() : context.go('/owner');
      } else {
        if (!mounted) return;
        setState(() => state = _GateState.notAuthorised);
      }
    } catch (_) {
      if (mounted) setState(() => state = _GateState.failed);
    }
  }

  Future<bool> _ownsHomes() async {
    try {
      return !(await (widget.homes ?? FirebaseOwnerHomesGateway()).read()).isEmpty;
    } catch (_) {
      return false;
    }
  }

  Widget _body() {
    switch (state) {
      case _GateState.checking:
      case _GateState.opening:
        return Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const CircularProgressIndicator(),
            const SizedBox(height: 20),
            Text(
              state == _GateState.checking
                  ? 'Checking your access...'
                  : 'Taking you to the Rental Desk...',
              style: const TextStyle(fontSize: 17, color: AppColors.muted),
            ),
          ],
        );
      case _GateState.failed:
        return Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'We could not check your access.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 16),
            PrimaryButton(label: 'Try again', onPressed: _check),
          ],
        );
      case _GateState.notAuthorised:
        return Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'You are not authorised as a property agent yet',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.w600,
                height: 1.25,
                color: AppColors.heading,
              ),
            ),
            const SizedBox(height: 14),
            const Text(
              'Your phone number or email is not on our approved list. Please contact the admin and we will help you.',
              textAlign: TextAlign.center,
              style: TextStyle(
                fontSize: 17,
                height: 1.4,
                color: AppColors.muted,
              ),
            ),
            const SizedBox(height: 22),
            PrimaryButton(
              label: 'WhatsApp the admin · $adminPhoneDisplay',
              onPressed: () => _open(
                Uri.https('wa.me', '/$adminPhoneDigits', {
                  'text': 'Hi TrustKeyper, please authorise me as a property agent.',
                }),
              ),
            ),
            const SizedBox(height: 8),
            TextButton(
              onPressed: () => _open(Uri.parse('tel:+$adminPhoneDigits')),
              child: const Text('Call $adminPhoneDisplay'),
            ),
          ],
        );
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: Colors.white,
    body: SafeArea(
      child: Column(
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(24, 18, 24, 0),
            child: Align(
              alignment: Alignment.centerLeft,
              child: AppBrand(height: 34),
            ),
          ),
          Expanded(
            child: Center(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 480),
                  child: _body(),
                ),
              ),
            ),
          ),
        ],
      ),
    ),
  );
}
