import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'firebase_options.dart';
import 'src/core/startup/web_firebase_startup.dart';
import 'src/core/theme/app_theme.dart';
import 'src/features/payments/presentation/live_visit_screen.dart';
import 'src/features/payments/data/visit_site.dart';
import 'src/features/auth/data/recipient_web_persistence.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter_web_plugins/url_strategy.dart';

import 'src/features/broker/presentation/broker_property_screen.dart';
import 'src/tk2/tk2_cloud.dart';
import 'src/tk2/tk2_link.dart';
import 'src/tk2/tk2_places.dart';
import 'src/tk2/tk2_store.dart';
import 'src/tk2/tk2_sync.dart';
import 'src/tkweb/tkweb_admin.dart' deferred as admin;
import 'src/tkweb/tkweb_app.dart';
import 'src/tkweb/tkweb_session.dart';

/// TrustKeyper web app for tenants and house owners (opened from WhatsApp links).
/// Build: scripts/tk2-build.sh web (demo) or scripts/tk2-build.sh web staging (backend on).
Future<void> main() async {
  // Read the link (#p-… or #owner-…) before Flutter could touch the address bar,
  // then switch URL handling off: the app moves between screens on its own.
  // Short property links (/p/ID) stand for the server link #l-ID.
  final fragment = Uri.base.fragment.isEmpty ? tk2ShortPathFragment(Uri.base.path) ?? '' : Uri.base.fragment;
  TkwSession.instance.openedLink = tk2ShareMark(Uri.base);
  setUrlStrategy(null);
  WidgetsFlutterBinding.ensureInitialized();
  if (const bool.fromEnvironment('TK2_LIVE_VISITS')) {
    const host = String.fromEnvironment('TK2_LIVE_VISIT_HOST');
    if (!validVisitSite(Uri.base, host) ||
        DefaultFirebaseOptions.web.projectId != 'trustkeyper' ||
        const String.fromEnvironment('TK2_EMULATOR_HOST').isNotEmpty ||
        const String.fromEnvironment('TK2_FIREBASE_PROJECT_ID').isNotEmpty) {
      throw StateError('Check the production visit host and Firebase project.');
    }
    await prepareWebFirebase();
    // A named app keeps tenant sign-in separate from the admin portal on
    // the same origin. The old site retains its existing session for recovery.
    final app = await Firebase.initializeApp(
      name: host == visitHost ? visitAppName : null,
      options: DefaultFirebaseOptions.web,
    );
    if (host == visitHost) {
      await configureRecipientWebPersistence(FirebaseAuth.instanceFor(app: app));
    }
    if (host == visitHost && !Uri.base.queryParameters.containsKey('listing') &&
        (fragment == 'my-visits' || RegExp(r'^(l|i|t|u|d)-[a-zA-Z0-9]+(?:-|$)').hasMatch(fragment))) {
      Tk2Cloud.useProduction(app);
      return _openPropertyApp(fragment);
    }
    runApp(MaterialApp(
      title: 'TrustKeyper',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: LiveVisitScreen(listingId: Uri.base.queryParameters['listing'] ?? ''),
    ));
    return;
  }
  // Backend on only when built with tk2_cloud.json (docs/TRUSTKEEPER2-BACKEND.md).
  // Links made by a demo phone (#owner-…, #p-…, #deal-…) carry their own data:
  // they open in demo mode even on the backend site, so they never show "gone".
  if (!tkwPayloadLink(fragment)) await Tk2Cloud.start();
  // The office opens #admin. Tenants and owners never download that part.
  if (fragment == 'admin' && Tk2Cloud.on) {
    await admin.loadLibrary();
    return runApp(admin.TkwAdminApp());
  }
  await _openPropertyApp(fragment);
}

Future<void> _openPropertyApp(String fragment) async {
  if (Tk2Cloud.on) Tk2Store.instance.sync = Tk2Sync(Tk2Store.instance);
  await Tk2Store.instance.load();
  await TkwSession.instance.load();
  // Still logged in from last time: follow own visits again.
  if (Tk2Cloud.uid != null && TkwSession.instance.signedIn) Tk2Store.instance.sync?.startTenant();
  // Owner adding a house: area and society suggestions as in the broker app.
  BrokerPropertyScreen.placeSuggestions = (typed, kind, city) => tk2PropertyPlaceSuggestions(typed, kind, city, Tk2Store.instance);
  final start = await TkwStart.fromFragment(fragment);
  runApp(TkWebApp(start: start));
}
