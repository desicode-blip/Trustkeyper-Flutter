import 'dart:convert';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/theme/app_colors.dart';
import '../core/theme/app_theme.dart';
import '../features/auth/presentation/approved_auth_widgets.dart';
import '../features/direct_rent/data/direct_rent.dart';
import '../features/direct_rent/presentation/rent_screen.dart';
import '../features/payments/presentation/finance_screen.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../tk2/tk2_cloud.dart';
import '../tk2/tk2_deal.dart';
import '../tk2/tk2_deal_page.dart';
import '../tk2/tk2_link.dart';
import '../tk2/tk2_store.dart';
import 'tkweb_deal.dart';
import 'tkweb_forms.dart';
import 'tkweb_owner.dart';
import 'tkweb_auth.dart';
import 'tkweb_keyboard.dart';
import 'tkweb_session.dart';
import 'tkweb_tenant.dart';
import 'tkweb_tenant_form.dart';
import '../core/widgets/tap_away_keyboard.dart';

/// Links a demo phone makes: the data rides in the link itself.
bool tkwPayloadLink(String fragment) => ['owner', 'p-', 'deal-', 'photos-', 'tenant-'].any(fragment.startsWith);

/// What the WhatsApp link opened: a property (#p-…), an owner invite (#owner-…), or nothing.
sealed class TkwStart {
  const TkwStart();

