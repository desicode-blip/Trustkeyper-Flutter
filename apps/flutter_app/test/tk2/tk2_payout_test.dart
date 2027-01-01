import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:qr_flutter/qr_flutter.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/tk2_payout.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

/// A PNG of a QR holding [text], with a white border, like a screenshot.
List<int> qrPng(String text, {bool inverted = false}) {
  final qr = QrImage(QrCode.fromData(data: text, errorCorrectLevel: QrErrorCorrectLevel.M));
  const scale = 8, quiet = 4;
  final size = (qr.moduleCount + quiet * 2) * scale;
  final white = img.ColorRgb8(255, 255, 255), black = img.ColorRgb8(0, 0, 0);
  final image = img.Image(width: size, height: size)..clear(inverted ? black : white);
  for (var y = 0; y < qr.moduleCount; y++) {
    for (var x = 0; x < qr.moduleCount; x++) {
      if (!qr.isDark(y, x)) continue;
      img.fillRect(
        image,
        x1: (x + quiet) * scale,
        y1: (y + quiet) * scale,
        x2: (x + quiet + 1) * scale - 1,
        y2: (y + quiet + 1) * scale - 1,
        color: inverted ? white : black,
      );
    }
  }
  return img.encodePng(image);
}

Future<void> tapText(WidgetTester tester, String text) async {
  await tester.scrollUntilVisible(find.text(text), 200, scrollable: find.byType(Scrollable).first);
  await tester.tap(find.text(text));
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  group('checks', () {
    test('account number', () {
      expect(tk2AccountNumberError(''), isNotNull);
      expect(tk2AccountNumberError('12345678'), isNotNull);
      expect(tk2AccountNumberError('1234567890123456789'), isNotNull);
      expect(tk2AccountNumberError('000000000000'), isNotNull);
      expect(tk2AccountNumberError('50100123456789'), isNull);
    });

    test('IFSC', () {
      expect(tk2IfscError('HDFC000123'), contains('you have 10'));
      expect(tk2IfscError('HDFC1001234'), contains('0 (zero)'));
      expect(tk2IfscError('HDFC0001234'), isNull);
      expect(tk2IfscError('SBIN00ABC12'), isNull);
    });

    test('UPI ID', () {
      expect(tk2UpiError('ravi.kumar'), contains('@'));
      expect(tk2UpiError('ravi kumar@ybl'), isNotNull);
      expect(tk2UpiError('@ybl'), isNotNull);
      expect(tk2UpiError('9876543210@ybl'), isNull);
      expect(tk2UpiError('ravi.kumar-1@okhdfcbank'), isNull);
    });

    test('name looks like the property agent', () {
      expect(tk2SameName('RAVI KUMAR', 'Ravi Kumar'), isTrue);
      expect(tk2SameName('Kumar Realty', 'Ravi Kumar'), isTrue);
      expect(tk2SameName('Suresh Reddy', 'Ravi Kumar'), isFalse);
    });
  });

  group('UPI QR', () {
    test('reads pa, pn and a fixed amount', () {
      final q = tk2ParseUpiQr('upi://pay?pa=Ravi.Kumar@OKHDFCBANK&pn=Ravi%20Kumar&am=500.00&cu=INR')!;
      expect(q.upiId, 'ravi.kumar@okhdfcbank');
      expect(q.name, 'Ravi Kumar');
      expect(q.fixedAmount, isTrue);
      expect(tk2ParseUpiQr('UPI://PAY?pn=Shop&pa=shop@ybl')!.fixedAmount, isFalse);
    });

    test('other QRs are not UPI', () {
      expect(tk2ParseUpiQr('https://trustkeyper.com'), isNull);
      expect(tk2ParseUpiQr('upi://pay?pn=No ID'), isNull);
      expect(tk2ParseUpiQr('upi://pay?pa=not-an-id'), isNull);
    });

    test('decodes a QR picture (and a white-on-black one)', () async {
      const text = 'upi://pay?pa=ravi@ybl&pn=Ravi%20Kumar&cu=INR';
      expect(await tk2ReadQr(Uint8List.fromList(qrPng(text))), text);
      expect(await tk2ReadQr(Uint8List.fromList(qrPng(text, inverted: true))), text);
      final blank = img.encodePng(img.Image(width: 200, height: 200)..clear(img.ColorRgb8(255, 255, 255)));
      expect(await tk2ReadQr(Uint8List.fromList(blank)), isNull);
      expect(await tk2ReadQr(Uint8List.fromList([1, 2, 3])), isNull);
    });
  });

  group('saved ways', () {
    Map<String, dynamic> bank(String id, String n) => {
      'id': id,
      'type': 'bank',
      'accountNumber': n,
      'ifsc': 'HDFC0001234',
      'bank': 'HDFC Bank',
      'holder': 'Ravi',
    };
    Map<String, dynamic> upi(String id) => {'id': id, 'type': 'upi', 'upiId': 'ravi@ybl'};

    test('first one is main; removing main picks the next', () {
      var p = Tk2Payout.of(const {});
      expect(p.summary, startsWith('Not added'));
      p = p.put(Tk2PayoutMethod(upi('u')));
      p = p.put(Tk2PayoutMethod(bank('b', '50100123456789')));
      expect(p.primary, 'u');
      expect(p.summary, 'UPI · ravi@ybl');
      p = Tk2Payout.of(p.json());
      expect(p.methods.map((m) => m.id), ['u', 'b']);
      p = p.withPrimary('b');
      final j = p.json();
      expect(j['bankName'], 'HDFC Bank');
      expect(j['bankAccountLast4'], '6789');
      p = Tk2Payout.of(j);
      expect(p.methods.first.id, 'b');
      expect(p.summary, 'HDFC Bank · ending 6789');
      p = p.remove('b');
      expect(p.primary, 'u');
      p = p.remove('u');
      expect(p.methods, isEmpty);
      expect(p.json()['bankAccountLast4'], '');
    });

    test('duplicates are found, but not the one being edited', () {
      final p = Tk2Payout.of(const {}).put(Tk2PayoutMethod(bank('b', '50100123456789')));
      expect(p.duplicate(bank('new', '50100123456789'), ''), isNotNull);
      expect(p.duplicate(bank('b', '50100123456789'), 'b'), isNull);
      expect(p.duplicate(bank('new', '50100123456780'), ''), isNull);
    });
  });

  group('screens', () {
    Future<Tk2Store> open(WidgetTester tester) async {
      tester.view.physicalSize = const Size(1179, 2556);
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      final store = Tk2Store.forTest()..brokerName = 'Ravi Kumar';
      await tester.pumpWidget(MaterialApp(home: Tk2PayoutScreen(store: store)));
      return store;
    }

    testWidgets('empty page offers bank, UPI ID and QR inside the safe panel', (tester) async {
      await open(tester);
      expect(find.text('Your details are safe'), findsOneWidget);
      expect(find.textContaining('only for you'), findsNothing);
      expect(find.byKey(const ValueKey('payout-bank')), findsOneWidget);
      expect(find.byKey(const ValueKey('payout-upi')), findsOneWidget);
      expect(find.byKey(const ValueKey('payout-qr')), findsOneWidget);
    });

    testWidgets('bank: errors in place, IFSC fills the bank, saved as main', (tester) async {
      final store = Tk2Store.forTest()..brokerName = 'Ravi Kumar';
      tester.view.physicalSize = const Size(1179, 2556);
      tester.view.devicePixelRatio = 3;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) =>
                Tk2BankForm(store: store, lookup: (code) async => code == 'HDFC0001234' ? (bank: 'HDFC Bank', branch: 'Kondapur', city: 'Hyderabad') : null),
          ),
        ),
      );
      await tapText(tester, 'Save bank account');
      await tester.pump();
      expect(find.text('Type your account number'), findsOneWidget);
      expect(find.text('Type the IFSC code'), findsOneWidget);

      await tester.enterText(find.byKey(const ValueKey('bank-number')), '50100123456789');
      await tester.enterText(find.byKey(const ValueKey('bank-again')), '50100123456780');
      await tester.enterText(find.byKey(const ValueKey('bank-ifsc')), 'hdfc0009999');
      await tester.pump();
      expect(find.text('No bank branch has this IFSC. Check it on your cheque book or passbook.'), findsOneWidget);
      await tester.enterText(find.byKey(const ValueKey('bank-ifsc')), 'hdfc0001234');
      await tester.pump();
      expect(find.byKey(const ValueKey('ifsc-found')), findsOneWidget);
      expect(find.text('Kondapur, Hyderabad'), findsOneWidget);
      await tapText(tester, 'Save bank account');
      await tester.pump();
      expect(find.text('Does not match the number above'), findsOneWidget);
      await tester.enterText(find.byKey(const ValueKey('bank-again')), '50100123456789');
      await tapText(tester, 'Save bank account');
      await tester.pumpAndSettle();
      final p = Tk2Payout.of(store.account);
      expect(p.methods.single.ifsc, 'HDFC0001234');
      expect(p.methods.single.bank, 'HDFC Bank');
      expect(p.methods.single.holder, 'Ravi Kumar');
      expect(p.primary, p.methods.single.id);
      expect(store.account['bankAccountLast4'], '6789');
    });

    testWidgets('UPI from a QR: pre-filled, amount note, saved', (tester) async {
      final store = Tk2Store.forTest()..brokerName = 'Ravi Kumar';
      await tester.pumpWidget(
        MaterialApp(
          home: Tk2UpiForm(store: store, fromQr: (upiId: 'ravi@ybl', name: 'RAVI KUMAR', fixedAmount: true)),
        ),
      );
      expect(find.text('Check your UPI ID'), findsOneWidget);
      expect(find.textContaining('fixed amount'), findsOneWidget);
      await tapText(tester, 'Save UPI ID');
      await tester.pumpAndSettle();
      final m = Tk2Payout.of(store.account).methods.single;
      expect(m.upiId, 'ravi@ybl');
      expect(m.fromQr, isTrue);
    });

    testWidgets('saved ways show main, make main and remove', (tester) async {
      final store = await open(tester);
      await tk2SavePayout(
        store,
        Tk2Payout.of(const {})
            .put(Tk2PayoutMethod(const {'id': 'u', 'type': 'upi', 'upiId': 'ravi@ybl'}))
            .put(
              Tk2PayoutMethod(const {
                'id': 'b',
                'type': 'bank',
                'accountNumber': '50100123456789',
                'ifsc': 'HDFC0001234',
                'bank': 'HDFC Bank',
                'holder': 'Ravi Kumar',
              }),
            ),
      );
      await tester.pump();
      expect(find.text('Main · money comes here'), findsOneWidget);
      expect(find.text('Savings · •••• 6789'), findsOneWidget);
      expect(find.textContaining('50100123456789'), findsNothing);

      await tester.tap(find.byKey(const ValueKey('payout-menu-b')));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Make it my main'));
      await tester.pumpAndSettle();
      expect(Tk2Payout.of(store.account).primary, 'b');

      await tester.tap(find.byKey(const ValueKey('payout-menu-b')));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Remove'));
      await tester.pumpAndSettle();
      expect(find.textContaining('Money will go to UPI · ravi@ybl'), findsOneWidget);
      await tester.tap(find.widgetWithText(TextButton, 'Remove'));
      await tester.pumpAndSettle();
      expect(Tk2Payout.of(store.account).methods.single.id, 'u');
    });
  });
}
