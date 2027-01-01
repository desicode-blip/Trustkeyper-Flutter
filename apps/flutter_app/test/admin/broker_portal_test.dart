import 'package:cloud_functions/cloud_functions.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/admin/data/broker_portal.dart';
import 'package:trustkeyper/src/features/admin/data/broker_portal_sample.dart';
import 'package:trustkeyper/src/features/admin/presentation/broker_portal_screen.dart';

final clock = DateTime.utc(2026, 12, 22, 4);

class _Fake extends SampleBrokerPortalGateway {
  _Fake({super.canMoveMoney}) : super(now: clock);
  String? failure;
  int reads = 0;
  @override
  Future<Overview> overview() async {
    reads++;
    if (failure != null) {
      throw FirebaseFunctionsException(code: failure!, message: 'hidden');
    }
    return super.overview();
  }
}

Future<void> _start(WidgetTester t, Size size, _Fake api) async {
  t.view.devicePixelRatio = 1;
  t.view.physicalSize = size;
  addTearDown(() {
    t.view.resetPhysicalSize();
    t.view.resetDevicePixelRatio();
  });
  await t.pumpWidget(
    MaterialApp(
      builder: (context, child) => MediaQuery(
        data: MediaQueryData(
          size: size,
          textScaler: const TextScaler.linear(1.3),
        ),
        child: child!,
      ),
      home: BrokerPortalScreen(
        gateway: api,
        adminName: 'Aman',
        now: () => clock,
      ),
    ),
  );
  await t.pumpAndSettle();
}

const _phoneMenu = ['Home', 'Brokers', 'Tenants', 'Rent'];

/// Opens a page from the side menu, the bottom bar or "More".
Future<void> _menu(WidgetTester t, String page) async {
  if (t.view.physicalSize.width < 900 && !_phoneMenu.contains(page)) {
    await t.tap(find.text('More'));
    await t.pumpAndSettle();
  }
  // The bottom bar comes after the page, the side menu before it.
  final onPhoneBar =
      t.view.physicalSize.width < 900 && _phoneMenu.contains(page);
  final entry = onPhoneBar
      ? find.text(page).last
      : find.widgetWithText(ListTile, page).first;
  await t.tap(entry);
  await t.pumpAndSettle();
  expect(t.takeException(), isNull);
}

Future<void> _tab(WidgetTester t, String label, {String key = 'tab'}) async {
  final tab = find.byKey(ValueKey('$key-$label'));
  await t.ensureVisible(tab);
  await t.pumpAndSettle();
  await t.tap(tab);
  await t.pumpAndSettle();
  expect(t.takeException(), isNull);
}

Future<void> _tap(WidgetTester t, String label) async {
  final matches = find.text(label);
  if (matches.evaluate().isEmpty) {
    final list = find.byType(ListView).last;
    await t.scrollUntilVisible(
      matches,
      240,
      scrollable: find
          .descendant(of: list, matching: find.byType(Scrollable))
          .first,
    );
  }
  final target = matches.first;
  await t.ensureVisible(target);
  await t.pumpAndSettle();
  await t.tap(target);
  await t.pumpAndSettle();
  expect(t.takeException(), isNull);
}

/// Scrolls the page until [what] shows, from wherever it is now.
Future<void> _see(WidgetTester t, Finder what) async {
  if (what.evaluate().isEmpty) {
    final page = find
        .descendant(
          of: find.byType(ListView).last,
          matching: find.byType(Scrollable),
        )
        .first;
    t.state<ScrollableState>(page).position.jumpTo(0);
    await t.pumpAndSettle();
    if (what.evaluate().isEmpty) {
      await t.scrollUntilVisible(what, 240, scrollable: page);
    }
  }
  expect(what, findsWidgets);
}

Future<void> _finish(WidgetTester t) async {
  expect(t.takeException(), isNull);
  await t.pumpWidget(const SizedBox.shrink());
}