  /// Reads the link once at start. The page never writes the address bar.
  static Future<TkwStart> fromFragment(String fragment) async {
    try {
      if (fragment == 'my-visits' && Tk2Cloud.on) return const TkwOpenVisits();
      if (fragment == 'payments' && Tk2Cloud.on) return const TkwOpenFinance();
      if (fragment == 'rent' && Tk2Cloud.on && FirebaseRentGateway.available) return const TkwOpenRent();
      // Backend links: #l-<listing id> (tenant), #i-<invite id> (owner).
      final sync = Tk2Store.instance.sync;
      // Either may end with "-<packed name and number>" of the person it was sent to.
      final server = RegExp(r'^([li])-([A-Za-z0-9]+)(?:-([a-z2-7]+))?$').firstMatch(fragment);
      if (sync != null && server != null && server.group(3) != null) {
        TkwSession.instance.hintFrom(tk2Unpack(server.group(3)!));
      }
      if (sync != null && fragment.startsWith('l-')) {
        if (server == null) return const TkwOpenHome(gone: true);
        final listing = await sync.openListing(server.group(2)!);
        if (listing == null) return const TkwOpenHome(gone: true);
        await Tk2Store.instance.putListing(listing);
        return TkwOpenProperty(listing.id);
      }
      if (sync != null && fragment.startsWith('i-')) {
        final id = server?.group(2) ?? '';
        return RegExp(r'^[A-Za-z0-9]{20}$').hasMatch(id) ? TkwOpenOwner('', '', inviteId: id, papersOnly: server?.group(3) != null && tk2Unpack(server!.group(3)!)['ak'] == 'papers') : const TkwOpenHome(gone: true);
      }
      // Deal links from the broker's reminders: #d-ID (backend), #deal-… (demo).
      if (sync != null && fragment.startsWith('d-')) {
        final id = fragment.substring(2);
        final d = !TkwSession.instance.signedIn ? null : await sync.openDeal(id).catchError((Object _) => null);
        return TkwOpenDeal(id, d == null ? null : sync.roleIn(d), signedIn: d != null);
      }
      // Tenant form of a broker on the server: #t-<link id>-<packed name, number, broker>.
      final form = RegExp(r'^t-([A-Za-z0-9]{20})(?:-([a-z2-7]+))?$').firstMatch(fragment);
      if (sync != null && fragment.startsWith('t-')) {
        if (form == null) return const TkwOpenHome(gone: true);
        final j = form.group(2) == null ? const <String, dynamic>{} : tk2Unpack(form.group(2)!);
        TkwSession.instance.hintFrom(j);
        final link = await sync.openTenantLink(form.group(1)!).catchError((Object _) => null);
        final broker = link?['brokerName'] as String? ?? j['bn'] as String? ?? '';
        Tk2Store.instance.brokerName = broker;
        Tk2Store.instance.brokerPhone = link?['brokerPhone'] as String? ?? j['bp'] as String? ?? '';
        // The number the broker typed is the one on the link (locked on the form).
        if (link?['phone'] is String) TkwSession.instance.hintContact = link!['phone'] as String;
        return TkwOpenTenantForm(broker, link?['name'] as String? ?? j['n'] as String? ?? '', linkId: form.group(1), state: link == null ? 'gone' : link['status'] as String? ?? 'gone');
      }
      // Photo link of a broker on the server: #u-<drop id>-<packed title, broker>.
      final drop = RegExp(r'^u-([A-Za-z0-9]{20})-([a-z2-7]+)$').firstMatch(fragment);
      if (sync != null && drop != null) {
        final j = tk2Unpack(drop.group(2)!);
        Tk2Store.instance.brokerName = j['bn'] as String? ?? '';
        Tk2Store.instance.brokerPhone = j['bp'] as String? ?? '';
        return TkwOpenPhotos(j['t'] as String? ?? '', j['bn'] as String? ?? '', dropId: drop.group(1));
      }
      // Payload links belong to the local demo. Cloud builds only accept ids.
      if (sync != null) return TkwOpenHome(gone: fragment.isNotEmpty);
      if (fragment.startsWith('deal-')) {
        final j = tk2Unpack(fragment.substring(5));
        final role = j['r'] == 'owner' ? DealRole.owner : DealRole.tenant;
        final store = Tk2Store.instance;
        final d = Tk2Deal.fromJson(Map<String, dynamic>.from(j['d'] as Map));
        // This person's own part on this device is newer than the link's copy.
        final mine = store.deal(d.id)?.part(role);
        if (mine != null && mine.isNotEmpty) {
          d.part(role)
            ..clear()
            ..addAll(mine);
        }
        if (j['l'] is Map && store.listing(d.listingId) == null) await store.putListing(tk2ListingFromPublic(Map<String, dynamic>.from(j['l'] as Map)));
        await store.putDeal(d);
        TkwSession.instance.roles[d.id] = Tk2Deal.who(role);
        await TkwSession.instance.save();
        store.brokerName = d.brokerName;
        store.brokerPhone = d.brokerPhone;
        // The deal knows who this side is: fill their login with it.
        TkwSession.instance
          ..hintName = role == DealRole.owner ? d.ownerName : d.tenantName
          ..hintContact = role == DealRole.owner ? d.ownerPhone : d.tenantPhone;
        return TkwOpenDeal(d.id, role, signedIn: TkwSession.instance.signedIn);
      }
      if (fragment.startsWith('p-')) {
        final j = tk2Unpack(fragment.substring(2));
        final listing = tk2ListingFromPublic(j);
        await Tk2Store.instance.putListing(listing);
        TkwSession.instance.hintFrom(j);
        final broker = j['bn'] as String? ?? '';
        if (broker.isNotEmpty) Tk2Store.instance.brokerName = broker;
        Tk2Store.instance.brokerPhone = j['bp'] as String? ?? '';
        return TkwOpenProperty(listing.id);
      }
      // Photo upload link and the tenant's own form (broker's details ride along).
      if (fragment.startsWith('photos-') || fragment.startsWith('tenant-')) {
        final photos = fragment.startsWith('photos-');
        final j = tk2Unpack(fragment.substring(7));
        TkwSession.instance
          ..hintName = j['n'] as String? ?? ''
          ..hintFrom(j);
        Tk2Store.instance.brokerName = j['bn'] as String? ?? '';
        Tk2Store.instance.brokerPhone = j['bp'] as String? ?? '';
        return photos ? TkwOpenPhotos(j['t'] as String? ?? '', j['bn'] as String? ?? '') : TkwOpenTenantForm(j['bn'] as String? ?? '', j['n'] as String? ?? '');
      }
      if (fragment.startsWith('owner')) {
        final j = fragment.length > 6 ? jsonDecode(tk2Base32Decode(fragment.substring(6))) as Map<String, dynamic> : const <String, dynamic>{};
        TkwSession.instance.hintFrom(j);
        // Newer links also carry the broker's number, so the owner can send the details back.
        Tk2Store.instance.brokerName = j['bn'] as String? ?? '';
        Tk2Store.instance.brokerPhone = j['bp'] as String? ?? '';
        return TkwOpenOwner(j['bn'] as String? ?? '', j['h'] as String? ?? '');
      }
      if (fragment == 'sample') {
        _sampleBroker();
        return const TkwOpenProperty('sample');
      }
    } catch (_) {
      // A broken link falls back to the start page.
    }
    return const TkwOpenHome();
  }
}

class TkwOpenVisits extends TkwStart {
  const TkwOpenVisits();
}

class TkwOpenProperty extends TkwStart {
  const TkwOpenProperty(this.listingId);
  final String listingId;
}

class TkwOpenOwner extends TkwStart {
  const TkwOpenOwner(this.brokerName, this.houseName, {this.inviteId, this.papersOnly = false});

  /// The link asks only for papers, for a house the team already knows.
  final bool papersOnly;
  final String brokerName;
  final String houseName;
  final String? inviteId;
}

