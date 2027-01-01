import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';

import 'firebase_options.dart';
import 'src/core/startup/web_firebase_startup.dart';
import 'src/tkweb/tkweb_admin.dart';

/// The office portal on the live project. It has its own address, so the
/// website and the tenant pages never carry it. Build: docs/ADMIN-PORTAL.md.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (DefaultFirebaseOptions.web.projectId != 'trustkeyper' ||
      const String.fromEnvironment('TK2_EMULATOR_HOST').isNotEmpty ||
      const String.fromEnvironment('TK2_FIREBASE_PROJECT_ID').isNotEmpty) {
    throw StateError('The live admin portal needs the live Firebase project.');
  }
  await prepareWebFirebase();
  await Firebase.initializeApp(options: DefaultFirebaseOptions.web);
  runApp(const TkwAdminApp());
}
