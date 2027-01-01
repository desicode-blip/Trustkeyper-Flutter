import 'dart:async';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/theme/app_colors.dart';
import '../core/routing/app_router.dart';
import '../core/theme/app_theme.dart';
import '../core/widgets/approved_navigation.dart';
import '../core/widgets/primary_button.dart';
import '../features/direct_rent/presentation/rent_preview.dart';
import '../features/account/presentation/account_screens.dart';
import '../features/auth/presentation/approved_auth_widgets.dart';
import '../features/auth/presentation/auth_screens.dart';
import '../features/broker/data/broker_repository.dart';
import '../features/payments/presentation/finance_screen.dart';
import '../features/broker/presentation/approved_broker_home.dart';
import '../features/broker/presentation/broker_property_screen.dart';
import '../features/broker/presentation/broker_onboarding.dart';
import '../features/broker/presentation/onboarding_widgets.dart' show OnbCard, OnbOwnerMessages, OnbRow, onbDefaultVia;
import '../tkweb/tkweb_auth.dart';
import 'data/broker_records.dart';
import 'tk2_cloud.dart';
import 'production_broker.dart';
import '../features/broker/presentation/broker_access_gate.dart';
import '../features/account/data/account_gateway.dart';
import 'tk2_reminders.dart';
import 'tk2_customer.dart';
import 'tk2_deal.dart';
import 'tk2_deal_page.dart';
import 'tk2_account.dart';
import 'tk2_alert.dart';
import 'tk2_designs.dart';
import 'tk2_invite.dart';
import 'tk2_token.dart';
import 'tk2_language.dart';
import 'tk2_listing.dart';
import 'tk2_manage_screens.dart';
import 'tk2_money.dart';
import 'tk2_notes.dart';
import 'tk2_places.dart';
import 'tk2_owner_setup.dart';
import 'tk2_payout.dart';
import 'tk2_send.dart';
import 'tk2_store.dart';
import 'tk2_tenants.dart';
import 'tk2_today.dart';
import 'tk2_widgets.dart';
import 'tk2_plan.dart';
import 'tk2_plan_screens.dart';
import 'tk2_visits.dart';
import '../core/widgets/tap_away_keyboard.dart';

/// TrustKeeper 2: the main app's splash, welcome carousel, login look and
/// broker home, with a property list, one-tap share and paid visits.
class TrustKeeper2App extends StatefulWidget {
  const TrustKeeper2App({this.store, this.authenticatedWorkspace = false, super.key});
  final bool authenticatedWorkspace;
  final Tk2Store? store;

  @override
  State<TrustKeeper2App> createState() => _TrustKeeper2AppState();
}

class _TrustKeeper2AppState extends State<TrustKeeper2App> {
  late final Tk2Store store = widget.store ?? Tk2Store.instance;
  late final GoRouter router = buildTk2Router(store, authenticatedWorkspace: widget.authenticatedWorkspace);

