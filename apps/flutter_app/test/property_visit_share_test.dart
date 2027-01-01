import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/broker/data/broker_property_repository.dart';
import 'package:trustkeyper/src/features/broker/presentation/property_visit_share.dart';
import 'package:trustkeyper/src/features/payments/data/live_visit_gateway.dart';
import 'package:trustkeyper/src/features/payments/data/visit_site.dart';
import 'package:trustkeyper/src/features/payments/presentation/live_visit_screen.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_access_gate.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_records_screen.dart';
import 'package:trustkeyper/src/features/broker/data/broker_records.dart';
import 'broker_records_test.dart' show property, agreement;
import 'live_visit_screen_test.dart' show VisitFake;

class Listings extends VisitFake {
  final links = <String, LiveRow>{};
  final writes = <LiveRow>[];
  @override
  Future<LiveRow> call(String action, [LiveRow data = const {}]) async {
    if (action == 'my_listings') {
      calls.add(action);
      return {'listings': links.values.toList()};
    }
    if (action == 'publish') {
      writes.add(data);
      final id = data['listingId'] as String;
      if (data['active'] == true) {
        links[id] = data;
      } else {
        links.remove(id);
      }
      return data;
    }
    return super.call(action, data);
  }
}

void main() {
  testWidgets('an available property can be shared, whatever the bank status', (
    tester,
  ) async {
    for (final row in [
      ('verified', '', true),
      ('pending', '', true),
      ('verified', 'active', false),
      ('verified', 'draft', false),
      ('verified', 'terminated', true),
    ]) {
      final record = brokerPropertyRecords(
        [property('home')],
        [if (row.$2.isNotEmpty) agreement('r', 'home', status: row.$2)],
      ).single;
      await tester.pumpWidget(
        MaterialApp(
          home: BrokerAccess(
            bank: {'state': row.$1},
            refresh: () async {},
            readBank: () async {},
            child: BrokerPropertyRecordScreen(
              record: record,
              onOpenAgreement: (_) {},
              onPhotoChecks: (_, _) {},
              onPerson: (_) {},
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.text('Share with tenant'),
        row.$3 ? findsOneWidget : findsNothing,
      );
    }
  });

  test('public preview omits private address and property agent label', () {
    final button = PropertyVisitButton.saved(
      BrokerProperty(
        id: 'p',
        name: 'Private label',
        address: 'Flat 99',
        flat: '99',
        rooms: '2 BHK',
        floor: 1,
        totalFloors: 2,
        furnishing: 'Furnished',
        area: 'Green Park',
        city: 'Delhi',
      ),
    );
    expect(button.suggestion, '2 BHK · Green Park · Delhi');
    expect(propertyVisitPrefix('a', 'p'), isNot(propertyVisitPrefix('b', 'p')));
  });
  testWidgets('payments can show receipts without loading the link manager', (
    tester,
  ) async {
    final fake = Listings()..state = '';
    await tester.pumpWidget(
      MaterialApp(
        home: LiveVisitScreen(
          session: fake,
          embedded: true,
          historyOnly: true,
          listingId: '',
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(fake.calls, contains('history'));
    expect(fake.calls, isNot(contains('my_listings')));
    expect(find.text('Create visit link'), findsNothing);
    expect(find.text('My active visit links'), findsNothing);
  });
  testWidgets('share a property, reopen, edit fee, close and replace link', (
    tester,
  ) async {
    final fake = Listings();
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) => Scaffold(
            body: TextButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => PropertyVisitShare(
                    gateway: fake,
                    source: 'property/private-record',
                    suggestion: '2 BHK · Delhi',
                  ),
                ),
              ),
              child: const Text('Open'),
            ),
          ),
        ),
      ),
    );
    Future<void> tap(String label) async {
      final finder = find.text(label).last;
      await tester.ensureVisible(finder);
      await tester.tap(finder);
      await tester.pumpAndSettle();
    }

    Future<void> amount(String value) async {
      await tester.enterText(find.byType(TextField).last, value);
      await tester.pumpAndSettle();
    }

    await tap('Open');
    await amount('9');
    await tap('Create visit link');
    expect(fake.writes, isEmpty);
    await amount('0');
    await tap('Create visit link');
    final id = fake.links.keys.single;
    expect(visitLink(id).host, 'trustkeyper.com');
    expect(id, isNot(contains('private-record')));
    expect(fake.links[id]!['title'], '2 BHK · Delhi');
    expect(find.text('Copy tenant link'), findsOneWidget);
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tap('Open');
    expect(find.text('Free visit'), findsOneWidget);
    await tap('Edit title or fee');
    await amount('10');
    await tap('Update visit link');
    expect(fake.links.keys.single, id);
    expect(fake.links[id]!['fee'], 10);
    // The background progress indicator remains animated while the dialog is open.
    await tester.tap(find.text('Close visit link'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 350));
    await tap('Close link');
    expect(fake.links, isEmpty);
    await tap('Open');
    await amount('10');
    await tap('Create visit link');
    expect(fake.links.keys.single, isNot(id));
  });
}
