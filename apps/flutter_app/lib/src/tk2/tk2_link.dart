import 'dart:convert';

import 'package:archive/archive.dart';

import '../features/broker/data/broker_property_repository.dart';

import 'tk2_cloud.dart';
import 'tk2_deal.dart';
import 'tk2_designs.dart';
import 'tk2_store.dart';

/// Tenant/owner web app on TrustKeyper's own Firebase site (staging). A
/// trustkeyper.com address replaces it once the domain points there.
const tk2WebApp = 'https://trustkeyper-tk2-staging.web.app/';

/// Only what customers may see. Never door number, full address, owner or keys.
Map<String, Object?> tk2PublicPayload(Tk2Listing l, String brokerName, [String brokerPhone = '']) {
  final p = l.property;
  return {
    'id': l.id,
    't': tk2CardHeading(l),
    'a': tk2PublicAddress(l),
    'r': p.rooms,
    'rent': l.rent,
    'mi': l.maintenanceIncluded || l.maintenance == 0 ? 1 : 0,
    if (l.rentNegotiable) 'rn': 1,
    'm': l.maintenance,
    'd': l.deposit,
    'b': l.brokerage,
    'bd': l.brokerageDays,
    'f': l.furnishingText,
    if (p.sizeSqFt != null) 's': p.sizeSqFt!.round(),
    'fl': p.floor,
    'tf': p.totalFloors,
    if ((p.facing ?? '').isNotEmpty) 'fc': p.facing,
    'w': l.tenants,
    'pt': l.pets ? 1 : 0,
    'av': l.availableFrom,
    'vd': l.visitDays,
    'vf': l.visitFrom,
    'vt': l.visitTo,
    'fee': l.visitFee,
    if (l.token > 0) 'tk': l.token,
    // Uploaded photos only (web addresses); file paths on the device stay there.
    if (l.photos.any((x) => x.startsWith('http'))) 'ph': [for (final x in l.photos) if (x.startsWith('http')) x],
    'bn': brokerName,
    if (brokerPhone.isNotEmpty) 'bp': brokerPhone,
  };
}

/// Property link for WhatsApp. With the backend on: a short link to the
/// listing, .../p/ID (plus /number when sent to one tenant, so the web
/// login is filled with their number). Demo build: the public details ride
/// in the link (#p-…), which can't be short. Every link made also carries its
/// own mark (?s=…, see [tk2ShareMark]), so a home sent again can be booked again.
String tk2PropertyLink(Tk2Listing l, String brokerName, [String brokerPhone = '', String toName = '', String toPhone = '']) {
  final mark = '?s=${DateTime.now().millisecondsSinceEpoch.toRadixString(36)}';
  if (!Tk2Cloud.on) return '$tk2WebApp$mark#p-${tk2Pack({...tk2PublicPayload(l, brokerName, brokerPhone), ...tk2ForWhom(toName, toPhone)})}';
  if (Tk2Cloud.live) return '${Tk2Cloud.webUrl}$mark#l-${l.id}';
  final phone = tk2ShortPhone(toPhone);
  return '${Tk2Cloud.webUrl}p/${l.id}${phone.isEmpty ? '' : '/$phone'}$mark';
}

/// When the opened link was made (ms), from its ?s= mark. 0 for links made
/// before marks existed, or a mark that is not one.
int tk2ShareMark(Uri link) {
  final s = link.queryParameters['s'] ?? '';
  return RegExp(r'^[0-9a-z]{6,10}$').hasMatch(s) ? int.parse(s, radix: 36) : 0;
}

/// A phone number in a few letters (digits as one base-36 number): "9876543210" → "4jc8lii".
/// Empty for an email or nothing.
String tk2ShortPhone(String contact) {
  final digits = contact.replaceAll(RegExp(r'\D'), '');
  if (contact.contains('@') || digits.length < 6 || digits.length > 15 || digits.startsWith('0')) return '';
  return BigInt.parse(digits).toRadixString(36);
}