  @override
  void dispose() {
    router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp.router(
    title: 'TrustKeyper',
    debugShowCheckedModeBanner: false,
    theme: AppTheme.light,
    routerConfig: router,
    // Tapping any empty part of any screen closes the keyboard. Buttons and
    // fields still get their taps first.
    builder: (context, child) => TkTapAwayKeyboard(child: child ?? const SizedBox()),
  );
}

/// Reminders to owners of houses being set up open WhatsApp, Messages or
/// email for real, the same way the link went last time.
void tk2WireOwnerMessages(Tk2Store store) {
  BrokerPropertyScreen.placeSuggestions = (typed, kind, city) => tk2PropertyPlaceSuggestions(typed, kind, city, store);
  OnbOwnerMessages.ready = tk2OwnerReady;
  OnbOwnerMessages.link = (item, owner) {
    final c = tk2OwnerContact(item, owner);
    return store.ownerLink(item.label, item.ownerNameAt(owner), c.email.isNotEmpty ? c.email : c.phone);
  };
  OnbOwnerMessages.send = (context, item, owner, text, {ask = false}) async {
    final c = tk2OwnerContact(item, owner);
    final current = onbDefaultVia(item, owner);
    final how = ask ? await tk2PickVia(context, title: 'Send to ${item.ownerFirstAt(owner)}', phone: c.phone, email: c.email, current: current) : current;
    if (how == null || !context.mounted) return null;
    final opened = await tk2OpenVia(context, how, phone: c.phone, email: c.email, text: tk2OwnerEmail(how, text), subject: 'Reminder: your house on TrustKeyper');
    if (!opened) throw StateError('Could not open ${tk2ViaName(how)}');
    return how;
  };
}

GoRouter buildTk2Router(Tk2Store store, {bool authenticatedWorkspace = false}) {
  tk2WireOwnerMessages(store);
  return _tk2Router(store, authenticatedWorkspace);
}

GoRouter _tk2Router(Tk2Store store, bool authenticated) => GoRouter(
  initialLocation: authenticated ? '/home' : null,
  overridePlatformDefaultLocation: authenticated,
  redirect: (_, state) => authenticated && const ['/', '/onboarding', '/login', '/language'].contains(state.uri.path) ? '/home' : null,
  routes: [
    GoRoute(
      path: '/',
      builder: (context, state) => SplashScreen(
        nextRoute: () async {
          await store.load();
          // Backend on: the login decides; the saved profile comes from Firestore.
          if (store.sync != null) {
            if (Tk2Cloud.uid == null) return '/onboarding';
            return await store.sync!.startBroker() ? '/home' : '/onboarding';
          }
          return store.hasName ? '/home' : '/onboarding';
        },
      ),
    ),
    GoRoute(
      path: '/onboarding',
      builder: (context, state) => OnboardingScreen(initialPage: int.tryParse(state.uri.queryParameters['page'] ?? '') ?? 0),
    ),
    // After the welcome screens: language first (English only for now).
    GoRoute(
      path: '/language',
      builder: (context, state) => Tk2LanguageScreen(store: store),
    ),
    GoRoute(
      path: '/login',
      redirect: (context, state) => store.language.isEmpty ? '/language' : null,
      builder: (context, state) =>
          Tk2Login(store: store, onBack: state.uri.queryParameters['from'] == 'onboarding' ? () => context.go('/onboarding?page=3') : null),
    ),
    GoRoute(
      path: '/home',
      builder: (context, state) => Tk2Shell(store: store),
    ),
    // Name first, then the main app's "Onboard property" choice. "Add manually" saves
    // into TrustKeeper 2 and then asks rent and details.
    GoRoute(path: '/add', redirect: (context, state) => '/broker/property/manual'),
    GoRoute(path: '/broker', redirect: (context, state) => '/home'),
    // Rent agreements are not in TrustKeeper 2 yet.
    GoRoute(path: '/broker/start', redirect: (context, state) => '/home'),
    ...brokerPropertyRoutes(
      manual: (context, state) => BrokerPropertyScreen(
        repository: Tk2PropertyRepository(store),
        showStepLabel: false,
        askThings: false,
        startNew: true,
        askHowToAdd: true,
        ownerLink: store.ownerLink,
        inviteOwner: showTk2OwnerInvite,
        doneLabel: 'Next: rent',
        onSelected: (property) => context.pushReplacement('/listing/${property.id}?new=1'),
      ),
      // Owner link sent: onboarding only (owner, property, rent, keys), no
      // documents, agreement or signing (those come with the rent agreement).
      setup: (context, state) => Tk2OwnerSetupScreen(store: store, id: state.pathParameters['id']!),
    ),
    GoRoute(
      path: '/edit/:id',
      builder: (context, state) => BrokerPropertyScreen(
        repository: Tk2PropertyRepository(store),
        initialProperty: store.listing(state.pathParameters['id']!)?.property,
        showStepLabel: false,
        askThings: false,
        doneLabel: 'Next: rent',
        // From "Customers see" › Edit: then only the customer-facing steps.
        onSelected: (property) => context.pushReplacement(
          state.uri.queryParameters['only'] == 'public' ? '/listing/${property.id}?only=public' : '/listing/${property.id}',
        ),
      ),
    ),
    GoRoute(
      path: '/listing/:id',
      builder: (context, state) => Tk2ListingForm(
        store: store,
        id: state.pathParameters['id']!,
        isNew: state.uri.queryParameters['new'] == '1',
        review: state.uri.queryParameters['review'] == '1',
        only: state.uri.queryParameters['only'],
      ),
    ),
    GoRoute(
      path: '/p/:id',
      builder: (context, state) => Tk2DesignDetail(store: store, id: state.pathParameters['id']!, design: state.uri.queryParameters['d'] ?? 'a'),
    ),
    GoRoute(
      path: '/customer/:id',
      builder: (context, state) => Tk2CustomerPage(store: store, id: state.pathParameters['id']!),
    ),
    GoRoute(
      path: '/customer/:id/book',
      builder: (context, state) => Tk2BookVisit(store: store, id: state.pathParameters['id']!),
    ),
    GoRoute(
      path: '/booked/:visitId',
      builder: (context, state) => Tk2Booked(store: store, visitId: state.pathParameters['visitId']!),
    ),
  ],
);

/// "Log in or sign up": phone number, then the 6-digit code. A known account
/// goes straight to Home with "Welcome back"; a new one is asked its name.
/// A new or different account starts on a clean phone (nothing left from
/// the last person).
class Tk2Login extends StatefulWidget {
  const Tk2Login({required this.store, this.onBack, super.key});
  final Tk2Store store;
  final VoidCallback? onBack;

