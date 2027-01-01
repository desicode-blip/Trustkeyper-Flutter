import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/data/property_onboarding.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import 'tk2_deal_screens.dart' show saveTk2PrivateFile;
import 'tk2_manage_screens.dart' show Tk2ConfidentialPanel;
import 'tk2_send.dart';
import 'tk2_store.dart';

/// The house a broker asked its owner to add ("Send link to owner").
///
/// Property onboarding only (Aman, 9 Dec 2026): owner, property, rent and keys.
/// Aadhaar, bank details, old agreements, the agreement and signing belong to
/// rent agreement preparation, later, when a tenant blocks the house. They are
/// never asked here. An owner may still send them early from their link; then
/// they wait in their own confidential panel (1 Jan 2027).
class Tk2OwnerSetupScreen extends StatelessWidget {
  const Tk2OwnerSetupScreen({required this.store, required this.id, super.key});
  final Tk2Store store;
  final String id;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([PropertyOnboardingStore.instance, store]),
    builder: (context, _) {
      final item = PropertyOnboardingStore.instance.byId(id);
      if (item == null) {
        return OnbPage(
          title: 'Property',
          onBack: () => _back(context),
          children: const [OnbBanner('This request was removed.', icon: Icons.info_outline)],
        );
      }
      return _Body(store: store, item: item, house: tk2HouseFromOwner(store, item));
    },
  );
}

void _back(BuildContext context) => context.canPop() ? context.pop() : context.go('/home');

/// The house the owner added from this request's link (server build), or null
/// while the owner has not sent it yet.
Tk2Listing? tk2HouseFromOwner(Tk2Store store, PropertyOnboarding item) {
  final invite = RegExp(r'#i-([A-Za-z0-9]{20})').firstMatch(item.inviteLink)?.group(1);
  final listingId = invite == null ? null : store.sync?.listingForInvite(invite);
  return listingId == null ? null : store.listing(listingId);
}

class _Body extends StatelessWidget {
  const _Body({required this.store, required this.item, required this.house});
  final Tk2Store store;
  final PropertyOnboarding item;
  final Tk2Listing? house;

  String get _first => item.ownerName.trim().split(' ').first;

  String _ago(int at) {
    if (at <= 0) return 'just now';
    final d = DateTime.now().difference(DateTime.fromMillisecondsSinceEpoch(at));
    if (d.inMinutes < 2) return 'just now';
    if (d.inHours < 1) return '${d.inMinutes} min ago';
    if (d.inDays < 1) return '${d.inHours} h ago';
    return d.inDays == 1 ? 'yesterday' : '${d.inDays} days ago';
  }

  Widget _section(IconData icon, String title, String sub, {required bool got, String? from}) => OnbRow(
    icon: icon,
    tone: got ? 'ok' : 'mute',
    title: title,
    subtitle: sub,
    chevron: false,
    trailing: OnbPill(got ? 'Received' : (from ?? 'Waiting'), got ? 'ok' : (from != null ? 'info' : 'mute'), loading: !got && from == null),
  );

  List<Widget> _sections() {
    final h = house;
    final got = h != null;
    final p = h?.property;
    final contact = item.channel == 'email' ? item.contact : '+91 ${item.contact}';
    String join(List<String> parts) => parts.where((x) => x.trim().isNotEmpty).join(' · ');
    return [
      _section(
        Icons.person_outline,
        'Owner details',
        got ? join([h.ownerName.isEmpty ? item.ownersFull : h.ownerName, h.ownerPhone.isEmpty ? contact : h.ownerPhone]) : join([item.ownersFull, contact]),
        got: got,
        from: got ? null : 'From you',
      ),
      _section(
        Icons.home_outlined,
        'Property details',
        got
            ? join([p!.rooms, h.society, h.locality, if (p.floor > 0 || p.totalFloors > 0) 'Floor ${p.floor}/${p.totalFloors}', h.furnishingText, if (h.photos.isNotEmpty) '${h.photos.length} photos'])
            : 'Address, BHK, floor, furnishing and photos',
        got: got,
      ),
      _section(
        Icons.currency_rupee,
        'Rent details',
        got
            ? join([if (h.hasRent) 'Rent ${h.rentLine}', if (h.deposit > 0) 'Deposit ${Tk2Store.money(h.deposit)}', 'Available ${h.availableFrom.isEmpty ? 'now' : 'from ${h.availableFrom}'}'])
            : 'Rent, deposit, maintenance and move-in date',
        got: got,
      ),
      _section(
        Icons.vpn_key_outlined,
        'Keys and visits',
        got ? join([h.keys, h.note.split('\n').first]) : 'Who has the keys and when people can visit',
        got: got,
      ),
    ];
  }

