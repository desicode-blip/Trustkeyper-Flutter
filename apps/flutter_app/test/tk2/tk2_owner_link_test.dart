import 'dart:convert';
import 'dart:typed_data';

import 'package:firebase_core/firebase_core.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/tk2/tk2_cloud.dart';
import 'package:trustkeyper/src/tk2/tk2_link.dart';
import 'package:trustkeyper/src/tkweb/tkweb_app.dart';
import 'package:trustkeyper/src/tkweb/tkweb_owner.dart';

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
}
