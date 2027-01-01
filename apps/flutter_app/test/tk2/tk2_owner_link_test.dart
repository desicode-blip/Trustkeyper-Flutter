import 'dart:convert';
import 'dart:typed_data';

import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/features/broker/data/private_documents.dart';
import 'package:trustkeyper/src/tk2/tk2_cloud.dart';
import 'package:trustkeyper/src/tk2/tk2_invite.dart';
import 'package:trustkeyper/src/tk2/tk2_link.dart';
import 'package:trustkeyper/src/tkweb/tkweb_app.dart';
import 'package:trustkeyper/src/tkweb/tkweb_owner.dart';
import 'package:trustkeyper/src/tkweb/tkweb_session.dart';

void main() {
  test(
    'owner upload errors separate access, connectivity and file issues without exposing details',
    () {
      String message(String code) => tkwSubmitError(
        FirebaseException(
          plugin: 'firebase_storage',
          code: code,
          message: 'sensitive detail',
        ),
      );
      expect(message('unauthorized'), contains('invited account'));
      expect(message('unauthenticated'), contains('sign in'));
      expect(message('retry-limit-exceeded'), contains('connection'));
      expect(message('unknown'), contains('photo upload'));
      expect(message('unauthorized'), isNot(contains('JPG')));
      expect(
        tkwSubmitError(StateError('sensitive detail')),
        isNot(contains('sensitive detail')),
      );
    },
  );

  test(
    'listing photo validation matches Storage size and type restrictions',
    () {
      Tk2Cloud.validateListingPhoto(Uint8List(10 * 1024 * 1024), 'image/jpeg');
      for (final bytes in [
        Uint8List(0),
        Uint8List.fromList(utf8.encode('%PDF-')),
        Uint8List(10 * 1024 * 1024 + 1),
      ]) {
        expect(
          () => Tk2Cloud.validateListingPhoto(bytes, null),
          throwsA(
            isA<FormatException>().having(
              tkwSubmitError,
              'action',
              contains(
                bytes.length > 10 * 1024 * 1024 ? '10 MB' : 'valid photo',
              ),
            ),
          ),
        );
      }
    },
  );

  test('links made by the demo phone are recognised, backend links are not', () {
    expect(tkwPayloadLink('owner-${tk2Base32(jsonEncode({'bn': 'Aman', 'h': ''}))}'), isTrue);
    expect(tkwPayloadLink('p-abc'), isTrue);
    expect(tkwPayloadLink('deal-abc'), isTrue);
    expect(tkwPayloadLink('i-abcdefghijklmnopqrst'), isFalse);
    expect(tkwPayloadLink('l-abc'), isFalse);
    expect(tkwPayloadLink(''), isFalse);
  });

  test('a link already sent to an owner decodes to the property agent name', () {
    const fragment = 'owner-pmrge3rchirec3lbnyrcyitiei5cevdfon2hi5duej6q';
    final j = jsonDecode(tk2Base32Decode(fragment.substring(6))) as Map<String, dynamic>;
    expect(j['bn'], isA<String>());
  });

  test('owner details text for WhatsApp names the owner and the keys', () {
    final text = tkwOwnerDetailsText(null, {'keys': 'Watchman', 'keyName': 'Ravi', 'keyPhone': '+91 98765 43210'}, 'Sita', '+91 90000 00000');
    expect(text, contains('Owner: Sita, +91 90000 00000'));
    expect(text, contains('Keys: Watchman (Ravi, +91 98765 43210)'));
  });

  test('an owner email says what to reply with; WhatsApp and other emails stay short', () {
    const text = 'Hi Sita, please add your house here: https://x.test/#i-abcdefghijklmnopqrst-pmrge';
    for (final via in ['email', 'gmail']) {
      expect(tk2OwnerEmail(via, text), allOf(startsWith(text), contains('reply to this email with'), contains('- Complete property address')));
      expect(tk2OwnerEmail(via, text), isNot(contains('Aadhaar')));
      expect(tk2OwnerEmail(via, 'Deal: https://x.test/#d-abc'), 'Deal: https://x.test/#d-abc');
    }
    expect(tk2OwnerEmail('whatsapp', text), text);
  });

  test('links made by the team open like the ones from the app', () {
    // owner_links.py link_of(): plain JSON in small-letter base32.
    final j = tk2Unpack(tk2Base32('{"yn":"Sita Rao","yc":"sita@example.test"}'));
    expect(j, {'yn': 'Sita Rao', 'yc': 'sita@example.test'});
  });

  testWidgets('owner documents: nothing is sent until every needed paper is in', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await TkwSession.instance.reset();
    tester.view.physicalSize = const Size(390, 1400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final pdf = DocumentFile(name: 'a.pdf', bytes: Uint8List.fromList(utf8.encode('%PDF-1.7')));
    final jpg = DocumentFile(name: 'a.jpg', bytes: Uint8List.fromList([255, 216, 255, 1]));
    var next = jpg;
    TkwOwnerDocs.pick = () async => next;
    await tester.pumpWidget(MaterialApp(
      home: Builder(
        builder: (context) => TextButton(
          onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const TkwOwnerDocs(houseId: 'h', brokerName: 'Ravi'))),
          child: const Text('open'),
        ),
      ),
    ));
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Send documents'));
    await tester.pumpAndSettle();
    expect(find.text('Add this to continue'), findsNWidgets(4));
    await tester.tap(find.text('Aadhaar front'));
    await tester.pumpAndSettle();
    // A second owner keeps what the first one added.
    await tester.tap(find.text('Add another owner'));
    await tester.pumpAndSettle();
    expect(find.text('Aadhaar front · owner 2'), findsOneWidget);
    expect(find.text('Added · tap to change'), findsOneWidget);
    next = pdf;
    for (final title in ['Aadhaar front · owner 2', 'Aadhaar back · owner 1', 'Ownership proof', 'Bank details for the rent']) {
      await tester.tap(find.text(title));
      await tester.pumpAndSettle();
    }
    // Owner 2 sent one PDF with both sides, so the back is not needed.
    await tester.tap(find.text('Send documents'));
    await tester.pumpAndSettle();
    expect(find.text('open'), findsOneWidget);
    final docs = TkwSession.instance.owner('h')['docs'] as Map;
    expect(docs.keys, contains('Ownership proof'));
    expect(docs.keys, isNot(contains('Aadhaar back · owner 2')));
  });
}
