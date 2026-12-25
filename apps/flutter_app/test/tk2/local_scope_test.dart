import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/core/startup/tk2_local_scope.dart';
import 'package:trustkeyper/src/tk2/tk2_assistant.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tkweb/tkweb_session.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test(
    'staging keeps its keys, other projects and offline links are isolated',
    () {
      for (final name in [
        'tk2_store_v1',
        'tkweb_session_v1',
        'tk2_call_queue',
        'tk2_visit_checkout_user_listing',
        'finance.request.user.invoice',
      ]) {
        expect(tk2LocalKey(name, project: 'trustkeyper-app-staging'), name);
        expect({
          name,
          tk2LocalKey(name, project: null),
          tk2LocalKey(name, project: 'trustkeyper'),
          tk2LocalKey(name, project: 'demo-a'),
          tk2LocalKey(name, project: 'demo-b'),
        }, hasLength(5));
      }
      expect(() => tk2LocalKey('key', project: 'other'), throwsStateError);
    },
  );

  test(
    'opening and saving a demo cannot read or overwrite cloud records',
    () async {
      final staging = {
        'tk2_store_v1': jsonEncode({'brokerName': 'Staging broker'}),
        'tkweb_session_v1': jsonEncode({
          'name': 'Staging tenant',
          'uid': 'user',
        }),
        'tk2_call_queue': jsonEncode([
          {'tenant': 'Staging tenant'},
        ]),
      };
      SharedPreferences.setMockInitialValues(staging);
      final store = Tk2Store.forTest();
      await store.load();
      await TkwSession.instance.load();
      expect(store.brokerName, isEmpty);
      expect(TkwSession.instance.name, isEmpty);
      expect(await Tk2CallQueue.all(), isEmpty);
      await store.setBroker('Demo', '');
      await TkwSession.instance.save();
      await Tk2CallQueue.add(
        file: 'sample',
        transcript: '',
        tenantName: 'Demo',
      );
      final prefs = await SharedPreferences.getInstance();
      for (final entry in staging.entries) {
        expect(prefs.getString(entry.key), entry.value);
        expect(prefs.containsKey('demo.${entry.key}'), isTrue);
      }
    },
  );
}