  @override
  State<Tk2Login> createState() => _Tk2LoginState();
}

class _Tk2LoginState extends State<Tk2Login> {
  final name = TextEditingController();
  final phone = TextEditingController();
  String? nameError;
  String? phoneError;
  String dial = '+91';
  bool sending = false;

  /// Set once the code is right and the number is new: the name step.
  String? newNumber;

  @override
  void dispose() {
    name.dispose();
    phone.dispose();
    super.dispose();
  }

  Future<void> _continue() async {
    final digits = phone.text.replaceAll(RegExp(r'\D'), '');
    setState(
      () => phoneError = PhoneCountry.valid(dial, digits) ? null : (dial == '+91' ? 'Enter a valid 10-digit mobile number' : 'Enter a valid phone number'),
    );
    if (phoneError != null) return;
    final number = PhoneCountry.format(dial, digits);
    final e164 = '$dial$digits';
    final store = widget.store;
    final sync = store.sync;
    if (sync != null) {
      setState(() => sending = true);
      final failed = await Tk2Cloud.sendCode(number);
      if (!mounted) return;
      setState(() {
        sending = false;
        phoneError = failed;
      });
      if (failed != null) return;
    }
    // The code (in the demo build it is 123456). Android may verify on its own.
    bool verifiedPhone() => Tk2Cloud.auth.currentUser?.phoneNumber == e164;
    var verified = sync != null && verifiedPhone();
    if (!verified) {
      await Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (screen) => TkwOtp(
            destination: number,
            onVerified: () async {
              verified = true;
              Navigator.of(screen).pop();
            },
          ),
        ),
      );
    }
    if (!verified || !mounted) return;
    if (sync != null && !verifiedPhone()) {
      setState(() => phoneError = 'Verify this phone number to continue.');
      return;
    }
    setState(() => sending = true);
    final sameAsBefore = store.brokerPhone == number && store.hasName;
    // Someone else (or a new account) on this phone: start clean.
    if (!sameAsBefore) await store.forgetDevice();
    final returning = sync != null ? await sync.startBroker() : sameAsBefore;
    if (!mounted) return;
    setState(() => sending = false);
    if (returning) return _home('Welcome back, ${tk2FirstName(store.brokerName)}');
    setState(() => newNumber = number);
  }

  Future<void> _saveName() async {
    setState(() => nameError = name.text.trim().length < 2 ? 'Type your name' : null);
    if (nameError != null) return;
    setState(() => sending = true);
    await widget.store.setBroker(name.text, newNumber!);
    if (!mounted) return;
    _home('Welcome, ${tk2FirstName(name.text)}');
  }

  /// Home, with a short greeting that goes away by itself.
  void _home(String hello) {
    final messenger = ScaffoldMessenger.of(context);
    context.go('/home');
    messenger.showSnackBar(SnackBar(content: Text(hello), behavior: SnackBarBehavior.floating, duration: const Duration(seconds: 3)));
  }

  @override
  Widget build(BuildContext context) {
    final askName = newNumber != null;
    return PopScope(
      canPop: !askName,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop && askName) setState(() => newNumber = null);
      },
      child: ApprovedAuthScaffold(
        showBack: false,
        header: ApprovedLoginHero(onBack: askName ? () => setState(() => newNumber = null) : widget.onBack),
        bodyPadding: const EdgeInsets.fromLTRB(24, 18, 24, 16),
        footer: PrimaryButton(label: 'Continue', icon: Icons.chevron_right, loading: sending, onPressed: sending ? null : (askName ? _saveName : _continue)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: askName
              ? [
                  Text('What is your name?', style: Theme.of(context).textTheme.displaySmall),
                  const SizedBox(height: 6),
                  const Text(
                    'Tenants and owners see it on the links you send.',
                    style: TextStyle(fontSize: 15.5, height: 22 / 15.5, color: AppColors.muted),
                  ),
                  const SizedBox(height: 18),
                  TextField(
                    key: const ValueKey('name'),
                    controller: name,
                    autofocus: true,
                    textCapitalization: TextCapitalization.words,
                    textInputAction: TextInputAction.done,
                    onSubmitted: (_) => _saveName(),
                    onChanged: (_) => setState(() => nameError = null),
                    decoration: InputDecoration(labelText: 'Your name', prefixIcon: const Icon(Icons.person_outline), errorText: nameError),
                  ),
                ]
              : [
                  Text('Log in or sign up', style: Theme.of(context).textTheme.displaySmall),
                  const SizedBox(height: 6),
                  const Text(
                    'We send a 6-digit code to this number.',
                    style: TextStyle(fontSize: 15.5, height: 22 / 15.5, color: AppColors.muted),
                  ),
                  const SizedBox(height: 18),
                  ApprovedPhoneField(controller: phone, error: phoneError, dialCode: dial, onDialCodeChanged: (c) => setState(() => dial = c)),
                ],
        ),
      ),
    );
  }
}