class TkwOpenDeal extends TkwStart {
  const TkwOpenDeal(this.dealId, this.role, {required this.signedIn});
  final String dealId;
  final DealRole? role;
  final bool signedIn;
}

class TkwOpenPhotos extends TkwStart {
  const TkwOpenPhotos(this.title, this.brokerName, {this.dropId});
  final String title;
  final String brokerName;
  final String? dropId;
}

class TkwOpenTenantForm extends TkwStart {
  const TkwOpenTenantForm(this.brokerName, this.tenantName, {this.linkId, this.state = 'waiting'});
  final String brokerName;
  final String tenantName;
  final String? linkId;
  final String state;
}

class TkwOpenHome extends TkwStart {
  const TkwOpenHome({this.gone = false});

  /// The link's house or invite was removed.
  final bool gone;
}

class TkwOpenFinance extends TkwStart {
  const TkwOpenFinance();
}

class TkwOpenRent extends TkwStart {
  const TkwOpenRent();
}

/// Rent paid straight to the owner. Both sides sign in with their phone.
class TkwRentEntry extends StatelessWidget {
  const TkwRentEntry({super.key});
  @override
  Widget build(BuildContext context) => Tk2Cloud.hasPhoneSession ? const RentScreen() : TkwSignUp(
    allowEmail: false, subtitle: 'Use the phone number in your rent agreement.',
    onDone: () => Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => const RentScreen())),
  );
}

class TkwFinanceEntry extends StatelessWidget {
  const TkwFinanceEntry({super.key});
  @override
  Widget build(BuildContext context) => Tk2Cloud.uid != null ? const FinanceScreen() : TkwSignUp(
    allowEmail: false, subtitle: 'Verify your phone to open staging Test payments.',
    onDone: () => Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => const FinanceScreen())),
  );
}

/// Tenant and owner web app (opened from WhatsApp links). Same design system,
/// screens and slide transitions as the TrustKeyper apps.
class TkWebApp extends StatefulWidget {
  const TkWebApp({required this.start, super.key});
  final TkwStart start;

  @override
  State<TkWebApp> createState() => _TkWebAppState();
}

class _TkWebAppState extends State<TkWebApp> {
  late final router = GoRouter(
    routes: [GoRoute(path: '/', builder: (context, state) => _first(widget.start))],
  );

  static Widget _first(TkwStart start) => switch (start) {
    TkwOpenVisits() => const MyVisitsPage(),
    TkwOpenProperty(:final listingId) => TkwProperty(listingId: listingId),
    TkwOpenOwner(:final brokerName, :final houseName, :final inviteId, :final papersOnly) => TkwOwnerInvite(brokerName: brokerName, houseName: houseName, inviteId: inviteId, papersOnly: papersOnly),
    TkwOpenDeal(:final dealId, :final role, :final signedIn) =>
      signedIn && role != null ? TkwDeal(dealId: dealId, role: role) : TkwDealStart(dealId: dealId, role: role),
    TkwOpenPhotos(:final title, :final brokerName, :final dropId) => TkwPhotoUpload(title: title, brokerName: brokerName, dropId: dropId),
    TkwOpenTenantForm(:final brokerName, :final tenantName, :final linkId, :final state) =>
      TkwTenantForm(brokerName: brokerName, tenantName: tenantName, linkId: linkId, state: state),
    TkwOpenHome(:final gone) => TkwHome(gone: gone),
    TkwOpenFinance() => const TkwFinanceEntry(),
    TkwOpenRent() => const TkwRentEntry(),
  };

  @override
  Widget build(BuildContext context) {
    const slide = CupertinoPageTransitionsBuilder();
    return MaterialApp.router(
      title: 'TrustKeyper',
      debugShowCheckedModeBanner: false,
      // Same slide-in for every new screen, on every phone and computer.
      theme: AppTheme.light.copyWith(pageTransitionsTheme: PageTransitionsTheme(builders: {for (final p in TargetPlatform.values) p: slide})),
      routerConfig: router,
      builder: (context, child) => TkTapAwayKeyboard(child: TkwFrame(child: child ?? const SizedBox())),
    );
  }
}

/// Phone-width column. On a computer the app sits in the middle on a soft background.
class TkwFrame extends StatelessWidget {
  const TkwFrame({required this.child, super.key});
  final Widget child;

  static const maxWidth = 460.0;

  @override
  Widget build(BuildContext context) {
    tkwWatchKeyboard();
    // The keyboard height from the browser becomes the normal keyboard inset,
    // so every screen's footer button rises with the keyboard.
    return ValueListenableBuilder<double>(
      valueListenable: tkwKeyboard,
      builder: (context, keyboard, _) {
        final base = MediaQuery.of(context);
        final mq = keyboard > base.viewInsets.bottom ? base.copyWith(viewInsets: base.viewInsets.copyWith(bottom: keyboard)) : base;
        return MediaQuery(
          data: mq,
          child: Builder(builder: (context) => _framed(context, mq)),
        );
      },
    );
  }

