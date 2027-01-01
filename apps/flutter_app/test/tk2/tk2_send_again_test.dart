import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_customer.dart';
import 'package:trustkeyper/src/tk2/tk2_link.dart';
import 'package:trustkeyper/src/tk2/tk2_send.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tkweb/tkweb_session.dart';
import 'package:trustkeyper/src/tkweb/tkweb_tenant.dart';

Tk2Visit visit(String id, DateTime at, {String phone = '+919876543210', String status = VisitStatus.done, String home = 'sample'}) =>
    Tk2Visit(id: id, listingId: home, customerName: 'Ravi Kumar', customerPhone: phone, at: at.millisecondsSinceEpoch, fee: 150, code: '1234', status: status, createdAt: at.millisecondsSinceEpoch);

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('every link made carries its own mark; the short address still reads the same', () async {
    final a = Uri.parse(tk2PropertyLink(Tk2Listing.example, 'Suresh', '', 'Ravi', '9876543210'));
    await Future<void>.delayed(const Duration(milliseconds: 3));
    final b = Uri.parse(tk2PropertyLink(Tk2Listing.example, 'Suresh', '', 'Ravi', '9876543210'));
    expect(tk2ShareMark(a), greaterThan(DateTime(2024).millisecondsSinceEpoch));
    expect(tk2ShareMark(b), greaterThan(tk2ShareMark(a)));
    expect(tk2ShareMark(Uri.parse('https://x.app/p/pabc123')), 0);
    expect(tk2ShareMark(Uri.parse('https://x.app/p/pabc123?s=../..')), 0);
    final short = Uri.parse('https://x.app/p/pabc123/4jc8lii?s=mabc1234');
    expect(tk2ShortPathFragment(short.path), startsWith('l-pabc123-'));
    expect(tk2ShareMark(short), greaterThan(0));
  });

  test('a newer link books again; the same or an older link, or one without a mark, opens the known visit', () {
    final s = TkwSession.instance;
    addTearDown(() {
      s.trips.clear();
      s.openedLink = 0;
    });
    s.openedLink = 2000;
    expect(s.bookAgain('h'), isFalse); // nothing booked yet
    s.trips['h'] = {'step': 0, 'visitId': 'v1', 'bookedAt': 5000, 'link': 2000};
    expect(s.bookAgain('h'), isFalse);
    s.openedLink = 3000; // sent later than the link booked with, even if before the booking
    expect(s.bookAgain('h'), isTrue);
    s.openedLink = 1000;
    expect(s.bookAgain('h'), isFalse);
    s.openedLink = 0;
    expect(s.bookAgain('h'), isFalse);
    // Booked before marks existed: compare with the booking time.
    s.trips['h'] = {'step': 0, 'visitId': 'v1', 'bookedAt': 5000};
    s.openedLink = 4000;
    expect(s.bookAgain('h'), isFalse);
    s.openedLink = 6000;
    expect(s.bookAgain('h'), isTrue);
  });

  testWidgets('tenant: the same home sent three times gives three visits', (tester) async {
    tester.view.physicalSize = const Size(1200, 2600);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    final store = Tk2Store.instance;
    final s = TkwSession.instance
      ..name = 'Ravi Kumar'
      ..contact = '+919876543210';
    addTearDown(() {
      s
        ..name = ''
        ..contact = ''
        ..openedLink = 0;
      s.trips.clear();
    });
    await store.putListing(Tk2Listing.example);
    final id = Tk2Listing.example.id;
    final start = store.visits.length;

    for (var n = 1; n <= 3; n++) {
      s.openedLink = DateTime.now().millisecondsSinceEpoch + n * 1000;
      await tester.pumpWidget(MaterialApp(key: ValueKey('open-$n'), home: TkwProperty(listingId: id)));
      await tester.pumpAndSettle();
      expect(tester.widget<Tk2CustomerPage>(find.byType(Tk2CustomerPage)).bookLabel, isNull, reason: 'link $n books');
      tester.widget<Tk2CustomerPage>(find.byType(Tk2CustomerPage)).onBook!();
      await tester.pumpAndSettle();
      tester.widget<Tk2BookVisit>(find.byType(Tk2BookVisit)).onPicked!(DateTime.now().add(Duration(days: n)));
      await tester.pumpAndSettle();
      await tester.tap(find.textContaining('Pay ₹'));
      await tester.pumpAndSettle(const Duration(milliseconds: 100));
      expect(store.visits, hasLength(start + n));
      expect(find.text('Your visit code'), findsOneWidget);
      // Earlier ones that are still to come stay in sight with their codes.
      expect(find.textContaining('Also booked:'), findsNWidgets(n - 1));

      // The same link opened once more shows the visit, it does not book another.
      await tester.pumpWidget(MaterialApp(key: ValueKey('again-$n'), home: TkwProperty(listingId: id)));
      await tester.pumpAndSettle();
      expect(tester.widget<Tk2CustomerPage>(find.byType(Tk2CustomerPage)).bookLabel, 'See your visit');
    }
    expect({for (final v in store.visits) v.id}, hasLength(store.visits.length));
  });

  testWidgets('property agent: warned with the earlier visits before sending again; No stops, Yes sends', (tester) async {
    final store = Tk2Store.forTest();
    await store.load();
    final home = Tk2Listing.example;
    store.applyVisits([
      visit('v1', DateTime(2026, 12, 10, 16)),
      visit('v2', DateTime(2026, 12, 14, 11), phone: '98765 43210', status: VisitStatus.noShow),
      visit('v3', DateTime(2026, 12, 15, 11), status: VisitStatus.cancelled),
      visit('v4', DateTime(2026, 12, 16, 11), phone: '+919000000001'),
      visit('v5', DateTime(2026, 12, 16, 11), home: 'other'),
    ]);
    expect([for (final v in tk2EarlierVisits(store, home.id, '9876543210')) v.id], ['v2', 'v1']);
    expect(tk2EarlierVisits(store, home.id, ''), isEmpty);

    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (call) async => null);
    late BuildContext ctx;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: Builder(builder: (c) {
      ctx = c;
      return const SizedBox();
    }))));

    var sent = tk2SendHomes(ctx, store, [home], (name: 'Ravi Kumar', phone: '9876543210', email: ''));
    await tester.pumpAndSettle();
    expect(find.text('Send again?'), findsOneWidget);
    expect(find.textContaining('Ravi already has 2 visits for this property:'), findsOneWidget);
    expect(find.textContaining('Thu 10 Dec 2026, 4:00 pm – visited'), findsOneWidget);
    expect(find.textContaining('Mon 14 Dec 2026, 11:00 am – did not come'), findsOneWidget);
    expect(find.textContaining('Are you sure?'), findsOneWidget);
    await tester.tap(find.text('No'));
    await tester.pumpAndSettle();
    expect(await sent, isFalse);
    expect(find.text('Send to Ravi'), findsNothing);

    sent = tk2SendHomes(ctx, store, [home], (name: 'Ravi Kumar', phone: '9876543210', email: ''));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('send-again-yes')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('via-copy')));
    await tester.pumpAndSettle();
    expect(await sent, isTrue);

    // Someone with no visit to this home: no warning.
    tk2SendHomes(ctx, store, [home], (name: 'Asha', phone: '9111111111', email: ''));
    await tester.pumpAndSettle();
    expect(find.text('Send again?'), findsNothing);
    expect(find.text('Send to Asha'), findsOneWidget);
  });
}
