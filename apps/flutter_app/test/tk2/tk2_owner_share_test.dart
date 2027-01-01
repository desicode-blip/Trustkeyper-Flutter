import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/core/theme/app_theme.dart';
import 'package:trustkeyper/src/features/broker/data/broker_property_repository.dart';
import 'package:trustkeyper/src/features/broker/data/city_areas.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_property_screen.dart';
import 'package:trustkeyper/src/tk2/tk2_app.dart';
import 'package:trustkeyper/src/tk2/tk2_places.dart';
import 'package:trustkeyper/src/tk2/tk2_plan.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';
import 'package:trustkeyper/src/tk2/tk2_sync.dart';
import 'package:trustkeyper/src/tkweb/tkweb_owner.dart';

final _view = GlobalKey();

/// Set TK_SHOTS to a folder to also save pictures of the screens.
Future<void> shot(WidgetTester tester, String name) async {
  final dir = Platform.environment['TK_SHOTS'];
  if (dir == null) return;
  final box = _view.currentContext!.findRenderObject()! as RenderRepaintBoundary;
  await tester.runAsync(() async {
    final png = await (await box.toImage(pixelRatio: 2)).toByteData(format: ui.ImageByteFormat.png);
    File('$dir/$name.png').writeAsBytesSync(png!.buffer.asUint8List());
  });
}