  Future<void> _remind(BuildContext context) => onbMessageOwner(
    context,
    item,
    0,
    'Hi $_first, a reminder to add your house on TrustKeyper. It takes a few minutes:',
    ask: true,
  );

  Future<void> _call() async {
    if (item.channel == 'email') return;
    await launchUrl(Uri.parse('tel:+91${item.contact.replaceAll(RegExp(r'\D'), '')}'));
  }

  Future<void> _stop(BuildContext context) async {
    final yes = await onbConfirm(
      context,
      title: 'Stop this request?',
      message: 'This house is removed from your list. Anything $_first sends later still reaches your properties.',
      yes: 'Stop request',
      danger: true,
    );
    if (!yes || !context.mounted) return;
    await PropertyOnboardingStore.instance.remove(item.id);
    if (context.mounted) _back(context);
  }

  @override
  Widget build(BuildContext context) {
    final h = house;
    final got = h != null;
    return OnbPage(
      title: got ? 'Owner added the house' : 'Waiting for $_first',
      onBack: () => _back(context),
      footer: [
        if (got)
          PrimaryButton(
            label: store.needsReview(h) ? 'Check and share' : 'Share',
            icon: Icons.chevron_right,
            onPressed: () => showTk2Share(context, store, h),
          )
        else ...[
          PrimaryButton(label: 'Remind $_first', icon: Icons.send_outlined, onPressed: () => _remind(context)),
          if (item.channel != 'email') ...[
            const SizedBox(height: 6),
            TextButton(onPressed: _call, child: Text('Call $_first')),
          ],
        ],
      ],
      children: [
        OnbCard(
          color: AppColors.surfaceMuted,
          child: OnbRow(
            icon: Icons.home_outlined,
            title: got ? h.publicTitle : item.houseName,
            subtitle: item.hasManyOwners ? 'Owners · ${item.ownersFull}' : 'Owner · ${item.ownerName}',
            chevron: false,
          ),
        ),
        const SizedBox(height: 16),
        if (got)
          OnbBanner(store.needsReview(h) ? 'The owner sent the house. Check the details, add anything missing, then share it.' : 'You checked this house. Share it with tenants any time.', kind: 'ok', icon: Icons.check_circle_outline)
        else if (store.sync == null)
          OnbBanner('Link sent ${_ago(item.lastAskedAt)}. In this test build the house reaches you when $_first sends it on WhatsApp.', kind: 'wait', icon: Icons.schedule)
        else
          OnbBanner('Link sent ${_ago(item.lastAskedAt)}. The house shows up here as soon as $_first adds it.', kind: 'wait', icon: Icons.schedule, loading: true),
        const SizedBox(height: 14),
        const Padding(
          padding: EdgeInsets.only(left: 4, bottom: 8),
          child: Text('What the owner adds', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading)),
        ),
        OnbCard(child: Column(children: _sections())),
        if (got && store.sync != null) _EarlyPapers(store: store, listingId: h.id),
        const SizedBox(height: 14),
        const OnbBanner(
          'Aadhaar, bank details and any old rent agreement are asked later, only when a tenant blocks the house and the rent agreement is made.',
          kind: 'info',
          icon: Icons.description_outlined,
        ),
        if (!got) ...[
          const SizedBox(height: 8),
          Center(
            child: TextButton(
              onPressed: () => _stop(context),
              child: const Text('Stop this request', style: TextStyle(color: AppColors.error, fontSize: 16)),
            ),
          ),
        ],
      ],
    );
  }
}

/// Papers the owner already sent from the sign-up link. Nothing when there are none.
class _EarlyPapers extends StatefulWidget {
  const _EarlyPapers({required this.store, required this.listingId});
  final Tk2Store store;
  final String listingId;

  @override
  State<_EarlyPapers> createState() => _EarlyPapersState();
}

class _EarlyPapersState extends State<_EarlyPapers> {
  late final papers = widget.store.sync!.ownerPapers(widget.listingId);

  @override
  Widget build(BuildContext context) => FutureBuilder<Map<String, String>>(
    future: papers,
    builder: (context, found) {
      final rows = found.data ?? const <String, String>{};
      if (rows.isEmpty) return const SizedBox.shrink();
      return Padding(
        padding: const EdgeInsets.only(top: 14),
        child: Tk2ConfidentialPanel(
          children: [
            for (final e in rows.entries)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: OnbRow(
                  icon: Icons.description_outlined,
                  title: e.key,
                  subtitle: 'Tap to save',
                  tone: 'ok',
                  onTap: () => saveTk2PrivateFile(context, e.value),
                ),
              ),
          ],
        ),
      );
    },
  );
}
