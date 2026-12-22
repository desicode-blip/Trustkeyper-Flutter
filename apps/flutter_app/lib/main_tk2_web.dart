import 'package:flutter/material.dart';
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
  // Backend on only when built with tk2_cloud.json (docs/TRUSTKEEPER2-BACKEND.md).
  // Links made by a demo phone (#owner-…, #p-…, #deal-…) carry their own data:
  // they open in demo mode even on the backend site, so they never show "gone".
  if (!tkwPayloadLink(fragment)) await Tk2Cloud.start();
  // The office opens #admin. Tenants and owners never download that part.
  if (fragment == 'admin' && Tk2Cloud.on) {
    await admin.loadLibrary();
    return runApp(admin.TkwAdminApp());
  }
  if (Tk2Cloud.on) Tk2Store.instance.sync = Tk2Sync(Tk2Store.instance);
  await Tk2Store.instance.load();
  await TkwSession.instance.load();
  // Still logged in from last time: follow own visits again.
  if (Tk2Cloud.uid != null && TkwSession.instance.signedIn) Tk2Store.instance.sync?.startTenant();
  // Owner adding a house: area and society suggestions as in the broker app.
  BrokerPropertyScreen.placeSuggestions = (typed, kind) => tk2PropertyPlaceSuggestions(typed, kind, Tk2Store.instance);
  final start = await TkwStart.fromFragment(fragment);
  runApp(TkWebApp(start: start));
}
