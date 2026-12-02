import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'src/tk2/tk2_app.dart';
import 'src/tk2/tk2_cloud.dart';
import 'src/tk2/tk2_store.dart';
import 'src/tk2/tk2_sync.dart';

/// TrustKeeper 2 – broker app (properties, one-tap share, paid visits).
/// Demo build: data stays on the phone. Built with tk2_cloud.json the backend
/// is on (docs/TRUSTKEEPER2-BACKEND.md).
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Android draws the app under the status and navigation bars. The screens are
  // white, so ask for dark status-bar icons (as on iPhone) and a white
  // navigation bar with dark buttons.
  if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
    SystemChrome.setSystemUIOverlayStyle(
      const SystemUiOverlayStyle(
        statusBarColor: Colors.transparent,
        statusBarIconBrightness: Brightness.dark,
        systemNavigationBarColor: Colors.white,
        systemNavigationBarIconBrightness: Brightness.dark,
      ),
    );
  }
  await Tk2Cloud.start();
  if (Tk2Cloud.on) Tk2Store.instance.sync = Tk2Sync(Tk2Store.instance);
  runApp(const TrustKeeper2App());
}