/// "Aman" from "Aman Maheshwari".
String tk2FirstName(String name) {
  final parts = name.trim().split(RegExp(r'\s+'));
  return parts.first.isEmpty ? 'there' : parts.first;
}

/// Main app's floating bottom bar: Home · Visits · Payments · Profile.
class Tk2Shell extends StatefulWidget {
  const Tk2Shell({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2Shell> createState() => _Tk2ShellState();
}

class _Tk2ShellState extends State<Tk2Shell> {
  int tab = 0;
  late final AccountGateway account = Tk2Cloud.live ? Tk2LiveAccountGateway(widget.store) : Tk2AccountGateway(widget.store);

  @override
  void initState() {
    super.initState();
    widget.store.addListener(_newVisits);
    widget.store.addListener(_newOwnerHouses);
    final sync = widget.store.sync;
    if (sync != null && Tk2Cloud.hasBrokerSession) {
      final client = Tk2RemindersClient(widget.store, () {
        if (mounted) setState(() => tab = 3);
      });
      client.onPlanReminder = () {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: const Text('You have a reminder in Plan.'),
          action: SnackBarAction(label: 'Open', onPressed: client.openPlan),
        ));
      };
      void openUpdates() {
        if (!mounted) return;
        Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => Tk2Notifications(store: widget.store, openPayments: _openPayments)));
      }
      client.openNotifications = openUpdates;
      client.onVisitUpdate = (message) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text(message),
          action: SnackBarAction(label: 'Open', onPressed: openUpdates),
        ));
      };
      sync.reminders = client;
      unawaited(client.start());
    }
    // Booked while the app was closed: already here when Home opens.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _newVisits();
      _newOwnerHouses();
    });
  }

  @override
  void dispose() {
    widget.store.removeListener(_newVisits);
    widget.store.removeListener(_newOwnerHouses);
    unawaited(widget.store.sync?.reminders?.stop());
    super.dispose();
  }

  /// An owner filled in their house from the agent's link: ring, and show an
  /// alert over whatever is open.
  void _newOwnerHouses() {
    final store = widget.store;
    if (!mounted || store.newOwnerHouses.isEmpty) return;
    final homes = [for (final id in store.newOwnerHouses) ?store.listing(id)];
    store.newOwnerHouses.clear();
    if (homes.isEmpty || !store.notify.isOn(Tk2Notify.owners) || store.notesMuted.contains('houses')) return;
    tk2RingNewVisit();
    final l = homes.last;
    final who = l.ownerName.trim().isEmpty ? 'The owner' : l.ownerName.trim();
    // The store tells us while it is still updating; open the alert after that.
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      if (!mounted) return;
      final check = await showDialog<bool>(
        context: context,
        builder: (d) => AlertDialog(
          key: const ValueKey('owner-house-alert'),
          icon: const Icon(Icons.add_home_outlined, size: 36, color: AppColors.primary),
          title: const Text('Owner sent the house details', textAlign: TextAlign.center),
          content: Text('$who filled in ${l.publicTitle}.${homes.length > 1 ? ' ${homes.length - 1} more came in too.' : ''} Check it and share it with tenants.', textAlign: TextAlign.center),
          actions: [
            TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Later')),
            FilledButton(onPressed: () => Navigator.pop(d, true), child: const Text('Check and share')),
          ],
        ),
      );
      if (check == true && mounted) await showTk2Share(context, store, l);
    });
    WidgetsBinding.instance.scheduleFrame();
  }

  /// A customer booked: ring loudly and say who, when and where.
  void _newVisits() {
    final store = widget.store;
    if (!mounted || store.newVisits.isEmpty) return;
    final v = store.newVisits.last;
    final more = store.newVisits.length - 1;
    store.newVisits.clear();
    if (!store.notify.isOn(Tk2Notify.visits) || store.notesMuted.contains('visits')) return;
    tk2RingNewVisit();
    final at = DateTime.fromMillisecondsSinceEpoch(v.at);
    final who = v.customerName.isEmpty ? 'A customer' : v.customerName;
    final home = store.listing(v.listingId)?.publicTitle ?? '';
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          behavior: SnackBarBehavior.floating,
          duration: const Duration(seconds: 12),
          content: Text('New visit · $who · ${tk2DayLabel(at)}, ${tk2Time(at)}${home.isEmpty ? '' : ' · $home'}${more > 0 ? ' · and $more more' : ''}'),
          action: SnackBarAction(
            label: 'Open',
            onPressed: () {
              if (mounted) showTk2Visit(context, store, v);
            },
          ),
        ),
      );
  }

  /// Profile opens from the photo at the top of Home (not in the bottom bar).
  void _openProfile() => Navigator.of(context).push(
    MaterialPageRoute<void>(
      builder: (page) => ListenableBuilder(
        listenable: widget.store,
        builder: (page, _) {
          final store = widget.store;
          return Scaffold(
            appBar: AppBar(backgroundColor: Colors.white, surfaceTintColor: Colors.white),
            backgroundColor: Colors.white,
            // The main app's profile, as is: My details, Bank, Language, Help,
            // Log out and Delete account, backed by the phone's store.
            body: AccountProfilePanel(
              name: store.brokerName,
              phone: store.brokerPhone,
              email: store.account['email'] as String? ?? '',
              bankName: store.account['bankName'] as String? ?? '',
              bankLast4: store.account['bankAccountLast4'] as String? ?? '',
              role: 'broker',
              gateway: account,
              onLogout: !Tk2Cloud.live ? null : () async {
                await store.sync?.unregisterReminders();
                await account.logout();
              },
              logoutWarning: () {
                final backup = store.sync?.records;
                if (backup == null || backup.status.value == BrokerBackup.current) return null;
                return 'Backup is incomplete. Logging out now may erase unsynced tenants, properties or tasks. Stay signed in until backup finishes.';
              },
              header: Column(mainAxisSize: MainAxisSize.min, children: [
                if (!Tk2Cloud.live) Tk2MoneyCards(store: store),
                if (store.sync?.records case final records?)
                  ValueListenableBuilder<BrokerBackup>(
                    valueListenable: records.status,
                    builder: (context, state, _) => ListTile(
                      leading: Icon(state == BrokerBackup.current
                          ? Icons.cloud_done_outlined
                          : Icons.cloud_sync_outlined),
                      title: const Text('Tenant, property and task backup'),
                      subtitle: Text(switch (state) {
                        BrokerBackup.current => 'Synced to your account',
                        BrokerBackup.connecting => 'Checking cloud records. Keep this app installed.',
                        BrokerBackup.saving => 'Saved here. Waiting for cloud backup.',
                        BrokerBackup.retry => 'Backup incomplete. Connect to the internet and tap to retry.',
                      }),
                      onTap: state == BrokerBackup.retry || state == BrokerBackup.connecting
                          ? records.start
                          : null,
                    ),
                  ),
              ]),
              bankSubtitle: Tk2Cloud.live ? 'Where your visit money comes' : Tk2Payout.of(store.account).summary,
              onBank: Tk2Cloud.live ? () => openBrokerBank(page) : () => Navigator.of(page).push(MaterialPageRoute<void>(builder: (_) => Tk2PayoutScreen(store: store))),
              extraRows: [
                if (Tk2Cloud.on && !Tk2Cloud.live) (
                  icon: 'money',
                  title: 'Test payments & payouts',
                  subtitle: 'Invoices, held transfers and refunds · no real money',
                  onTap: () => Navigator.of(page).push(MaterialPageRoute<void>(builder: (_) => const FinanceScreen())),
                ),
                (
                  icon: 'bell',
                  title: 'Reminders',
                  subtitle: Tk2RemindersScreen.summary(store.reminders),
                  onTap: () => Navigator.of(page).push(MaterialPageRoute<void>(builder: (_) => Tk2RemindersScreen(store: store))),
                ),
                (
                  icon: 'bell',
                  title: 'Notifications',
                  subtitle: Tk2NotifyScreen.summary(store.notify),
                  onTap: () => Navigator.of(page).push(MaterialPageRoute<void>(builder: (_) => Tk2NotifyScreen(store: store))),
                ),
                (
                  icon: 'money',
                  title: 'Token amount',
                  subtitle: '${Tk2Store.money(store.defaultToken)} · filled in for new properties',
                  onTap: () => Navigator.of(page).push(
                    MaterialPageRoute<void>(
                      builder: (screen) => Tk2TokenScreen(store: store, onDone: () => Navigator.of(screen).pop()),
                    ),
                  ),
                ),
              ],
              onSignedOut: () {
                if (!Tk2Cloud.live && context.mounted) context.go('/onboarding');
              },
            ),
          );
        },
      ),
    ),
  );

  void _openPayments() {
    if (mounted) setState(() => tab = 4);
  }

  /// Share a property: the Properties tab, or Add property when there is none.
  void _share() {
    if (widget.store.listings.isEmpty) {
      context.push('/add');
    } else {
      setState(() => tab = 1);
    }
  }

  @override
  Widget build(BuildContext context) {
    final store = widget.store;
    return ListenableBuilder(
      listenable: store,
      builder: (context, _) {
        final profile = BrokerProfile(displayName: store.brokerName, email: '', phone: store.brokerPhone, approvalStatus: 'approved');
        final pages = [
          Tk2Home(store: store, profile: profile, onOpenProfile: _openProfile, onShare: _share, openPayments: _openPayments),
          Tk2PropertiesTab(store: store),
          Tk2TenantsTab(store: store),
          Tk2PlanTab(store: store),
          if (BrokerAccess.of(context) != null) const ProductionPayments() else Tk2Payments(store: store),
        ];
        return Scaffold(
          body: SafeArea(
            child: IndexedStack(index: tab, children: pages),
          ),
          bottomNavigationBar: ApprovedBrokerNavigation(
            selectedIndex: tab,
            labels: const ['Home', 'Properties', 'Tenants', 'Plan', 'Payments'],
            icons: const ['home', 'properties', 'tenants', 'visits', 'payments'],
            onSelected: (i) => setState(() => tab = i),
          ),
        );
      },
    );
  }
}

