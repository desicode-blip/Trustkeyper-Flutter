import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/core/media/cheque_reader.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_onboarding.dart';
import 'package:trustkeyper/src/features/payments/presentation/broker_payout_card.dart';
import 'package:trustkeyper/src/tk2/tk2_payout.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

import 'package:trustkeyper/src/features/payments/presentation/broker_bank_summary.dart';

void main() {
  testWidgets(
    'submission displays progress and disables repeated submissions',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: BrokerPayoutCard(
                startEditing: true,
                status: const {'state': 'new'},
                busy: true,
                register: (_) {},
                submit: (_) => fail('Submitted twice'),
                refresh: () {},
              ),
            ),
          ),
        ),
      );
      expect(find.text('Submitting…'), findsOneWidget);
      expect(find.textContaining('do not submit again'), findsOneWidget);
      expect(
        tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
        isNull,
      );
    },
  );

  test('pending and legacy verification replies give safe next steps', () {
    expect(
      const BankStatus({
        'state': 'pending',
        'reason': 'Refresh later.',
      }).message,
      'Refresh later.',
    );
    const old = BankStatus({
      'state': 'review',
      'reason':
          'Razorpay did not return one settlement bank account. Contact TrustKeyper to check the link.',
    });
    expect(old.message, contains('Do not register again'));
    expect(old.verified || old.canReplace, isFalse);
  });

  Map<String, dynamic>? sent, changed;
  Widget page(String state) => MaterialApp(
    home: Scaffold(
      body: SingleChildScrollView(
        child: SizedBox(
          width: 320,
          child: BrokerPayoutCard(
            key: ValueKey(state),
            status: {'state': state, 'canEdit': state == 'verified'},
            changeBank: (data) => changed = data,
            busy: false,
            refresh: () {},
            register: (_) {},
            submit: (data) => sent = data,
          ),
        ),
      ),
    ),
  );

  testWidgets(
    'Only approved property agents without an active application see bank fields',
    (tester) async {
      for (final state in [
        'register',
        'profile',
        'pending',
        'verified',
        'paused',
        'review',
      ]) {
        await tester.pumpWidget(page(state));
        expect(find.text('IFSC'), findsNothing);
        expect(find.text('Submit for verification'), findsNothing);
        if (state == 'verified') {
          expect(find.text('Payouts verified'), findsOneWidget);
          expect(find.text('Check payout status'), findsNothing);
        }
      }
    },
  );

  testWidgets(
    'Payments shows a distinct status, edit and refresh for each outcome',
    (tester) async {
      var edits = 0, refreshes = 0;
      for (final entry in {
        'new': 'Bank account needed',
        'verified': 'Verified',
        'pending': 'Verification pending',
        'changing': 'Bank update pending',
        'error': 'Status unavailable',
        'sending': 'Submission unconfirmed',
        'review': 'Review required',
        'unconfirmed': 'Registration unresolved',
        'correction': 'Registration failed',
        'rejected': 'Verification failed',
      }.entries) {
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SizedBox(
                width: 300,
                child: BrokerBankSummary(
                  bank: {
                    'state': entry.key,
                    'last2': '99',
                    if (entry.key == 'correction') 'reason': 'Check your IFSC.',
                  },
                  open: () => edits++,
                  refresh: () => refreshes++,
                ),
              ),
            ),
          ),
        );
        expect(find.text(entry.value), findsOneWidget);
        if (entry.key == 'correction') {
          expect(find.text('Check your IFSC.'), findsOneWidget);
        }
        if (entry.key == 'verified') {
          expect(find.text('Refresh status'), findsNothing);
        } else if (entry.key != 'new') {
          await tester.tap(find.text('Refresh status'));
          await tester.pump();
        }
        await tester.tap(
          find.text(
            entry.key == 'new' ? 'Add bank account' : 'Edit bank account',
          ),
        );
        await tester.pump();
      }
      expect(edits, 10);
      expect(refreshes, 8);
    },
  );

  testWidgets('An unresolved request cannot silently create another account', (
    tester,
  ) async {
    await tester.pumpWidget(page('unconfirmed'));
    await tester.tap(find.text('Edit bank account'));
    await tester.pumpAndSettle();
    expect(find.text('Call TrustKeyper'), findsOneWidget);
    expect(find.text('Submit for verification'), findsNothing);
    expect(find.byType(TextFormField), findsNothing);
  });

  testWidgets(
    'Matched pending and rejected banks use replacement, not registration',
    (tester) async {
      for (final state in ['pending', 'rejected']) {
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: BrokerPayoutCard(
                  key: ValueKey(state),
                  status: {'state': state, 'canEdit': true},
                  busy: false,
                  refresh: () {},
                  submit: (_) => fail('duplicate registration'),
                  changeBank: (_) {},
                  register: (_) {},
                  startEditing: true,
                ),
              ),
            ),
          ),
        );
        expect(find.text('Verify new bank account'), findsOneWidget);
        expect(find.byType(TextFormField), findsNWidgets(4));
        expect(find.text('Submit for verification'), findsNothing);
      }
    },
  );

  testWidgets('Edits require confirmation and do not resubmit PAN or email', (
    tester,
  ) async {
    await tester.pumpWidget(page('verified'));
    await tester.tap(find.text('Edit bank account'));
    await tester.pumpAndSettle();
    final fields = find.byType(TextFormField);
    expect(fields, findsNWidgets(4));
    const values = [
      'Example Agent',
      '000000000099',
      '000000000099',
      'zzzz0000000',
    ];
    for (var i = 0; i < values.length; i++) {
      await tester.enterText(fields.at(i), values[i]);
    }
    final action = find.text('Verify new bank account');
    await tester.ensureVisible(action);
    await tester.pumpAndSettle();
    await tester.tap(action);
    await tester.pumpAndSettle();
    expect(changed, isNull);
    await tester.ensureVisible(find.byType(Checkbox));
    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    await tester.ensureVisible(action);
    await tester.tap(action);
    await tester.pumpAndSettle();
    expect(changed?['ifsc'], 'ZZZZ0000000');
    expect(changed?.containsKey('pan'), false);
    expect(changed?.containsKey('email'), false);
    expect(sent, isNull);
  });

  testWidgets('Confirmation and consent required before submission', (
    tester,
  ) async {
    await tester.pumpWidget(page('new'));
    await tester.ensureVisible(find.text('Bank'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bank'));
    await tester.pumpAndSettle();
    expect(find.text('Individual PAN'), findsNothing);
    expect(
      tester
          .widgetList<TextField>(find.byType(TextField))
          .where((field) => field.obscureText),
      hasLength(2),
    );
    final fields = find.byType(TextFormField);
    const values = [
      'Example Agent',
      'broker@example.org',
      '000000000099',
      '000000000098',
      'zzzz0000000',
    ];
    for (var i = 0; i < values.length; i++) {
      await tester.enterText(fields.at(i), values[i]);
    }
    final submit = find.text('Submit for verification');
    Future<void> send() async {
      await tester.pumpAndSettle();
      await tester.ensureVisible(submit);
      await tester.pumpAndSettle();
      await tester.tap(submit);
      await tester.pumpAndSettle();
    }

    await send();
    expect(sent, isNull);
    expect(find.text('Numbers are not the same. Check again.'), findsOneWidget);
    await tester.enterText(fields.at(3), values[2]);
    await send();
    expect(sent, isNull);
    await tester.ensureVisible(find.byType(Checkbox));
    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    await send();
    expect(sent?['consent'], true);
    expect(sent?['ifsc'], 'ZZZZ0000000');
    expect(sent?.containsKey('pan'), false);
  });

  group('cheque, name, IFSC and UPI', () {
    late Tk2Store store;
    Map<String, dynamic>? submitted;
    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      submitted = null;
      store = Tk2Store.brokerSession('b1');
      await store.setBroker('Asha Rao', '+919000000123');
      Tk2Payout.live = store;
      takeOnboardingPhoto = ({required camera, front = false}) async =>
          Uint8List.fromList([1, 2, 3]);
    });
    tearDown(() => Tk2Payout.live = null);

    void phoneReads(List<String>? lines) => TestDefaultBinaryMessengerBinding
        .instance
        .defaultBinaryMessenger
        .setMockMethodCallHandler(
          const MethodChannel('tk2/cheque'),
          (_) async => lines ?? (throw MissingPluginException()),
        );

    Widget card(Map<String, dynamic> status, {bool busy = false}) =>
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: BrokerPayoutCard(
                status: status,
                busy: busy,
                legalName: 'Asha Rao',
                email: 'asha@example.org',
                upiStore: store,
                lookup: (code) async => code == 'SBIN0020154'
                    ? (bank: 'SBI', branch: 'Gachibowli', city: 'Hyderabad')
                    : null,
                refresh: () {},
                register: (_) {},
                submit: (data) => submitted = data,
              ),
            ),
          ),
        );

    Future<void> tap(WidgetTester tester, Finder what) async {
      await tester.ensureVisible(what);
      await tester.pumpAndSettle();
      await tester.tap(what);
      await tester.pumpAndSettle();
    }

    Future<void> addCheque(WidgetTester tester) async {
      await tap(tester, find.text('Upload cancelled cheque'));
      await tap(tester, find.text('Take photo'));
    }

    testWidgets('a cheque fills the form, and the number is typed once more', (
      tester,
    ) async {
      phoneReads([
        'STATE BANK OF INDIA',
        'IFSC SBINO020154',
        'A/C No. 30214589 7766',
        'Asha Rao',
      ]);
      await tester.pumpWidget(card(const {'state': 'new'}));
      await addCheque(tester);
      expect(find.text('Cheque added'), findsOneWidget);
      expect(find.text('302145897766'), findsOneWidget);
      expect(find.text('Found: SBI, Gachibowli branch'), findsOneWidget);
      await tap(tester, find.byType(Checkbox));
      await tap(tester, find.text('Submit for verification'));
      expect(submitted, isNull);
      await tester.enterText(find.byType(TextFormField).at(3), '302145897766');
      await tap(tester, find.text('Submit for verification'));
      expect(submitted?['number'], '302145897766');
      expect(submitted?['ifsc'], 'SBIN0020154');
    });

    testWidgets('an unreadable cheque or old phone leads to typing', (
      tester,
    ) async {
      phoneReads(['blurred']);
      await tester.pumpWidget(card(const {'state': 'new'}));
      await addCheque(tester);
      expect(find.textContaining('We could not read it.'), findsOneWidget);
      phoneReads(null);
      await tap(tester, find.byTooltip('Take the cheque photo again'));
      await tap(tester, find.text('Take photo'));
      expect(find.textContaining('cannot read cheques'), findsOneWidget);
    });

    testWidgets('unknown IFSC and another name stop the submission', (
      tester,
    ) async {
      await tester.pumpWidget(card(const {'state': 'new'}));
      await tap(tester, find.text('Bank'));
      const values = [
        'Ravi Kumar',
        'a@example.org',
        '302145897766',
        '302145897766',
        'SBIN0099999',
      ];
      for (final (i, v) in values.indexed) {
        await tester.enterText(find.byType(TextFormField).at(i), v);
      }
      await tester.pumpAndSettle();
      expect(find.textContaining('IFSC not found'), findsOneWidget);
      await tester.enterText(find.byType(TextFormField).at(4), 'SBIN0020154');
      await tester.pumpAndSettle();
      await tap(tester, find.byType(Checkbox));
      await tap(tester, find.text('Submit for verification'));
      expect(submitted, isNull);
      await tap(tester, find.text('Yes, it is right'));
      await tap(tester, find.text('Submit for verification'));
      expect(submitted?['name'], 'Ravi Kumar');
    });

    testWidgets('a refused bank keeps what was typed', (tester) async {
      await tester.pumpWidget(card(const {'state': 'new'}));
      await tap(tester, find.text('Bank'));
      await tester.enterText(find.byType(TextFormField).at(4), 'SBIN0020154');
      await tester.pumpWidget(card(const {'state': 'new'}, busy: true));
      await tester.pumpWidget(card(const {'state': 'correction'}));
      await tester.pumpAndSettle();
      expect(find.text('Bank could not confirm'), findsOneWidget);
      await tap(tester, find.text('Check details'));
      expect(find.text('SBIN0020154'), findsOneWidget);
    });

    testWidgets(
      'UPI can be added with or without a bank, and promises nothing',
      (tester) async {
        await tester.pumpWidget(card(const {'state': 'new'}));
        await tap(tester, find.text('UPI'));
        await tester.enterText(
          find.byKey(const ValueKey('upi-id')),
          'asha@ybl',
        );
        await tap(tester, find.text('Save UPI ID'));
        await tester.pumpAndSettle(const Duration(seconds: 5));
        expect(Tk2Payout.of(store.account).upi?.upiId, 'asha@ybl');
        expect(find.text(tk2UpiLater), findsOneWidget);
        expect(find.text('Upload cancelled cheque'), findsOneWidget);
        await tester.pumpWidget(card(const {'state': 'verified'}));
        await tester.pumpAndSettle();
        expect(find.text('Payouts verified'), findsOneWidget);
        expect(find.text('asha@ybl'), findsOneWidget);
        expect(find.text(tk2UpiSpare), findsOneWidget);
      },
    );

    testWidgets('a QR of someone else asks first, a blurred one says so', (
      tester,
    ) async {
      var text = 'upi://pay?pa=rk@okaxis&pn=R K ENTERPRISES' as String?;
      await tester.pumpWidget(
        MaterialApp(
          home: Tk2UpiForm(store: store, pickQr: (_) async => tk2QrPick(text)),
        ),
      );
      await tap(tester, find.byKey(const ValueKey('upi-qr')));
      expect(find.text('QR code added'), findsOneWidget);
      expect(find.text('rk@okaxis'), findsOneWidget);
      await tap(tester, find.text('Save UPI ID'));
      expect(Tk2Payout.of(store.account).methods, isEmpty);
      expect(find.text('Yes, use it'), findsOneWidget);
      text = null;
      await tap(tester, find.byKey(const ValueKey('upi-qr')));
      expect(find.text('Could not read the QR'), findsOneWidget);
      expect(find.text('Take photo again'), findsOneWidget);
    });

    test('cheque text: only a sure account number is used', () {
      expect(
        parseCheque([
          'HDFC0001234',
          'A/C',
          '5010 0123 4567 89',
          '"000123" 500240012: 123456" 10',
        ]),
        (number: '50100123456789', ifsc: 'HDFC0001234'),
      );
      expect(parseCheque(['50100123456789', '60200123456780']).number, isNull);
      expect(
        parseCheque(['Phone 04023456789', 'MICR 500240012']).number,
        isNull,
      );
      expect(parseCheque(['PLEASE SIGN ABOVE THIS LINE']).ifsc, isNull);
    });
  });
}