/// Web app: the short property address (/p/ID or /p/ID/phone) as the
/// server link it stands for (#l-ID with the number packed on), or null.
String? tk2ShortPathFragment(String path) {
  final m = RegExp(r'^/p/([A-Za-z0-9]{4,40})(?:/([0-9a-z]{1,12}))?/?$').firstMatch(path);
  if (m == null) return null;
  final phone = m.group(2) == null ? '' : BigInt.tryParse(m.group(2)!, radix: 36)?.toString() ?? '';
  return 'l-${m.group(1)}${tk2ForWhomTail('', phone.length > 10 ? '+$phone' : phone)}';
}

/// Who a demo link was sent to (name 'yn', phone or email 'yc'): the web app
/// fills its login and forms with it.
Map<String, Object?> tk2ForWhom(String name, String contact) => {
  if (name.trim().isNotEmpty) 'yn': name.trim(),
  if (contact.trim().isNotEmpty) 'yc': contact.trim(),
};

/// Server links (#l-ID, #i-ID) end with "-" and the packed name and number, so the
/// web login is filled before anyone signs in (the saved invite can only be
/// read after sign-in). Empty when the broker gave neither.
String tk2ForWhomTail(String name, String contact) {
  final who = tk2ForWhom(name, contact);
  return who.isEmpty ? '' : '-${tk2Pack(who)}';
}

/// Link to a deal for the tenant or the owner (broker reminders). Backend:
/// a short link (#d-ID). Demo build: the deal itself rides in the link
/// (#deal-…) with who it is for and the public listing, as the phones share nothing.
String tk2DealLink(Tk2Deal d, DealRole to, Tk2Listing? l) => Tk2Cloud.on
    ? '${Tk2Cloud.webUrl}#d-${d.id}'
    : '$tk2WebApp#deal-${tk2Pack({'r': Tk2Deal.who(to), 'd': d.toJson(), if (l != null) 'l': tk2PublicPayload(l, d.brokerName, d.brokerPhone)})}';

/// Owner invite link: the owner signs up and adds the house. With the backend
/// on it points to an invite saved in Firestore (#i-ID), else the details
/// ride in the link (#owner-…).
/// [ownerName]/[ownerContact] (phone or email the broker used) fill the
/// owner's login.
String tk2OwnerLink(String brokerName, String houseName, {String? inviteId, String ownerName = '', String ownerContact = ''}) =>
    inviteId != null
        ? '${Tk2Cloud.webUrl}#i-$inviteId${tk2ForWhomTail(ownerName, ownerContact)}'
        : '$tk2WebApp#owner-${tk2Base32(jsonEncode({'bn': brokerName, 'h': houseName, if (Tk2Store.instance.brokerPhone.isNotEmpty) 'bp': Tk2Store.instance.brokerPhone, ...tk2ForWhom(ownerName, ownerContact)}))}';

/// "Upload photos for this property" link: anyone who opens it can pick
/// photos for the house (the broker on another phone, the owner, a helper).
String tk2PhotoLink(String title, String brokerName, String brokerPhone) =>
    '${Tk2Cloud.on ? Tk2Cloud.webUrl : tk2WebApp}#photos-${tk2Pack({'t': title, 'bn': brokerName, if (brokerPhone.isNotEmpty) 'bp': brokerPhone})}';

/// Server build: the photo link points at the broker's drop (#u-ID-…), so
/// photos upload straight to the house.
String tk2PhotoDropLink(String dropId, String title, String brokerName, String brokerPhone) =>
    '${Tk2Cloud.webUrl}#u-$dropId-${tk2Pack({'t': title, 'bn': brokerName, if (brokerPhone.isNotEmpty) 'bp': brokerPhone})}';

/// "Send link to tenant": the tenant fills their own home search. Server
/// build: `#t-<link id>-<packed name, number, broker>`; their answers go
/// straight to the broker's app. Demo build: everything rides in the link.
String tk2TenantFormLink(String tenantName, String brokerName, String brokerPhone, [String tenantPhone = '', String linkId = '']) {
  final pack = tk2Pack({if (tenantName.isNotEmpty) 'n': tenantName, 'bn': brokerName, if (brokerPhone.isNotEmpty) 'bp': brokerPhone, ...tk2ForWhom(tenantName, tenantPhone)});
  return linkId.isNotEmpty ? '${Tk2Cloud.webUrl}#t-$linkId-$pack' : '${Tk2Cloud.on ? Tk2Cloud.webUrl : tk2WebApp}#tenant-$pack';
}

