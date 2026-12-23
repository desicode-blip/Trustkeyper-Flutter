import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_plan.dart';
import 'package:trustkeyper/src/tk2/tk2_reminders.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

void main() {
  test('morning preference, task times, deduplication and mute', () async {
    SharedPreferences.setMockInitialValues({});
    final store = Tk2Store.forTest();
    await store.load();
    final now = DateTime(2026, 10, 13, 8);
    final nine = DateTime(2026, 10, 13, 9).millisecondsSinceEpoch;
    final ten = DateTime(2026, 10, 13, 10).millisecondsSinceEpoch;
    store.notify = const Tk2Notify();
    expect(reminderSlots(store, now).first, nine);
    store.applyProfile({
      ...store.profileJson(),
      'planTasks': [
        for (final id in ['a', 'b'])
          Tk2PlanTask(
            id: id,
            title: 'Private note',
            day: '2026-10-13',
            time: '10:00',
          ).toJson(),
      ],
    });
    store.notify = store.notify.turn(Tk2Notify.today, false);
    expect(reminderSlots(store, now), [ten]);
    expect(reminderSlots(store, DateTime(2026, 10, 13, 11)), isEmpty);
    store.notify = store.notify.turn(Tk2Notify.tasks, false);
    expect(reminderSlots(store, now), isEmpty);
  });
}
