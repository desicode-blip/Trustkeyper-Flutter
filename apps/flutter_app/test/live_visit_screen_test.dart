import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/features/broker/data/private_documents.dart';
import 'package:trustkeyper/src/features/payments/data/live_visit_gateway.dart';
import 'package:trustkeyper/src/features/payments/presentation/live_visit_screen.dart';

class VisitFake extends LiveVisitGateway {
  VisitFake({this.broker = true}) : super(broker ? 'broker' : 'tenant');
  final bool broker;
  String state = 'booked';
  final calls = <String>[];
  bool earlier = false;
  bool captured = true;

  @override
  Future<LiveRow?> pending() async =>
      earlier ? {'listingId': 'home', 'requestId': 'previous'} : null;

  @override
  Future<Map<String, String>> checkout(LiveRow options) async => {
    'paymentId': 'synthetic',
    'signature': 'callback',
  };

  @override
  Future<LiveRow> call(String action, [LiveRow data = const {}]) async {
    calls.add(action);
    switch (action) {
      case 'bank_status':
        expect(data['preferSaved'], isTrue);
        return {'state': 'verified'};
      case 'my_listings':
        return {'listings': []};
      case 'listing':
        return {'isBroker': broker, 'title': 'Blue house', 'fee': 10};
      case 'history':
        return {
          'visits': [
            if (state.isNotEmpty)
              {
                'visitId': 'v1',
                'listingId': 'home',
                'title': 'Blue house',
                'at': 1800000000000,
                'status': state,
                'fee': 10,
              },
          ],
        };
      case 'receipt':
        expect(data['visitId'], 'v1');
        return {
          'id': 'v1',
          'listingTitle': 'Blue house',
          'isBroker': broker,
          'at': 1800000000000,
          'amountPaise': 1000,
          'status': state,
          'paymentStatus': 'captured',
          'refundStatus': 'not_required',
          'settlementStatus': 'not_due',
          if (!broker && state == 'booked') 'code': '0123',
        };
      case 'complete':
        expect(data['code'], '0123');
        state = 'done';
        return {'result': 'done'};
      case 'confirm':
        throw const DocumentFailure('Unable to confirm');
      case 'status':
        expect(data['paymentId'] ?? data['requestId'], anyOf('v1', 'previous'));
        return {
          'id': 'v1',
          'amountPaise': 1000,
          'currency': 'INR',
          'mode': 'live',
          'state': captured ? 'captured' : 'ready',
          if (captured) 'visit': {'id': 'v1', 'customerUid': uid},
        };
      default:
        throw StateError(action);
    }
  }
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));
  Future<void> start(WidgetTester tester, VisitFake fake) async {
    await tester.pumpWidget(
      MaterialApp(
        home: LiveVisitScreen(
          listingId: fake.broker ? '' : 'home',
          embedded: true,
          session: fake,
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets(
    'property agent sees a booked visit without a creation form and enters the tenant code',
    (tester) async {
      final fake = VisitFake()..state = '';
      await start(tester, fake);
      expect(find.textContaining('Open Properties'), findsOneWidget);
      expect(find.text('Create visit link'), findsNothing);
      expect(find.text('Property name'), findsNothing);
      expect(find.text('Enter visit code'), findsNothing);
      fake.state = 'booked';
      await tester.tap(find.text('Refresh my visits'));
      await tester.pumpAndSettle();
      expect(find.text('Blue house'), findsOneWidget);
      await tester.tap(find.text('Enter visit code'));
      await tester.pumpAndSettle();
      expect(find.textContaining('0123'), findsNothing);
      await tester.enterText(find.byType(TextField), '0123');
      await tester.tap(find.text('Confirm visit'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 350));
      await tester.tap(find.text('Confirm'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Visit · done'), findsOneWidget);
      expect(fake.calls.where((v) => v == 'bank_status'), hasLength(1));
      expect(fake.calls.where((v) => v == 'complete'), hasLength(1));
    },
  );

  testWidgets('a returning tenant can see a code without another payment', (
    tester,
  ) async {
    final fake = VisitFake(broker: false);
    await start(tester, fake);
    expect(find.textContaining('and book'), findsNothing);
    await tester.tap(find.text('View visit code'));
    await tester.pumpAndSettle();
    expect(find.textContaining('0123', findRichText: true), findsOneWidget);
    expect(find.text('Confirm visit'), findsNothing);
  });

  testWidgets('pending checkout recovers before opening a new booking', (
    tester,
  ) async {
    final fake = VisitFake(broker: false)..earlier = true;
    await start(tester, fake);
    expect(fake.calls, ['status', 'receipt']);
    expect(find.textContaining('0123', findRichText: true), findsOneWidget);
    expect(find.textContaining('and book'), findsNothing);
  });

  testWidgets('closed visit cannot trigger code entry', (tester) async {
    final fake = VisitFake()..state = 'cancelled';
    await start(tester, fake);
    await tester.scrollUntilVisible(
      find.textContaining('cancelled'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.textContaining('cancelled'));
    await tester.pumpAndSettle();
    expect(find.textContaining('no visit code'), findsOneWidget);
    expect(find.text('Confirm visit'), findsNothing);
  });

  test(
    'callback failure only recovers the original captured payment',
    () async {
      final fake = VisitFake(broker: false);
      const row = {'id': 'v1', 'amountPaise': 1000};
      final receipt = await fake.confirmCheckout(row, {});
      expect(receipt['id'], 'v1');
      expect(fake.calls, ['confirm', 'status', 'receipt']);
      fake.calls.clear();
      fake.captured = false;
      await expectLater(
        fake.confirmCheckout(row, {}),
        throwsA(isA<DocumentFailure>()),
      );
      expect(fake.calls, ['confirm', 'status']);
    },
  );
}
