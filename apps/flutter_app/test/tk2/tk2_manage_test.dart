import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_app.dart';
import 'package:trustkeyper/src/tk2/tk2_manage.dart';
import 'package:trustkeyper/src/tk2/tk2_manage_screens.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_today.dart';

Tk2Managed _house({String id = 'm1', String start = '2026-10-01', String end = '2027-08-31', int fee = 5, bool collects = false}) => Tk2Managed(
  id: id,
  title: '2 BHK · Sri Sai Residency',
  ownerName: 'Ramesh',
  ownerPhone: '+91 90000 11111',
  tenantName: 'Priya',
  tenantPhone: '+91 90000 22222',
  rent: 30000,
  feeKind: 'percent',
  feeValue: fee,
  collectsRent: collects,
  agreementStart: start,
  agreementEnd: end,
  signedOn: '2026-10-01',
  createdAt: DateTime(2026, 10, 1).millisecondsSinceEpoch,
);

List<String> _kinds(List<Tk2ManageTask> t) => [for (final x in t) x.kind];

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  group('reminder rules', () {
    test('rent is a task only after the 5th when not marked paid', () {
      final m = _house()
          .markPaid('2026-10', Tk2Paid.rent, amount: 30000, at: DateTime(2026, 10, 2))
          .markPaid('2026-11', Tk2Paid.rent, amount: 30000, at: DateTime(2026, 11, 3));
      const r = Tk2Reminders(off: {Tk2Reminders.ownerFee, Tk2Reminders.checkup});
      expect(_kinds(tk2ManageTasks([m], r, DateTime(2026, 12, 5))), isEmpty);
      final late = tk2ManageTasks([m], r, DateTime(2026, 12, 6));
      expect(_kinds(late), ['rent']);
      expect(late.single.reason, contains('December'));
      expect(late.single.phone, '+91 90000 22222');
      // Marked paid: the task goes away.
      final paid = m.markPaid('2026-12', Tk2Paid.rent, amount: 30000, at: DateTime(2026, 12, 6));
      expect(_kinds(tk2ManageTasks([paid], r, DateTime(2026, 12, 6))), isEmpty);
    });

    test('earlier unpaid months add up; the late day can change', () {
      final m = _house();
      const r = Tk2Reminders(off: {Tk2Reminders.ownerFee, Tk2Reminders.checkup}, lateDay: 10);
      expect(m.overdue(Tk2Paid.rent, DateTime(2026, 12, 8), 10), ['2026-10', '2026-11']);
      final t = tk2ManageTasks([m], r, DateTime(2026, 12, 11));
      expect(t.single.reason, contains('3 months'));
      expect(t.single.reason, contains('₹90,000'));
    });

    test('owner fee, payout to owner, renewal and repairs', () {
      final now = DateTime(2027, 7, 10);
      var m = _house(start: '2026-09-01', end: '2027-07-31', collects: true);
      for (var i = 0; i < 10; i++) {
        final k = tk2MonthKey(DateTime(2026, 9 + i));
        m = m
            .markPaid(k, Tk2Paid.rent, amount: 30000, at: now)
            .markPaid(k, Tk2Paid.fee, amount: 1500, at: now)
            .markPaid(k, Tk2Paid.payout, amount: 28500, at: now);
      }
      m = m.markPaid('2027-07', Tk2Paid.rent, amount: 30000, at: now);
      m = m.putRepair(Tk2Repair(id: 'r1', title: 'Kitchen tap leaks', createdAt: 1, log: const []));
      final t = tk2ManageTasks([m], const Tk2Reminders(off: {Tk2Reminders.checkup}), now);
      expect(_kinds(t), ['fee', 'payout', 'renewal', 'repair']);
      expect(t[1].reason, contains('₹28,500'));
      expect(t[2].reason, contains('21 days'));
      expect(t[3].repairId, 'r1');
      // Turned off in Profile → Reminders: no tasks of that kind.
      final off = tk2ManageTasks([m], const Tk2Reminders(off: {Tk2Reminders.checkup, Tk2Reminders.repairs, Tk2Reminders.renewal}), now);
      expect(_kinds(off), ['fee', 'payout']);
    });

    test('check-up every 6 months', () {
      final m = _house(fee: 0);
      const r = Tk2Reminders(off: {Tk2Reminders.rent});
      expect(_kinds(tk2ManageTasks([m], r, DateTime(2027, 3, 31))), isEmpty);
      expect(_kinds(tk2ManageTasks([m], r, DateTime(2027, 4, 1))), ['checkup']);
      final checked = m.addWork(Tk2Work(at: DateTime(2027, 4, 1).millisecondsSinceEpoch, kind: 'checkup', text: 'All fine'));
      expect(_kinds(tk2ManageTasks([checked], r, DateTime(2027, 4, 2))), isEmpty);
    });

    test('renewal makes a new 11-month agreement and logs it', () {
      final m = _house().renew(DateTime(2027, 9, 1), 31500, DateTime(2027, 8, 1));
      expect(m.agreementEnd, '2028-07-31');
      expect(m.rent, 31500);
      expect(m.work.last.kind, 'renewal');
    });

    test('repair steps write the log', () {
      final now = DateTime(2026, 12, 9);
      var r = const Tk2Repair(id: 'r', title: 'Geyser');
      r = r.step(Tk2Repair.waitingOwner, 'Quote sent', now, quote: 2500);
      expect(r.nextStep, contains('₹2,500'));
      r = r.step(Tk2Repair.approved, 'OK', now).step(Tk2Repair.scheduled, 'Booked', now).step(Tk2Repair.fixed, 'Fixed', now, bill: 2300, paidBy: 'Owner');
      r = r.step(Tk2Repair.closed, 'Closed', now);
      expect(r.open, isFalse);
      expect(r.log, hasLength(5));
      expect(Tk2Repair.fromJson(r.toJson()).bill, 2300);
    });
  });

  group('store', () {
    test('managed houses and reminders are saved, loaded and in the profile', () async {
      final a = Tk2Store.forTest();
      await a.load();
      expect(a.reminders.isOn(Tk2Reminders.rent), isTrue);
      final m = await a.saveManaged(_house(id: '').copyWith(listingId: 'p1'));
      expect(m.id, startsWith('m'));
      expect(m.id.length, greaterThan(3));
      expect(m.work.single.kind, 'start');
      await a.saveReminders(a.reminders.turn(Tk2Reminders.checkup, false).copyWith(lateDay: 7));
      expect(a.profileJson()['managed'], hasLength(1));

      final b = Tk2Store.forTest();
      await b.load();
      expect(b.managed.single.title, '2 BHK · Sri Sai Residency');
      expect(b.managedFor('p1')?.id, b.managed.single.id);
      expect(b.reminders.isOn(Tk2Reminders.checkup), isFalse);
      expect(b.reminders.lateDay, 7);

      final c = Tk2Store.forTest();
      c.applyProfile(a.profileJson().cast<String, dynamic>());
      expect(c.managed, hasLength(1));
    });

    test("late rent shows up in Today's work", () async {
      final s = Tk2Store.forTest();
      await s.load();
      await s.saveManaged(_house());
      final tasks = tk2TodayTasks(s, const [], DateTime(2026, 12, 9));
      final rent = tasks.firstWhere((t) => t.kind == 'managed' && t.tag == 'Rent');
      expect(rent.name, 'Priya');
    });
  });

  group('screens', () {
    testWidgets('Reminders: all on, can be turned off', (tester) async {
      final s = Tk2Store.forTest();
      await s.load();
      await tester.pumpWidget(MaterialApp(home: Tk2RemindersScreen(store: s)));
      expect(find.text('Rent collection from tenants'), findsOneWidget);
      expect(find.text('Rent agreement renewal'), findsOneWidget);
      expect(Tk2RemindersScreen.summary(s.reminders), startsWith('All on'));
      await tester.tap(find.byKey(const ValueKey('reminder-renewal')));
      await tester.pumpAndSettle();
      expect(s.reminders.isOn(Tk2Reminders.renewal), isFalse);
    });

    testWidgets('My Properties: mark rent paid from the card', (tester) async {
      final s = Tk2Store.forTest();
      await s.load();
      final now = DateTime.now();
      final m = await s.saveManaged(_house(start: tk2IsoDay(DateTime(now.year, now.month)), end: tk2IsoDay(tk2AgreementEnd(DateTime(now.year, now.month)))));
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ListenableBuilder(
              listenable: s,
              builder: (_, _) => Tk2PropertiesTab(store: s),
            ),
          ),
        ),
      );
      await tester.tap(find.text('My Properties · 1'));
      await tester.pumpAndSettle();
      expect(find.text('My Properties · 1'), findsOneWidget);
      await tester.tap(find.byKey(ValueKey('mark-rent-${m.id}')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('paid-save')));
      await tester.pumpAndSettle();
      expect(s.managedHouse(m.id)!.paidFor(tk2MonthKey(now), Tk2Paid.rent)?.amount, 30000);
      expect(find.byKey(ValueKey('mark-rent-${m.id}')), findsNothing);
    });

    testWidgets('My Properties: one add button, at the top, opens the managed house form', (tester) async {
      final s = Tk2Store.forTest();
      await s.load();
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: Tk2PropertiesTab(store: s)),
        ),
      );
      await tester.tap(find.text('My Properties'));
      await tester.pumpAndSettle();
      expect(find.text('No managed houses yet'), findsOneWidget);
      expect(find.byIcon(Icons.add), findsOneWidget);
      await tester.tap(find.text('Add house'));
      await tester.pumpAndSettle();
      expect(find.byType(Tk2ManagedForm), findsOneWidget);
    });

    testWidgets('managed page: add a repair and move it on', (tester) async {
      tester.view.physicalSize = const Size(1170, 2532);
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      final s = Tk2Store.forTest();
      await s.load();
      final m = await s.saveManaged(_house());
      await tester.pumpWidget(
        MaterialApp(
          home: Tk2ManagedPage(store: s, id: m.id),
        ),
      );
      await tester.scrollUntilVisible(find.byKey(const ValueKey('repair-add')), 300);
      await tester.tap(find.byKey(const ValueKey('repair-add')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const ValueKey('repair-title')), 'Bathroom tap leaks');
      await tester.tap(find.byKey(const ValueKey('repair-save')));
      await tester.pumpAndSettle();
      final r = s.managedHouse(m.id)!.repairs.single;
      expect(r.status, Tk2Repair.newRequest);
      await tester.tap(find.byKey(ValueKey('repair-${r.id}')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('repair-quote')));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const ValueKey('repair-amount')), '1800');
      await tester.tap(find.byKey(const ValueKey('repair-amount-save')));
      await tester.pumpAndSettle();
      expect(s.managedHouse(m.id)!.repairs.single.status, Tk2Repair.waitingOwner);
      expect(find.text('Waiting for owner approval'), findsOneWidget);
    });
  });
}