/// Home: Today's work is the one main block; the agent's properties come
/// second, with a small "+ Add".
class Tk2Home extends StatefulWidget {
  const Tk2Home({required this.store, required this.profile, required this.onOpenProfile, required this.onShare, this.openPayments, super.key});
  final VoidCallback? openPayments;
  final Tk2Store store;
  final BrokerProfile profile;
  final VoidCallback onOpenProfile;
  final VoidCallback onShare;

  @override
  State<Tk2Home> createState() => _Tk2HomeState();
}

class _Tk2HomeState extends State<Tk2Home> {
  @override
  void initState() {
    super.initState();
    widget.store.addListener(_sampleNotice);
  }

  @override
  void dispose() {
    widget.store.removeListener(_sampleNotice);
    super.dispose();
  }

  void _sampleNotice() {
    final store = widget.store;
    if (!mounted || !store.sampleJustRemoved || store.listings.isEmpty || store.listings.first.rent == 0) return;
    store.clearSampleNotice();
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Your first property is in. We removed the example.')));
  }

  @override
  Widget build(BuildContext context) {
    final store = widget.store;
    final unread = tk2UnreadNotes(store, DateTime.now());
    return ApprovedBrokerHome(
      profile: widget.profile,
      approvalPending: false,
      onOpenProfile: widget.onOpenProfile,
      showBankPrompt: false,
      trailing: Badge(
        isLabelVisible: unread > 0,
        label: Text(unread > 99 ? '99+' : '$unread'),
        child: IconButton(
          tooltip: 'Notifications',
          onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => Tk2Notifications(store: store, openPayments: widget.openPayments))),
          icon: const Icon(Icons.notifications_none, color: AppColors.heading),
        ),
      ),
      // Unfinished houses and deal steps are rows inside Today's work.
      actions: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const OnboardingBanner(),
          if (rentPreviewOn) ...[
            OnbCard(
              child: OnbRow(
                icon: Icons.currency_rupee,
                title: 'Try rent payment',
                subtitle: 'Practice copy: tenant pays the owner by UPI',
                onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const RentPreviewScreen())),
              ),
            ),
            const SizedBox(height: 16),
          ],
          Tk2TodayWork(store: store),
        ],
      ),
      below: [
        const SizedBox(height: 28),
        Tk2PropertiesHeading(store: store),
        Tk2PropertyList(store: store),
      ],
    );
  }
}

