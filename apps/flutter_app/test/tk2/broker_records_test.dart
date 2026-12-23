import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/data/broker_records.dart';
import 'package:trustkeyper/src/tk2/tk2_manage.dart';
import 'package:trustkeyper/src/tk2/tk2_plan.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_tenant.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const phone = '+12025550123';
  const card = Tk2Tenant(id: 't1', name: 'Fixture', phone: '000');
  const home = Tk2Managed(id: 'm1', title: 'Sample');
  const task = Tk2PlanTask(id: 'pt1', day: '2026-12-24', title: 'Check');
  setUp(() => SharedPreferences.setMockInitialValues({}));

  Future<Tk2Store> legacy() async {
    final store = Tk2Store.forTest();
    await store.load();
    await store.setBroker('Sample', phone);
    await store.saveTenant(card);
    await store.savePlanTask(task);
    await store.saveManaged(home);
    return store;
  }

  test(
    'upgrade keeps the matching phone and splits rows from new profile writes',
    () async {
      final store = await legacy();
      await store.bindRecords('one', phone);
      expect(store.tenants.single.name, 'Fixture');
      expect(store.recordRows('tasks')['pt1']?['title'], 'Check');
      expect(store.recordRows('managed')['m1']?['title'], 'Sample');
      final profile = store.profileJson(includeRecords: false);
      expect(profile.containsKey('tenants'), false);
      expect(profile.containsKey('managed'), false);
      expect(profile.containsKey('planTasks'), false);
      expect(profile.containsKey('notify'), true);
      store.applyProfile(Map<String, dynamic>.from(profile));
      expect(store.planTasks.length, 1);
      expect(store.managed.length, 1);
    },
  );

  test(
    'a mismatched prior phone or a different authenticated UID never imports another cache',
    () async {
      final store = await legacy();
      await store.bindRecords('one', '+12025550124');
      expect(store.tenants, isEmpty);
      expect(store.planTasks, isEmpty);
      await store.saveTenant(card);
      await store.bindRecords('two', '+12025550124');
      expect(store.tenants, isEmpty);
      expect(store.pendingRecords, isEmpty);
    },
  );

  test(
    'offline edits and deletions survive restart and stale acknowledgements',
    () async {
      final store = await legacy();
      await store.bindRecords('one', phone);
      await store.saveTenant(card);
      final old = store.recordRevision('tenants/t1');
      await store.markShared('000', 'sample');
      await store.acknowledgeRecord('tenants/t1', old);
      expect(store.pendingRecords, contains('tenants/t1'));
      await store.removeManaged('m1');
      await store.removePlanTask('pt1');
      final restored = Tk2Store.forTest();
      await restored.load();
      await restored.bindRecords('one', phone);
      expect(
        restored.pendingRecords,
        unorderedEquals(['tenants/t1', 'managed/m1', 'tasks/pt1']),
      );
      restored.applyProfile({
        'managed': [home.toJson()],
        'planTasks': [task.toJson()],
      });
      restored.applyRecords('tenants', {'t1': card.toJson()});
      expect(restored.managed, isEmpty);
      expect(restored.planTasks, isEmpty);
      expect(restored.tenants.single.shared, ['sample']);
      await restored.acknowledgeRecord(
        'tenants/t1',
        restored.recordRevision('tenants/t1'),
      );
      restored.applyRecords('tenants', {'t1': null});
      expect(restored.tenants, isEmpty);
      expect(BrokerRecords.document(null).containsKey('data'), false);
    },
  );

  test(
    'fresh phone restores all three kinds and ignores retired profile arrays',
    () async {
      final store = Tk2Store.forTest();
      await store.load();
      await store.bindRecords('one', phone);
      store.applyProfile({
        'recordSchema': 1,
        'planTasks': [task.toJson()],
        'managed': [home.toJson()],
      });
      expect(store.managed, isEmpty);
      expect(store.planTasks, isEmpty);
      store.applyRecords('managed', {'m1': home.toJson()});
      store.applyRecords('tasks', {'pt1': task.toJson()});
      store.applyRecords('tenants', {'t1': card.toJson()});
      expect(store.tenants.single.name, 'Fixture');
      expect(store.managed.single.title, 'Sample');
      expect(store.planTasks.single.title, 'Check');
      expect(store.pendingRecords, isEmpty);
      expect(
        () => store.applyRecords('tasks', {'wrong': task.toJson()}),
        throwsFormatException,
      );
      expect(store.planTasks, hasLength(1));
    },
  );
}