Future<void> _fonts() async {
  final fonts = {'Roboto': 'Roboto-400.ttf,Roboto-500.ttf,Roboto-600.ttf,Roboto-700.ttf', 'GeneralSans': 'GeneralSans-Regular.otf,GeneralSans-Medium.otf,GeneralSans-Semibold.otf,GeneralSans-Bold.otf'};
  for (final e in fonts.entries) {
    final loader = FontLoader(e.key);
    for (final f in e.value.split(',')) {
      if (File('assets/fonts/$f').existsSync()) loader.addFont(rootBundle.load('assets/fonts/$f'));
    }
    await loader.load();
  }
  await (FontLoader('MaterialIcons')..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'))).load();
}

void _phone(WidgetTester tester) {
  tester.view.physicalSize = const Size(390, 844);
  tester.view.devicePixelRatio = 1;
  tester.view.padding = const FakeViewPadding(top: 47, bottom: 34);
  addTearDown(tester.view.reset);
}

/// A house as the app reads it after an owner sends it from the link.
Tk2Listing _sent({String id = 'house'}) => tk2WithOwnerAnswers(
  Tk2Listing(
    id: id,
    property: BrokerProperty(id: id, name: 'My house', address: '1303, PSR Vanasree, Sarjapur, Bengaluru', rooms: '3 BHK', floor: 13, totalFloors: 14, furnishing: 'Semi', flat: '1303', society: 'PSR Vanasree', area: 'Sarjapur', city: 'Bengaluru', inventory: const {}),
    society: 'PSR Vanasree',
    locality: 'Sarjapur, Bengaluru',
    door: '1303',
    rent: 35000,
    deposit: 200000,
  ),
  const {'keys': 'Me', 'keyNote': 'Come and collect', 'ownerName': 'Test Owner', 'ownerContact': '+91 90000 00000'},
);

Future<Tk2Store> _store() async {
  SharedPreferences.setMockInitialValues({});
  final store = Tk2Store.forTest();
  await store.load();
  await store.setBroker('Test Agent', '+919000000123');
  return store;
}

void main() {
  setUpAll(_fonts);

  test('areas come only from the chosen city, from the 3rd letter', () async {
    final store = await _store();
    List<String> area(String typed, String city) => tk2PropertyPlaceSuggestions(typed, 'area', city, store);
    expect(area('sa', 'Bengaluru'), isEmpty);
    expect(area('sar', 'Bengaluru'), contains('Sarjapur'));
    expect(area('sar', 'bangalore'), contains('Sarjapur'));
    expect(area('sar', 'Hyderabad'), isNot(contains('Sarjapur')));
    expect(area('sar', ''), isEmpty);
    expect(area('gac', 'Hyderabad'), contains('Gachibowli'));
    expect(area('gac', 'Bengaluru'), isEmpty);
    expect(area('abc', 'Nashik'), isEmpty);
    expect(tk2PropertyPlaceSuggestions('asbl', 'society', 'Bengaluru', store), isEmpty);
    for (final c in cityNames) {
      expect(areasOf(c).toSet().length, areasOf(c).length, reason: c);
    }
  });

  test('review is needed once, only for a house the owner filled in', () async {
    final store = await _store();
    final now = DateTime(2027, 1, 1, 12);
    final at = {'house': now.millisecondsSinceEpoch};
    final house = _sent();
    store.applyListings([house], {}, sentAt: at, now: now);
    expect(store.newOwnerHouses, ['house']);
    store.applyListings([house], {}, sentAt: at, now: now);
    expect(store.newOwnerHouses, ['house'], reason: 'rings once');
    expect(store.needsReview(Tk2Listing.fromJson(house.toJson())), isTrue);
    expect(store.needsReview(Tk2Listing.fromJson(house.copyWith(reviewed: true).toJson())), isFalse);
    expect(store.needsReview(house.copyWith(brokeragePayer: 'Owner')), isFalse);
    expect(store.needsReview(Tk2Listing.example), isFalse);
    // An old one, on a new phone: no ring.
    store.applyListings([house, _sent(id: 'old')], {}, sentAt: {...at, 'old': 1}, now: now);
    expect(store.newOwnerHouses, ['house']);
  });

  testWidgets('owner page: city first, then areas of that city', (tester) async {
    _phone(tester);
    final store = await _store();
    final before = BrokerPropertyScreen.placeSuggestions;
    BrokerPropertyScreen.placeSuggestions = (typed, kind, city) => tk2PropertyPlaceSuggestions(typed, kind, city, store);
    addTearDown(() => BrokerPropertyScreen.placeSuggestions = before);
    await tester.pumpWidget(
      RepaintBoundary(
        key: _view,
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light,
          home: BrokerPropertyScreen(repository: Tk2PropertyRepository(store), showStepLabel: false, askThings: false, firstStage: 3, initialName: 'My house', initialCity: '', heading: 'Your house'),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final city = find.byKey(const ValueKey('property-city'));
    final area = find.byKey(const ValueKey('property-area'));
    expect(tester.getTopLeft(city).dy, lessThan(tester.getTopLeft(find.byKey(const ValueKey('property-flat'))).dy));
    await tester.tap(find.text('Next'));
    await tester.pumpAndSettle();
    expect(find.text('Choose the city'), findsOneWidget);
    await tester.tap(city);
    await tester.pumpAndSettle();
    await shot(tester, '1b-city-list');
    await tester.enterText(find.byKey(const ValueKey('city-search')), 'bangal');
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bengaluru'));
    await tester.pumpAndSettle();
    await tester.enterText(area, 'sar');
    await tester.pumpAndSettle();
    await shot(tester, '1-city-first');
    await tester.tap(find.text('Sarjapur Road'));
    await tester.pumpAndSettle();
    expect(find.text('Sarjapur Road'), findsOneWidget);
    // Another city: the area picked from the first city's list goes away.
    await tester.tap(city);
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const ValueKey('city-search')), 'Nashik');
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('city-other')));
    await tester.pumpAndSettle();
    expect(find.text('Nashik'), findsOneWidget);
    expect(find.text('Sarjapur Road'), findsNothing);
  });

  testWidgets('owner page: the keys choices have a question above them', (tester) async {
    _phone(tester);
    await _store();
    await tester.pumpWidget(
      RepaintBoundary(
        key: _view,
        child: MaterialApp(debugShowCheckedModeBanner: false, theme: AppTheme.light, home: const TkwOwnerKeys(houseId: 'h', brokerName: 'Test Agent')),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Who has the house keys now?'), findsOneWidget);
    await shot(tester, '2-keys');
  });

  testWidgets('owner sends a house: alert, first check, save and share, then just share', (tester) async {
    _phone(tester);
    final rings = <String>[];
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(const MethodChannel('tk2/alert'), (c) async {
      rings.add(c.method);
      return true;
    });
    final store = await _store();
    await tester.pumpWidget(RepaintBoundary(key: _view, child: TrustKeeper2App(store: store, authenticatedWorkspace: true)));
    await tester.pumpAndSettle();
    store.applyListings([_sent()], {}, sentAt: {'house': DateTime.now().millisecondsSinceEpoch});
    await tester.pumpAndSettle();
    expect(rings, ['ring']);
    expect(find.text('Owner sent the house details'), findsOneWidget);
    await shot(tester, '3-alert');
    await tester.tap(find.widgetWithText(FilledButton, 'Check and share'));
    await tester.pumpAndSettle();

    // The button is on screen without scrolling, and above the keyboard.
    final next = find.widgetWithText(FilledButton, 'Next');
    expect(next.hitTestable(), findsOneWidget);
    expect(tester.getBottomLeft(next).dy, lessThanOrEqualTo(844 - 34));
    await shot(tester, '4-button-stays');
    tester.view.viewInsets = const FakeViewPadding(bottom: 336);
    await tester.pumpAndSettle();
    expect(tester.getBottomLeft(next).dy, lessThanOrEqualTo(844 - 336));
    expect(tester.takeException(), isNull);
    tester.view.viewInsets = FakeViewPadding.zero;
    await tester.pumpAndSettle();
    for (var i = 0; i < 3; i++) {
      await tester.tap(next);
      await tester.pumpAndSettle();
    }
    await tester.tap(find.text('Skip for now'));
    await tester.pumpAndSettle();

    // Nobody is assumed: it has to be answered.
    expect(find.text('Who pays the brokerage fee?'), findsOneWidget);
    await tester.tap(find.text('Save and share'));
    await tester.pumpAndSettle();
    expect(find.text('Choose who pays you'), findsOneWidget);
    await tester.tap(find.text('Owner'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('½ month rent'));
    await tester.pumpAndSettle();
    await shot(tester, '5-brokerage');
    await tester.tap(find.text('Save and share'));
    await tester.pumpAndSettle();
    expect(find.text('Share this property'), findsOneWidget);
    await shot(tester, '6-share');
    final saved = store.listing('house')!;
    expect((saved.brokeragePayer, saved.ownerBrokerage, saved.reviewed), ('Owner', 17500, true));

    // Every later share goes straight to the share sheet.
    Navigator.of(tester.element(find.text('Share this property'))).pop();
    await tester.pumpAndSettle();
    expect(find.text('Check and share'), findsNothing);
    final context = tester.element(find.byType(Tk2Shell));
    expect(context.mounted, isTrue);
    expect(store.needsReview(saved), isFalse);
  });

  testWidgets('"Save, share later" keeps the check done and does not share', (tester) async {
    _phone(tester);
    final store = await _store();
    await store.saveNotify(store.notify.turn(Tk2Notify.owners, false));
    await tester.pumpWidget(TrustKeeper2App(store: store, authenticatedWorkspace: true));
    await tester.pumpAndSettle();
    store.applyListings([_sent()], {}, sentAt: {'house': DateTime.now().millisecondsSinceEpoch});
    await tester.pumpAndSettle();
    expect(find.text('Owner sent the house details'), findsNothing, reason: 'turned off in Notifications');
    final router = buildTk2Router(store, authenticatedWorkspace: true);
    addTearDown(router.dispose);
    await tester.pumpWidget(MaterialApp.router(key: UniqueKey(), routerConfig: router));
    await tester.pumpAndSettle();
    router.push('/p/house?d=b');
    await tester.pumpAndSettle();
    await tester.tap(find.text('Check and share'));
    await tester.pumpAndSettle();
    for (var i = 0; i < 4; i++) {
      await tester.tap(find.widgetWithText(FilledButton, 'Next'));
      await tester.pumpAndSettle();
    }
    await tester.tap(find.text('No one'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Save, share later'));
    await tester.pumpAndSettle();
    expect(find.text('Share this property'), findsNothing);
    expect(find.widgetWithText(FilledButton, 'Share'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, 'Share'));
    await tester.pumpAndSettle();
    expect(find.text('Share this property'), findsOneWidget);
  });
}
