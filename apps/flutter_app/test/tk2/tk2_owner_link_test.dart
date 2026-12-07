import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/tk2/tk2_link.dart';
import 'package:trustkeyper/src/tkweb/tkweb_app.dart';
import 'package:trustkeyper/src/tkweb/tkweb_owner.dart';

void main() {
  test('links made by the demo phone are recognised, backend links are not', () {
    expect(tkwPayloadLink('owner-${tk2Base32(jsonEncode({'bn': 'Aman', 'h': ''}))}'), isTrue);
    expect(tkwPayloadLink('p-abc'), isTrue);
    expect(tkwPayloadLink('deal-abc'), isTrue);
    expect(tkwPayloadLink('i-abcdefghijklmnopqrst'), isFalse);
    expect(tkwPayloadLink('l-abc'), isFalse);
    expect(tkwPayloadLink(''), isFalse);
  });

  test('a link already sent to an owner decodes to the broker name', () {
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