  Widget _framed(BuildContext context, MediaQueryData mq) {
    if (mq.size.width <= maxWidth + 40) return child;
    final width = min(mq.size.width, maxWidth);
    return ColoredBox(
      color: const Color(0xFFEEF2F7),
      child: Center(
        child: Container(
          width: width,
          decoration: BoxDecoration(
            color: Colors.white,
            boxShadow: [BoxShadow(color: AppColors.heading.withValues(alpha: 0.08), blurRadius: 40, offset: const Offset(0, 12))],
          ),
          child: MediaQuery(
            data: mq.copyWith(size: Size(width, mq.size.height)),
            child: ClipRect(child: child),
          ),
        ),
      ),
    );
  }
}

/// Opened without a link: pick a sample journey (also the demo reset).
class TkwHome extends StatelessWidget {
  const TkwHome({this.gone = false, super.key});
  final bool gone;

  @override
  Widget build(BuildContext context) => ApprovedAuthScaffold(
    showBack: false,
    header: const ApprovedLoginHero(),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Welcome to TrustKeyper', style: Theme.of(context).textTheme.displaySmall),
        const SizedBox(height: 8),
        Text(
          gone ? 'This link is no longer active. Ask your property agent for a new one.' : 'Tenants and house owners open these pages from a WhatsApp link.',
          style: const TextStyle(fontSize: 16, height: 23 / 16, color: AppColors.muted),
        ),
        if (Tk2Cloud.on) const MyVisitsAction(),
        if (Tk2Cloud.hasPhoneSession) const RentEntry(),
        // Back on the plain address: this person's houses in progress.
        ListenableBuilder(
          listenable: Tk2Store.instance,
          builder: (context, _) {
            final mine = [
              for (final d in Tk2Store.instance.deals)
                if (TkwSession.instance.signedIn && TkwSession.instance.roleIn(d) != null && TkwSession.instance.roleIn(d) != DealRole.broker) d,
            ];
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (mine.isNotEmpty) const SizedBox(height: 18),
                for (final d in mine)
                  Tk2DealCard(
                    deal: d,
                    role: TkwSession.instance.roleIn(d)!,
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => TkwDeal(dealId: d.id, role: TkwSession.instance.roleIn(d)!),
                        settings: const RouteSettings(name: 'deal'),
                      ),
                    ),
                  ),
              ],
            );
          },
        ),
        // Live site: no demo journeys, just the note above.
        if (Tk2Cloud.on && !Tk2Cloud.live) OnbRow(icon: Icons.payments_outlined, title: 'Test payments & payouts',
          subtitle: 'Your assigned Test invoices and payout records',
          onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const TkwFinanceEntry()))),
        if (!Tk2Cloud.on) ..._demo(context),
      ],
    ),
  );

  List<Widget> _demo(BuildContext context) => [
        const SizedBox(height: 22),
        OnbRow(
          icon: Icons.home_outlined,
          title: 'See a property',
          subtitle: 'What a tenant sees from the property agent\'s link',
          onTap: () {
            _sampleBroker();
            Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const TkwProperty(listingId: 'sample')));
          },
        ),
        const SizedBox(height: 12),
        OnbRow(
          icon: Icons.add_home_outlined,
          title: 'Add a house as the owner',
          subtitle: 'What an owner sees from the property agent\'s invite',
          onTap: () => Navigator.of(context).push(
            MaterialPageRoute<void>(
              builder: (_) => const TkwOwnerInvite(brokerName: 'Suresh Kumar', houseName: ''),
            ),
          ),
        ),
        const SizedBox(height: 22),
        Center(
          child: TextButton(
            onPressed: () async {
              await TkwSession.instance.reset();
              if (context.mounted) {
                ScaffoldMessenger.of(context).showSnackBar(const SnackBar(behavior: SnackBarBehavior.floating, content: Text('Demo reset. Start again.')));
              }
            },
            child: const Text('Start the demo again'),
          ),
        ),
        const SizedBox(height: 8),
        const OnbBanner('Demo build: codes, payments and e-sign are tests. Nothing is sent or charged.', kind: 'wait', icon: Icons.science_outlined),
  ];
}

/// Demo broker for the example property (real links carry the broker's name and number).
void _sampleBroker() {
  final store = Tk2Store.instance;
  if (store.brokerName.isEmpty) store.brokerName = 'Suresh Kumar';
  if (store.brokerPhone.isEmpty) store.brokerPhone = '+91 98480 12345';
}