/// "Your properties" with a small "+ Add" (Home and the Properties tab).
class Tk2PropertiesHeading extends StatelessWidget {
  const Tk2PropertiesHeading({required this.store, super.key});
  final Tk2Store store;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Row(
        children: [
          Expanded(
            child: Text(
              store.listings.isEmpty ? 'Example property' : 'Your properties · ${store.listings.length}',
              style: const TextStyle(fontSize: 18, height: 24 / 18, fontWeight: FontWeight.w600, color: AppColors.heading),
            ),
          ),
          TextButton.icon(onPressed: () => context.push('/add'), icon: const Icon(Icons.add, size: 20), label: const Text('Add')),
        ],
      ),
      if (store.listings.isEmpty)
        const Text(
          'Add your first property and this example goes away.',
          style: TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted),
        ),
    ],
  );
}

/// Bottom bar tab: "All properties" (houses moving in, then every property)
/// or "My Properties" (houses the owner signed us to manage).
class Tk2PropertiesTab extends StatefulWidget {
  const Tk2PropertiesTab({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2PropertiesTab> createState() => _Tk2PropertiesTabState();
}

class _Tk2PropertiesTabState extends State<Tk2PropertiesTab> {
  bool mine = false;

  @override
  Widget build(BuildContext context) {
    final store = widget.store;
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
      children: [
        Row(
          children: [
            // Shrinks on a small phone with large letters instead of breaking the word.
            const Expanded(
              child: FittedBox(fit: BoxFit.scaleDown, alignment: Alignment.centerLeft, child: Tk2Title('Properties')),
            ),
            const SizedBox(width: 12),
            FilledButton.icon(
              onPressed: () => mine ? openTk2ManagedForm(context, store) : context.push('/add'),
              icon: const Icon(Icons.add),
              label: Text(mine ? 'Add house' : 'Add property'),
            ),
          ],
        ),
        const SizedBox(height: 16),
        SegmentedButton<bool>(
          key: const ValueKey('properties-segments'),
          showSelectedIcon: false,
          // The same blue as the selected tab in the bottom bar.
          style: SegmentedButton.styleFrom(
            side: const BorderSide(color: AppColors.border),
            foregroundColor: AppColors.muted,
            selectedForegroundColor: AppColors.primaryDark,
            selectedBackgroundColor: AppColors.primarySoft,
          ),
          segments: [
            const ButtonSegment(value: false, label: Text('All properties')),
            ButtonSegment(value: true, label: Text(store.managed.isEmpty ? 'My Properties' : 'My Properties · ${store.managed.length}')),
          ],
          selected: {mine},
          onSelectionChanged: (v) => setState(() => mine = v.first),
        ),
        if (mine) ...[const SizedBox(height: 20), Tk2MyProperties(store: store)] else ...[
          // Finalised houses: token paid (or asked for) → documents → agreement → keys.
          if (store.deals.isNotEmpty) ...[
            const SizedBox(height: 24),
            const Text(
              'Moving in',
              style: TextStyle(fontSize: 18, height: 24 / 18, fontWeight: FontWeight.w600, color: AppColors.heading),
            ),
            const SizedBox(height: 10),
            for (final d in store.deals.where((d) => d.ended == null || d == store.deals.first).take(5))
              Tk2DealCard(
                deal: d,
                role: DealRole.broker,
                onTap: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => Tk2DealPage(store: store, dealId: d.id, role: DealRole.broker),
                  ),
                ),
              ),
          ],
          const SizedBox(height: 24),
          if (store.listings.isEmpty)
            const Text(
              'Add your first property and this example goes away.',
              style: TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted),
            ),
          Tk2PropertyList(store: store),
        ],
      ],
    );
  }
}
