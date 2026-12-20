import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_app.dart';
import 'package:trustkeyper/src/tk2/tk2_manage.dart';
import 'package:trustkeyper/src/tk2/tk2_plan.dart';
import 'package:trustkeyper/src/tk2/tk2_plan_screens.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_today.dart';
import 'package:trustkeyper/src/tk2/tk2_widgets.dart';

Tk2Visit visit(String id, String name, DateTime at, {DateTime? booked, String status = VisitStatus.booked}) => Tk2Visit(
  id: id,
  listingId: 'h1',
  customerName: name,
  customerPhone: '+91 9000000000',
  at: at.millisecondsSinceEpoch,
  fee: 150,
  code: '1234',
  status: status,
  createdAt: (booked ?? DateTime.now()).millisecondsSinceEpoch,
);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final rings = <String>[];
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    rings.clear();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(const MethodChannel('tk2/alert'), (call) async {
      rings.add(call.method);
      return true;
    });
  });

  test('a day lists timed work first, in order, one line each', () {
    final now = DateTime(2026, 12, 20, 9);
    final store = Tk2Store.forTest();
    store.applyVisits([
      visit('b', 'Ravi', DateTime(2026, 12, 20, 16)),
      visit('a', 'Meena', DateTime(2026, 12, 20, 11)),
      visit('c', 'Late', DateTime(2026, 12, 20, 8)),
      visit('d', 'Tara', DateTime(2026, 12, 21, 10)),
      visit('e', 'Gone', DateTime(2026, 12, 21, 12), status: VisitStatus.cancelled),
    ]);
    final today = tk2DayLines(store, const [], now, now);
    expect([for (final l in today) l.text], ['Late · Type the visit code', 'Meena', 'Ravi']);
    expect([for (final l in tk2DayLines(store, const [], DateTime(2026, 12, 21), now)) l.text], ['Tara']);
    expect(tk2DayLines(store, const [], DateTime(2026, 12, 22), now), isEmpty);
  });

  test("own tasks of today drop the word Today", () async {
    final now = DateTime(2026, 12, 20, 9);
    final store = Tk2Store.forTest();
    await store.savePlanTask(const Tk2PlanTask(id: '', title: 'Call office', day: '2026-12-20', note: 'Gate pass'));
    await store.savePlanTask(const Tk2PlanTask(id: '', title: 'Get keys', day: '2026-12-20', time: '10:30'));
    expect([for (final l in tk2DayLines(store, const [], now, now)) l.text], ['Get keys', 'Call office · Gate pass']);
  });

  test('only visits booked just now and not seen before ring', () {
    final store = Tk2Store.forTest();
    final now = DateTime.now();
    final later = now.add(const Duration(hours: 5));
    store.applyVisits([visit('old', 'Old', later, booked: now.subtract(const Duration(days: 3)))]);
    expect(store.newVisits, isEmpty);
    store.applyVisits([visit('old', 'Old', later, booked: now.subtract(const Duration(days: 3))), visit('n', 'New', later)]);
    expect([for (final v in store.newVisits) v.id], ['n']);
    store.newVisits.clear();
    store.applyVisits([visit('n', 'New', later)]);
    expect(store.newVisits, isEmpty);
  });

  testWidgets('Home: collapsed with no tasks, open with tasks, arrow moves days, new visit rings', (tester) async {
    tester.view.physicalSize = const Size(1800, 2868);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    final store = Tk2Store.forTest();
    await tester.pumpWidget(TrustKeeper2App(store: store));
    await store.load();
    await store.setBroker('Suresh Kumar', '+91 9876543210');
    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();

    final now = DateTime.now();
    final tomorrow = DateTime(now.year, now.month, now.day + 1, 11, 30);
    // Nothing to do: collapsed. A tap opens it, date level with its text.
    final toggle = find.byKey(const ValueKey('today-toggle'));
    final date = find.byKey(const ValueKey('today-date'));
    expect(date, findsNothing);
    await tester.tap(toggle);
    await tester.pumpAndSettle();
    expect(tester.getCenter(date).dy, moreOrLessEquals(tester.getCenter(find.text('No visits or tasks today')).dy, epsilon: 0.6));
    expect(find.byKey(const ValueKey('today-back')), findsNothing);
    expect(rings, isEmpty);

    store.applyVisits([visit('v1', 'Ravi', tomorrow)]);
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(rings, ['ring']);
    expect(find.textContaining('New visit · Ravi'), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey('today-next')));
    await tester.pump(const Duration(seconds: 1));
    final line = find.descendant(of: find.byType(Tk2TodayWork), matching: find.textContaining('11:30 am  Ravi', findRichText: true));
    expect(line, findsOneWidget);
    expect(find.text(tk2DayLabel(tomorrow.add(const Duration(days: 1)))), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('today-back')));
    await tester.pump(const Duration(seconds: 1));
    expect(find.text('No visits or tasks today'), findsOneWidget);

    await tester.tap(toggle);
    await tester.pump(const Duration(seconds: 1));
    expect(date, findsNothing);

    // A task for today opens it again; done, it collapses again.
    final task = await store.savePlanTask(Tk2PlanTask(id: '', title: 'Get keys', day: tk2IsoDay(now)));
    await tester.pump(const Duration(seconds: 1));
    expect(date, findsOneWidget);
    expect(tester.getCenter(date).dy, moreOrLessEquals(tester.getCenter(find.textContaining('Get keys', findRichText: true)).dy, epsilon: 0.6));
    await store.savePlanTask(task.copyWith(done: true));
    await tester.pump(const Duration(seconds: 1));
    expect(date, findsNothing);

    // Turned off in Profile → Notifications: no ring.
    await store.saveNotify(store.notify.turn(Tk2Notify.visits, false));
    store.applyVisits([visit('v1', 'Ravi', tomorrow), visit('v2', 'Meena', tomorrow)]);
    await tester.pump(const Duration(seconds: 1));
    expect(rings, ['ring']);
    await tester.pumpAndSettle(const Duration(seconds: 13));
  });

  testWidgets('an uploaded photo is loaded from its web address on a phone', (tester) async {
    const url = 'https://example.test/photo.jpeg';
    await tester.pumpWidget(
      MaterialApp(home: Tk2Photo(listing: Tk2Listing.example.copyWith(photos: [url]))),
    );
    final image = tester.widget<Image>(find.byType(Image)).image;
    expect(((image is ResizeImage ? image.imageProvider : image) as NetworkImage).url, url);
    await tester.pumpWidget(const SizedBox());
    tester.takeException();
  });
}
