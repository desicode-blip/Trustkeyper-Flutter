import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_manage.dart';
import 'package:trustkeyper/src/tk2/tk2_manage_screens.dart';
import 'package:trustkeyper/src/tk2/tk2_plan.dart';
import 'package:trustkeyper/src/tk2/tk2_plan_screens.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_today.dart';

Tk2Managed _house({String inspect = Tk2Inspect.quarterly, bool tds = false}) => Tk2Managed(
  id: 'm1',
  title: '2 BHK · Sri Sai Residency',
  ownerName: 'Ramesh',
  ownerPhone: '+91 90000 11111',
  tenantName: 'Priya',
  tenantPhone: '+91 90000 22222',
  rent: 30000,
  rentDay: 5,
  feeKind: 'percent',
  feeValue: 5,
  agreementStart: '2026-10-01',
  agreementEnd: '2027-08-31',
  signedOn: '2026-10-01',
  createdAt: DateTime(2026, 10, 1).millisecondsSinceEpoch,
  inspectEvery: inspect,
  tds: tds,
);

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('calendar: rent and fee on the rent day, inspections at the chosen gap, renewal, TDS', () async {
    final s = Tk2Store.forTest();
    await s.load();
    await s.saveManaged(_house(tds: true));
    final now = DateTime(2026, 12, 13);
    final items = tk2PlanItems(s, DateTime(2026, 12, 1), DateTime(2027, 8, 31), now: now);
    List<DateTime> days(String kind) => [
      for (final i in items)
        if (i.kind == kind) i.day,
    ];
    expect(days('rent').first, DateTime(2026, 12, 5));
    expect(days('rent').length, 9); // Dec to Aug
    expect(days('fee').length, 9);
    expect(days('inspection'), [DateTime(2027, 1, 1), DateTime(2027, 4, 1), DateTime(2027, 7, 1)]);
    expect(days('renewal'), [DateTime(2027, 7, 2)]); // 60 days before 31 Aug
    expect(days('agreementEnd'), [DateTime(2027, 8, 31)]);
    expect(days('tds'), [DateTime(2027, 2, 15), DateTime(2027, 6, 15), DateTime(2027, 8, 15)]);
  });

  test('turned off in Reminders: not on the calendar', () async {
    final s = Tk2Store.forTest();
    await s.load();
    await s.saveManaged(_house());
    await s.saveReminders(s.reminders.turn(Tk2Reminders.rent, false).turn(Tk2Reminders.checkup, false));
    final items = tk2PlanItems(s, DateTime(2026, 12, 1), DateTime(2027, 3, 31), now: DateTime(2026, 12, 13));
    expect(items.where((i) => i.kind == 'rent' || i.kind == 'inspection'), isEmpty);
  });

  test('overdue inspection sits on today; marking it done moves the next one', () async {
    final s = Tk2Store.forTest();
    await s.load();
    final m = await s.saveManaged(_house(inspect: Tk2Inspect.monthly));
    final now = DateTime(2026, 12, 13);
    var today = tk2PlanItems(s, now, now, now: now);
    expect(today.where((i) => i.kind == 'inspection').single.title, 'Inspection overdue');
    expect(tk2ManageTasks(s.managed, s.reminders, now).map((t) => t.kind), contains('checkup'));
    await s.saveManaged(s.managedHouse(m.id)!.addWork(Tk2Work(at: now.millisecondsSinceEpoch, kind: 'checkup', text: 'ok')));
    today = tk2PlanItems(s, now, now, now: now);
    expect(today.where((i) => i.kind == 'inspection' && !i.done), isEmpty);
    expect(tk2ManageTasks(s.managed, s.reminders, now).map((t) => t.kind), isNot(contains('checkup')));
    final next = tk2PlanItems(s, now, DateTime(2027, 2, 1), now: now).where((i) => i.kind == 'inspection' && !i.done);
    expect(next.first.day, DateTime(2027, 1, 13));
  });

  test('own tasks: on the day, in Today\'s work until done, searchable', () async {
    final s = Tk2Store.forTest();
    await s.load();
    final now = DateTime.now();
    final t = await s.savePlanTask(Tk2PlanTask(id: '', title: 'Collect keys from Ramesh', day: tk2IsoDay(now.subtract(const Duration(days: 1)))));
    expect(tk2TodayTasks(s, const [], now).where((x) => x.kind == 'plan').single.name, 'Collect keys from Ramesh');
    expect(tk2PlanSearch(s, 'keys ramesh', now: now).single.taskId, t.id);
    await s.savePlanTask(t.copyWith(done: true));
    expect(tk2TodayTasks(s, const [], now).where((x) => x.kind == 'plan'), isEmpty);
  });

  test('move-out: tenant and their papers go to history, house is empty', () {
    final m = _house()
        .addDoc(const Tk2HouseDoc(id: 'd1', kind: Tk2HouseDoc.tenantAadhaar, path: 'x.jpg', addedAt: 1))
        .addDoc(const Tk2HouseDoc(id: 'd2', kind: Tk2HouseDoc.ownerAadhaar, path: 'y.jpg', addedAt: 1))
        .markPaid('2026-10', Tk2Paid.rent, amount: 30000, at: DateTime(2026, 10, 5));
    final out = m.moveOut(DateTime(2027, 1, 31), DateTime(2027, 1, 31));
    expect(out.hasTenant, isFalse);
    expect(out.agreementStart, '');
    final past = out.pastTenants.single;
    expect(past.name, 'Priya');
    expect(past.rentPaid, 30000);
    expect(past.stay, 'Oct 2026 – Jan 2027 · 3 months');
    expect(out.docsOf(Tk2HouseDoc.tenantAadhaar), isEmpty);
    expect(out.docsOf(Tk2HouseDoc.tenantAadhaar, tenantId: past.id).single.id, 'd1');
    expect(out.docsOf(Tk2HouseDoc.ownerAadhaar).single.id, 'd2');
    // Survives a save.
    final again = Tk2Managed.fromJson(out.toJson());
    expect(again.pastTenants.single.id, past.id);
    expect(again.inspectEvery, Tk2Inspect.quarterly);
  });

  testWidgets('Plan tab: add a task for today and tick it off', (tester) async {
    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    final s = Tk2Store.forTest();
    await s.load();
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ListenableBuilder(
            listenable: s,
            builder: (_, _) => Tk2PlanTab(store: s),
          ),
        ),
      ),
    );
    await tester.tap(find.byKey(const ValueKey('plan-add')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('plan-task-title')), 'Call the plumber');
    await tester.tap(find.byKey(const ValueKey('plan-task-save')));
    await tester.pumpAndSettle();
    expect(find.text('Call the plumber'), findsOneWidget);
    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    expect(s.planTasks.single.done, isTrue);
    await tester.tap(find.byKey(const ValueKey('plan-view')).last);
    await tester.tap(find.text('Month'));
    await tester.pumpAndSettle();
    expect(find.text('Call the plumber'), findsOneWidget);
  });

  testWidgets('new managed house asks which reminders it wants', (tester) async {
    tester.view.physicalSize = const Size(1170, 2532);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    final s = Tk2Store.forTest();
    await s.load();
    final m = await s.saveManaged(Tk2Managed.fromJson({..._house().toJson(), 'id': '', 'remindersAsked': false}));
    await tester.pumpWidget(
      MaterialApp(
        home: Tk2ManagedPage(store: s, id: m.id),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('What should I remind you for this house?'), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('inspect-yearly')).last);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('house-tds')).last);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('house-reminders-done')));
    await tester.pumpAndSettle();
    final saved = s.managedHouse(m.id)!;
    expect(saved.inspectEvery, Tk2Inspect.yearly);
    expect(saved.tds, isTrue);
    expect(saved.remindersAsked, isTrue);
  });
}