/// Data for a demo link, squeezed: JSON → deflate → base32, marked with a
/// leading "2" (plain base32 JSON always starts with "p", so old links
/// still open). About half the length of the plain form.
String tk2Pack(Object? data) {
  final raw = utf8.encode(jsonEncode(data));
  final packed = Deflate(raw, level: 9).getBytes();
  return packed.length < raw.length ? '2${_base32(packed)}' : _base32(raw);
}

/// Reads [tk2Pack] links and the older plain ones.
Map<String, dynamic> tk2Unpack(String code) {
  final text = code.startsWith('2') ? utf8.decode(Inflate(_base32Bytes(code.substring(1))).getBytes(), allowMalformed: true) : tk2Base32Decode(code);
  return jsonDecode(text) as Map<String, dynamic>;
}

/// Lower-case base32 (a–z, 2–7): the only characters the link's #name allows.
String tk2Base32(String text) => _base32(utf8.encode(text));

String _base32(List<int> bytes) {
  const abc = 'abcdefghijklmnopqrstuvwxyz234567';
  final out = StringBuffer();
  var value = 0, bits = 0;
  for (final b in bytes) {
    value = (value << 8) | b;
    bits += 8;
    while (bits >= 5) {
      out.write(abc[(value >> (bits - 5)) & 31]);
      bits -= 5;
    }
    value &= (1 << bits) - 1;
  }
  if (bits > 0) out.write(abc[(value << (5 - bits)) & 31]);
  return out.toString();
}

/// Web app: rebuild the public listing from a link payload (see [tk2PublicPayload]).
Tk2Listing tk2ListingFromPublic(Map<String, dynamic> j) {
  int n(String k, [int d = 0]) => (j[k] as num?)?.toInt() ?? d;
  String t(String k) => j[k] as String? ?? '';
  final furnishing = switch (t('f')) {
    'Fully furnished' => 'Full',
    'Semi-furnished' => 'Semi',
    _ => 'Empty',
  };
  final area = t('a');
  return Tk2Listing(
    id: t('id').isEmpty ? 'shared' : t('id'),
    property: BrokerProperty(
      id: t('id'),
      address: area,
      rooms: t('r').isEmpty ? '2 BHK' : t('r'),
      floor: n('fl'),
      totalFloors: n('tf'),
      furnishing: furnishing,
      sizeSqFt: j['s'] == null ? null : n('s').toDouble(),
      facing: j['fc'] as String?,
    ),
    society: t('t'),
    locality: area,
    rent: n('rent'),
    maintenance: n('m'),
    maintenanceIncluded: n('mi', 1) == 1,
    rentNegotiable: n('rn') == 1,
    deposit: n('d'),
    brokerage: n('b'),
    brokerageDays: n('bd'),
    tenants: t('w').isEmpty ? 'Anyone' : t('w'),
    pets: n('pt', 1) == 1,
    availableFrom: t('av'),
    visitDays: t('vd').isEmpty ? 'all' : t('vd'),
    visitFrom: n('vf', 7),
    visitTo: n('vt', 23),
    visitFee: n('fee', 150),
    token: n('tk'),
    photos: [for (final x in (j['ph'] as List? ?? const [])) if (x is String) x],
  );
}

/// Decode the text after "#p-" / "#owner-".
String tk2Base32Decode(String code) => utf8.decode(_base32Bytes(code), allowMalformed: true);

List<int> _base32Bytes(String code) {
  const abc = 'abcdefghijklmnopqrstuvwxyz234567';
  final out = <int>[];
  var value = 0, bits = 0;
  for (final ch in code.split('')) {
    final i = abc.indexOf(ch);
    if (i < 0) continue;
    value = (value << 5) | i;
    bits += 5;
    if (bits >= 8) {
      out.add((value >> (bits - 8)) & 255);
      bits -= 8;
    }
    value &= (1 << bits) - 1;
  }
  return out;
}