void main() {
  testWidgets('Unknown fee and Indian rupees on a receipt', (t) async {
    final api = _Fake();
    api.money.first.addAll({'feePaise': null, 'paidPaise': 12450000});
    await _start(t, const Size(1440, 900), api);
    await _menu(t, 'Money');
    await _tap(t, 'Guest 0 →');
    expect(find.text('− Bank fee Not known yet'), findsOneWidget);
    expect(find.text('Customer paid ₹1,24,500'), findsOneWidget);
    await _finish(t);
  });
  test('Missing values and new codes stay readable', () {
    final data = Overview.fromJson({
      'money': [
        {'stage': 'future', 'feePaise': null},
      ],
      'brokers': [
        {'bank': null},
      ],
      'problems': [
        {'kind': 'new'},
      ],
    });
    expect(data.money.single.feePaise, isNull);
    expect(data.money.single.stage, 'future');
    expect(data.brokers.single.bank.state, isEmpty);
    expect(data.problems.single.kind, 'new');
    expect(data.requests, isEmpty);
  });
  for (final size in [const Size(390, 844), const Size(1440, 900)]) {
    testWidgets(
      'Commission validation, bulk confirmation and individual zero at $size',
      (t) async {
        final api = _Fake();
        await _start(t, size, api);
        await _menu(t, 'Commissions');
        await _tap(t, 'Set for all brokers');
        await t.enterText(find.byKey(const ValueKey('brokerage')), '100.01');
        await t.pumpAndSettle();
        expect(find.text('Enter a valid percentage'), findsOneWidget);
        await t.enterText(find.byKey(const ValueKey('brokerage')), '12.75');
        await t.pumpAndSettle();
        expect(
          t
              .widget<FilledButton>(
                find.widgetWithText(FilledButton, 'Apply to all'),
              )
              .onPressed,
          isNull,
        );
        await t.enterText(find.byKey(const ValueKey('rent')), '20');
        await t.pumpAndSettle();
        await _tap(t, 'Confirm rates for new payments');
        await _tap(t, 'Apply to all');
        expect(api.brokers.first['commissionRates']['rent'], 2000);
        expect(api.brokers.first['commissionRates']['visit'], 500);
        expect(
          api.brokers.every((b) => b['commissionRates']['brokerage'] == 1275),
          isTrue,
        );
        await _tap(t, 'Edit rate');
        await t.enterText(find.byKey(const ValueKey('brokerage')), '0');
        await t.pumpAndSettle();
        await _tap(t, 'Confirm rates for new payments');
        await _tap(t, 'Save rate');
        expect(api.brokers.first['commissionRates']['brokerage'], 0);
        expect(api.brokers.first['commissionCustom'], true);
        expect(api.brokers.last['commissionRates']['brokerage'], 1275);
        await _finish(t);
      },
    );
    testWidgets('IST receipts cross midnight and noon at $size', (t) async {
      final api = _Fake();
      api.money.removeRange(2, api.money.length);
      api.money[0]['atMs'] = DateTime.utc(
        2026,
        12,
        21,
        18,
        30,
      ).millisecondsSinceEpoch;
      api.money[1]['atMs'] = DateTime.utc(
        2026,
        12,
        19,
        6,
        35,
      ).millisecondsSinceEpoch;
      await _start(t, size, api);
      await _menu(t, 'Money');
      await _tap(t, 'Guest 0 →');
      expect(find.text('Today · 12:00 AM'), findsOneWidget);
      await t.tap(find.byTooltip('Back'));
      await t.pumpAndSettle();
      await _tap(t, 'Guest 1 →');
      expect(find.text('19 Dec 2026 · 12:05 PM'), findsOneWidget);
      await _finish(t);
    });
    testWidgets('Home, broker tabs and pause at $size', (t) async {
      final api = _Fake();
      await _start(t, size, api);
      expect(find.text('Good morning, Aman'), findsOneWidget);
      expect(
        find.text('Practice money. Nothing real is sent.'),
        findsOneWidget,
      );
      await _menu(t, 'Brokers');
      await _tap(t, 'Ravi Demo');
      await _tab(t, 'Requests');
      await _tab(t, 'Homes');
      await _tab(t, 'Papers');
      await _tab(t, 'Activity');
      await _tab(t, 'Controls');
      await _tap(t, 'Pause money');
      expect(
        t
            .widget<FilledButton>(find.widgetWithText(FilledButton, 'Confirm'))
            .onPressed,
        isNull,
      );
      await t.enterText(find.byType(TextFormField), 'Check details');
      await t.pumpAndSettle();
      await _tap(t, 'Confirm');
      expect(api.brokers.first['moneyPaused'], isTrue);
      final readsBeforeTick = api.reads;
      await t.pump(const Duration(minutes: 5));
      await t.pumpAndSettle();
      expect(api.reads, greaterThan(readsBeforeTick));
      expect(find.text('Resume money'), findsOneWidget);
      api.brokers.removeAt(0);
      await t.tap(find.byTooltip('Refresh'));
      await t.pumpAndSettle();
      expect(find.text('Broker no longer listed'), findsOneWidget);
      await _finish(t);
    });
    testWidgets('Payment receipt and problems at $size', (t) async {
      final api = _Fake(canMoveMoney: false);
      await _start(t, size, api);
      await _menu(t, 'Money');
      await _tap(t, 'Guest 0 →');
      expect(find.text('Broker gets ₹292.92'), findsOneWidget);
      await _tap(t, 'Payment IDs');
      expect(find.textContaining('pay0'), findsWidgets);
      await _menu(t, 'Problems');
      expect(find.text('Ask Ajay to switch this on for you'), findsWidgets);
      expect(
        t
            .widget<FilledButton>(
              find.widgetWithText(FilledButton, 'Try sending again'),
            )
            .onPressed,
        isNull,
      );
      await _tap(t, 'Add note');
      await t.enterText(find.byType(TextFormField), 'Called today');
      await t.pumpAndSettle();
      await _tap(t, 'Confirm');
      expect(api.problems.first['note']['text'], 'Called today');
      await _finish(t);
    });
    testWidgets('Search 500 brokers, empty results and long names at $size', (
      t,
    ) async {
      final api = _Fake();
      for (int i = 5; i < 500; i++) {
        api.brokers.add({'uid': 'b$i', 'name': 'Guest $i ${'LongName' * 16}'});
      }
      await _start(t, size, api);
      await _menu(t, 'Brokers');
      await t.enterText(find.byType(TextField), 'Guest 499');
      await t.pumpAndSettle();
      // The editable search box contains the query too. Match the full row name.
      expect(find.text(api.brokers.last['name'] as String), findsOneWidget);
      expect(find.text('Ravi Demo'), findsNothing);
      await t.enterText(find.byType(TextField), 'nobody');
      await t.pumpAndSettle();
      expect(find.text('No brokers found'), findsOneWidget);
      await _finish(t);
    });
  }
  testWidgets('Every admin can pause money', (t) async {
    final api = _Fake(canMoveMoney: false);
    await _start(t, const Size(1440, 900), api);
    await _menu(t, 'Brokers');
    await _tap(t, 'Ravi Demo');
    await _tab(t, 'Controls');
    await _see(t, find.textContaining(RegExp(r'^(Pause|Resume) money$')));
    final button =
        find.widgetWithText(OutlinedButton, 'Pause money').evaluate().isEmpty
        ? find.widgetWithText(OutlinedButton, 'Resume money')
        : find.widgetWithText(OutlinedButton, 'Pause money');
    expect(t.widget<OutlinedButton>(button).onPressed, isNotNull);
    await _finish(t);
  });
  testWidgets('A bank fee we paid is shown as added, not kept', (t) async {
    final api = _Fake();
    api.money.first['keptPaise'] = -708;
    await _start(t, const Size(1440, 900), api);
    await _menu(t, 'Money');
    await _tap(t, 'Guest 0 →');
    expect(find.text('+ TrustKeyper added ₹7.08'), findsOneWidget);
    await _finish(t);
  });
  testWidgets('Refresh keeps old rows until access is denied', (t) async {
    final api = _Fake();
    await _start(t, const Size(390, 844), api);
    api.failure = 'internal';
    await t.tap(find.byTooltip('Refresh'));
    await t.pumpAndSettle();
    expect(find.text('Not updated since 9:30 AM'), findsOneWidget);
    expect(find.text('Good morning, Aman'), findsOneWidget);
    api.failure = 'permission-denied';
    await _tap(t, 'Try again');
    expect(find.text('This login cannot open this page'), findsOneWidget);
    expect(find.text('Good morning, Aman'), findsNothing);
    await _finish(t);
  });

  for (final size in [const Size(390, 844), const Size(1440, 900)]) {
    testWidgets(
      'Unfinished sign-ups are on Home and can be approved at $size',
      (t) async {
        final api = _Fake();
        await _start(t, size, api);
        await _see(t, find.text('Still signing up'));
        await _see(t, find.text('Waiting for your approval'));
        await _tap(t, 'Approve');
        await _tap(t, 'Confirm');
        expect(api.saved.single, ('b3', 'approve', ''));
        expect(find.text('Waiting for your approval'), findsNothing);
        await _finish(t);
      },
    );
    testWidgets('Tenant, owner, homes and rent pages at $size', (t) async {
      final api = _Fake();
      await _start(t, size, api);
      await _menu(t, 'Tenants');
      await _tab(t, 'Late rent', key: 'filter');
      expect(find.text('Dev Sample'), findsNothing);
      await _tap(t, 'Nisha Sample');
      await _see(t, find.text('The journey so far'));
      await _tab(t, 'Rent');
      await _see(t, find.text('December 2026'));
      expect(find.text('Not paid'), findsNWidgets(2));
      await _tab(t, 'Visits and money');
      await _tab(t, 'Activity');
      await _tap(t, 'Broker: Ravi Demo');
      await _tab(t, 'People');
      await _tab(t, 'Rent');
      // Back returns to the tenant and then to the same filtered list.
      await t.tap(find.byTooltip('Back'));
      await t.pumpAndSettle();
      expect(find.text('The journey so far'), findsNothing);
      await t.tap(find.byTooltip('Back'));
      await t.pumpAndSettle();
      expect(find.text('1 of 4'), findsOneWidget);
      await _menu(t, 'Owners');
      await _tap(t, 'Omar Demo');
      await _tab(t, 'Homes');
      await _menu(t, 'Homes');
      await _tab(t, 'Hidden', key: 'filter');
      expect(find.text('Old Town 9'), findsOneWidget);
      await _menu(t, 'Rent');
      expect(find.text('1 of 2 tenants paid'), findsOneWidget);
      await t.tap(find.byTooltip('Month before'));
      await t.pumpAndSettle();
      await t.tap(find.byTooltip('Month before'));
      await t.pumpAndSettle();
      expect(find.text('Rent for October 2026'), findsOneWidget);
      await _tab(t, 'Half paid', key: 'filter');
      await _tap(t, 'Dev Sample');
      await _see(t, find.text('₹9,000 missing'));
      await _finish(t);
    });
    testWidgets('Edit, pause and delete an account at $size', (t) async {
      final api = _Fake();
      await _start(t, size, api);
      await _menu(t, 'Brokers');
      await _tap(t, 'Ravi Demo');
      await _tab(t, 'Controls');
      await _tap(t, 'Edit details');
      await t.enterText(find.byKey(const ValueKey('edit-name')), 'Ravi New');
      await t.pumpAndSettle();
      await _tap(t, 'Save');
      await _see(t, find.text('Ravi New'));
      await _tap(t, 'Pause account');
      await t.enterText(find.byType(TextFormField), 'Asked by phone');
      await t.pumpAndSettle();
      await _tap(t, 'Confirm');
      expect(api.brokers.first['paused'], isTrue);
      api.blockers = ['Complete or cancel booked visits first.'];
      await _tap(t, 'Delete account');
      expect(find.text('Ravi New cannot be deleted yet'), findsOneWidget);
      await _tap(t, 'OK');
      api.blockers = [];
      await _tap(t, 'Delete account');
      final sure = find.widgetWithText(FilledButton, 'Delete for ever');
      await t.enterText(
        find.byKey(const ValueKey('delete-reason')),
        'Asked by phone',
      );
      await t.pumpAndSettle();
      expect(t.widget<FilledButton>(sure).onPressed, isNull);
      await t.enterText(find.byKey(const ValueKey('delete-word')), 'DELETE');
      await t.pumpAndSettle();
      await _tap(t, 'Delete for ever');
      expect(api.saved.last, ('b0', 'delete', 'Asked by phone'));
      expect(find.text('Ravi New'), findsNothing);
      await _finish(t);
    });
  }
  testWidgets('A tenant in a broker list can be edited and removed', (t) async {
    final api = _Fake();
    await _start(t, const Size(1440, 900), api);
    await _menu(t, 'Tenants');
    await _tap(t, 'Sana Sample');
    await _tab(t, 'Account');
    expect(find.text('No login yet'), findsOneWidget);
    await _tap(t, 'Edit');
    await t.enterText(find.byKey(const ValueKey('edit-name')), 'Sana New');
    await t.pumpAndSettle();
    await _tap(t, 'Save');
    await _tap(t, 'Sana New');
    await _tab(t, 'Account');
    await _tap(t, 'Remove');
    await _tap(t, 'Confirm');
    expect(find.text('Sana New'), findsNothing);
    expect(api.saved.last, ('t3', 'remove', ''));
    await _finish(t);
  });
}
