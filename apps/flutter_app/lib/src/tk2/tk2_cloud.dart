import 'dart:async';
import 'dart:math';
import 'dart:typed_data' show BytesBuilder;

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_storage/firebase_storage.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';

import 'gate_pass_read_stub.dart' if (dart.library.js_interop) 'gate_pass_read_web.dart';
import 'tk2_auth_error.dart';
import '../features/payments/data/live_visit_gateway.dart';
import 'tk2_link.dart';
import '../core/startup/tk2_local_scope.dart';
import 'tk2_store.dart';

class PrivateFileError implements Exception {
  const PrivateFileError(this.status);
  final int status;
}

/// TrustKeeper 2 backend (Firebase). OFF unless the app is built with the
/// staging settings, e.g. `--dart-define-from-file=tk2_cloud.json`
/// (template: `apps/flutter_app/tk2_cloud.example.json`). Off = the demo build:
/// everything stays on the device. See docs/TRUSTKEEPER2-BACKEND.md.
///
/// Collections (all start with tk2):
/// - tk2Brokers/{uid}: broker profile (name, phone, default token, contacts, account)
/// - tk2Listings/{id}: public listing = [tk2PublicPayload] + brokerUid, ownerUid, active
/// - tk2Private/{id}: full listing for the broker / owner (door no., owner, keys, notes)
/// - tk2Invites/{id}: "Send link to owner" invite
/// - tk2Visits/{id} (+ /secret/code, tenant only): paid visits
/// - tk2Trips/{tenantUid}_{listingId}: the tenant's journey answers
class Tk2Cloud {
  Tk2Cloud._();

  static const _apiKey = String.fromEnvironment('TK2_FIREBASE_API_KEY');
  static const _androidApiKey = String.fromEnvironment('TK2_FIREBASE_API_KEY_ANDROID');
  static const _projectId = String.fromEnvironment('TK2_FIREBASE_PROJECT_ID');
  static const _senderId = String.fromEnvironment('TK2_FIREBASE_SENDER_ID');
  static const _bucket = String.fromEnvironment('TK2_FIREBASE_STORAGE_BUCKET');
  static const _authDomain = String.fromEnvironment('TK2_FIREBASE_AUTH_DOMAIN');
  static const _appIdIos = String.fromEnvironment('TK2_FIREBASE_APP_ID_IOS');
  static const _appIdAndroid = String.fromEnvironment('TK2_FIREBASE_APP_ID_ANDROID');
  static const _appIdWeb = String.fromEnvironment('TK2_FIREBASE_APP_ID_WEB');
  static const _iosBundle = String.fromEnvironment('TK2_IOS_BUNDLE_ID', defaultValue: 'com.trustkeyper.tk2');

  /// Where the owner/tenant web app is hosted (links in WhatsApp messages).
  static const _stagingProject = 'trustkeyper-app-staging';
  static const _stagingBucket = 'trustkeyper-app-staging.firebasestorage.app';
  static const _stagingWeb = 'https://trustkeyper-tk2-staging.web.app/';
  static const _webUrl = String.fromEnvironment('TK2_WEB_URL');
  static FirebaseApp? _production;
  static bool get live => _production != null;

  // Only the approved mobile session or the isolated tenant checkout may bind.
  static void useProduction(FirebaseApp app) {
    if (app.options.projectId != 'trustkeyper' ||
        app.name != LiveVisitGateway.app.name ||
        _projectId.isNotEmpty || _emulator.isNotEmpty || _webUrl.isNotEmpty ||
        (on && !live)) {
      throw StateError('Unexpected property environment.');
    }
    _production = app;
    on = true;
  }

  static String get webUrl => live ? 'https://trustkeyper.com/visits' : _webUrl.isNotEmpty ? _webUrl : on ? _stagingWeb : tk2WebApp;

  static const _region = 'asia-south1';

  /// Local testing only: Firebase emulators on this host (e.g. 127.0.0.1).
  static const _emulator = String.fromEnvironment('TK2_EMULATOR_HOST');
  static const _nativeTk2 = bool.fromEnvironment('TK2_NATIVE');

  /// True when built with backend settings. Turned on in [start].
  static bool on = false;

  static String localKey(String key) =>
      tk2LocalKey(key, project: on ? auth.app.options.projectId : null);

  static String get _appId => kIsWeb
      ? _appIdWeb
      : switch (defaultTargetPlatform) {
          TargetPlatform.iOS => _appIdIos,
          _ => _appIdAndroid,
        };

  static bool get configured => _apiKey.isNotEmpty && _projectId.isNotEmpty && _appId.isNotEmpty;
  /// Live brokers may log in with an email code first and add their phone in
  /// the onboarding.
  static bool get hasBrokerSession => hasPhoneSession || (live && auth.currentUser?.emailVerified == true);
  static bool get hasPhoneSession => on && (auth.currentUser?.phoneNumber?.isNotEmpty ?? false);

  /// Call once before runApp. Does nothing in the demo build.
  static Future<void> start() async {
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.iOS && appFlavor == 'tk2') {
      final app = await Firebase.initializeApp();
      if (app.options.projectId != _stagingProject || app.options.storageBucket != _stagingBucket || app.options.iosBundleId != _iosBundle) {
        throw StateError('The TrustKeyper iOS staging scheme requires its Firebase configuration');
      }
      on = true;
      return;
    }
    final android = !kIsWeb && defaultTargetPlatform == TargetPlatform.android;
    if (android && _nativeTk2 && (_projectId != _stagingProject || _bucket != _stagingBucket || _androidApiKey.isEmpty || _appIdAndroid.isEmpty)) {
      throw StateError('The TK2 Android release requires its staging Firebase configuration');
    }
    if ([_apiKey, _projectId, _appId].every((value) => value.isEmpty)) return;
    if (!configured || _bucket.isEmpty) throw StateError('Complete the TK2 Firebase settings for this build');
    if (_emulator.isEmpty && _projectId != _stagingProject) {
      throw StateError('The TK2 cloud pilot uses trustkeyper-app-staging');
    }
    if (_emulator.isNotEmpty && !_projectId.startsWith('demo-')) throw StateError('Use a demo Firebase project with the emulators');
    await Firebase.initializeApp(
      options: FirebaseOptions(
        apiKey: android && _androidApiKey.isNotEmpty ? _androidApiKey : _apiKey,
        appId: _appId,
        messagingSenderId: _senderId,
        projectId: _projectId,
        storageBucket: _bucket,
        authDomain: _authDomain.isEmpty ? null : _authDomain,
        iosBundleId: _iosBundle,
      ),
    );
    if (_emulator.isNotEmpty) {
      await auth.useAuthEmulator(_emulator, 9099);
      db.useFirestoreEmulator(_emulator, 8080);
      FirebaseStorage.instance.useStorageEmulator(_emulator, 9199);
      FirebaseFunctions.instanceFor(app: _production, region: _region).useFunctionsEmulator(_emulator, 5001);
    }
    on = true;
  }

  static FirebaseAuth get auth => FirebaseAuth.instanceFor(app: _production ?? Firebase.app());
  static FirebaseFirestore get db => FirebaseFirestore.instanceFor(app: _production ?? Firebase.app());
  static String? get uid => on ? auth.currentUser?.uid : null;

  // ---------------------------------------------------------------- sign in

  static ConfirmationResult? _webCode;
  static String? _verificationId;
  static String? _email;
  static String? _emailChallenge;

  /// Sends a 6-digit code to a phone (+91 …) or email. Returns the red message
  /// to show, or null when sent (or when Android signed in on its own).
  static Future<String?> sendCode(String destination, {FirebaseAuth? webAuth}) async {
    _webCode = null;
    _verificationId = null;
    _email = null;
    _emailChallenge = null;
    try {
      if (destination.contains('@')) {
        final r = await FirebaseFunctions.instanceFor(app: _production, region: _region).httpsCallable('requestEmailOtp').call<Map<String, dynamic>>({'email': destination});
        _email = destination;
        _emailChallenge = r.data['challengeId'] as String?;
        return _emailChallenge == null ? 'The code could not be sent. Try again.' : null;
      }
      final phone = destination.replaceAll(RegExp(r'[^0-9+]'), '');
      if (kIsWeb) {
        _webCode = await (webAuth ?? auth).signInWithPhoneNumber(phone);
        return null;
      }
      final sent = Completer<String?>();
      await auth.verifyPhoneNumber(
        phoneNumber: phone,
        verificationCompleted: (credential) async {
          try {
            await auth.signInWithCredential(credential);
            if (!sent.isCompleted) sent.complete(null);
          } catch (e) {
            if (!sent.isCompleted) sent.complete(tk2AuthMessage(e));
          }
        },
        verificationFailed: (e) {
          if (!sent.isCompleted) sent.complete(tk2AuthMessage(e));
        },
        codeSent: (id, _) {
          _verificationId = id;
          if (!sent.isCompleted) sent.complete(null);
        },
        codeAutoRetrievalTimeout: (_) {},
      );
      return await sent.future.timeout(const Duration(seconds: 45), onTimeout: () => 'The code did not come. Try again.');
    } catch (e) {
      return tk2AuthMessage(e);
    }
  }

  /// Checks the 6-digit code. Returns the red message, or null when signed in.
  static Future<String?> verifyCode(String code) async {
    try {
      if (_webCode == null && _verificationId == null && _emailChallenge == null && auth.currentUser != null) return null;
      if (_emailChallenge != null) {
        final r = await FirebaseFunctions.instanceFor(app: _production,
          region: _region,
        ).httpsCallable('verifyEmailOtp').call<Map<String, dynamic>>({'email': _email, 'code': code, 'challengeId': _emailChallenge});
        await auth.signInWithCustomToken(r.data['customToken'] as String);
      } else if (_webCode != null) {
        await _webCode!.confirm(code);
      } else if (_verificationId != null) {
        await auth.signInWithCredential(PhoneAuthProvider.credential(verificationId: _verificationId!, smsCode: code));
      } else {
        return 'Request a new code.';
      }
      return null;
    } catch (e) {
      return tk2AuthMessage(e);
    }
  }

  static Future<void> signOut() => on ? auth.signOut() : Future.value();

  // ------------------------------------------------------------ documents

  /// Public listing document: only what tenants may see.
  static Map<String, Object?> publicDoc(
    Tk2Listing l, {
    required String brokerUid,
    required String brokerName,
    required String brokerPhone,
    required bool active,
    String? ownerUid,
    String? inviteId,
  }) => {
    ...tk2PublicPayload(l, brokerName, brokerPhone),
    'brokerUid': brokerUid,
    'ownerUid': ?ownerUid,
    'inviteId': ?inviteId,
    'active': active,
    'updatedAt': FieldValue.serverTimestamp(),
  };

  /// Uploads photos that are still files on this device and returns the
  /// listing with web addresses in their place.
  static Future<Tk2Listing> uploadPhotos(Tk2Listing l, {String? ownerInviteId}) async {
    if (l.photos.every((p) => p.startsWith('http'))) return l;
    final folder = ownerInviteId == null ? 'tk2/listings/${l.id}' : 'tk2/ownerPhotos/$ownerInviteId';
    final out = <String>[];
    for (final p in l.photos) {
      if (p.startsWith('http')) {
        out.add(p);
        continue;
      }
      final file = XFile(p);
      final bytes = await file.readAsBytes();
      validateListingPhoto(bytes, file.mimeType);
      out.add(await _put('$folder/${_name()}', bytes, file.mimeType));
    }
    return l.copyWith(photos: out);
  }

  static void validateListingPhoto(Uint8List bytes, String? hint) {
    if (bytes.length > 10 * 1024 * 1024) throw const FormatException('photo-too-large');
    if (bytes.isEmpty || !_type(bytes, hint).startsWith('image/')) throw const FormatException('invalid-photo');
  }

  /// "Link to upload photos": anyone with the link adds a photo to the
  /// broker's drop (no sign-in; the drop id is the key). Public, like house photos.
  static Future<String> uploadDropPhoto(String dropId, Uint8List bytes, String? hint) => _put('tk2/drops/$dropId/${_name()}', bytes, hint);

  /// Broker: web addresses of every photo in a drop, oldest first.
  static Future<List<String>> dropPhotos(String dropId) async {
    final all = await FirebaseStorage.instanceFor(app: _production).ref('tk2/drops/$dropId').listAll();
    final items = [...all.items]..sort((a, b) => a.name.compareTo(b.name));
    return [for (final i in items) await i.getDownloadURL()];
  }

  /// Deletes every file directly in [folder]. Files already gone are fine.
  static Future<void> deleteFolder(String folder) async {
    final all = await FirebaseStorage.instanceFor(app: _production).ref(folder).listAll();
    await Future.wait([
      for (final file in all.items)
        file.delete().catchError((Object _) {}, test: (e) => e is FirebaseException && e.code == 'object-not-found'),
    ]);
  }

  /// A photo or video of a deal (stamp paper, handover, repairs, documents);
  /// only the deal's broker, tenant and owner can open it.
  static Future<String> uploadDealFile(String dealId, String path) => _upload('tk2/deals/$dealId/${_name()}', path, private: true);

  /// Gate pass picture/PDF for one visit; returns its authenticated path.
  static Future<String> uploadGatePass(String visitId, String path) => _upload('tk2/visits/$visitId/${_name()}', path, private: true);

  /// A document already read into memory (ID proof picked on the web).
  static Future<String> uploadDealBytes(String dealId, Uint8List bytes) => _put('tk2/deals/$dealId/${_name()}', bytes, null, private: true);

  /// A paper the house owner sends from the sign-up link; only that owner and
  /// the broker of the invite can open it.
  static Future<String> uploadOwnerPaper(String inviteId, Uint8List bytes) => _put('tk2/owners/$inviteId/${_name()}', bytes, null, private: true);

  static bool isPrivateFile(String path) => on && RegExp(r'^tk2/(deals|visits|owners)/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+$').hasMatch(path);

  static Future<Uint8List> readPrivateFile(String path, {int maxBytes = 10 * 1024 * 1024}) async {
    if (!isPrivateFile(path)) throw ArgumentError('Invalid TK2 file path');
    final token = await auth.currentUser?.getIdToken();
    if (token == null) throw const PrivateFileError(401);
    final endpoint = '/v0/b/${_production?.options.storageBucket ?? _bucket}/o/${Uri.encodeComponent(path)}?alt=media';
    final uri = Uri.parse('${_emulator.isEmpty ? 'https://firebasestorage.googleapis.com' : 'http://$_emulator:9199'}$endpoint');
    if (kIsWeb && path.startsWith('tk2/visits/')) {
      final (status, data) = await readGatePassBytes(uri, token, maxBytes);
      if (status != 200) throw PrivateFileError(status);
      return data;
    }
    final client = http.Client();
    try {
      final request = http.Request('GET', uri)..headers['Authorization'] = 'Firebase $token';
      final response = await client.send(request).timeout(const Duration(seconds: 30));
      if (response.statusCode != 200) throw PrivateFileError(response.statusCode);
      if ((response.contentLength ?? 0) > maxBytes) throw const PrivateFileError(413);
      final bytes = BytesBuilder(copy: false);
      await for (final chunk in response.stream.timeout(const Duration(seconds: 30))) {
        if (bytes.length + chunk.length > maxBytes) throw const PrivateFileError(413);
        bytes.add(chunk);
      }
      return bytes.takeBytes();
    } finally {
      client.close();
    }
  }

  static Future<String> _upload(String where, String path, {bool private = false}) async {
    final file = XFile(path);
    return _put(where, await file.readAsBytes(), file.mimeType, private: private);
  }

  static Future<String> _put(String where, Uint8List bytes, String? hint, {bool private = false}) async {
    final type = _type(bytes, hint);
    final path = '$where.${type.split('/').last}';
    final uid = Tk2Cloud.uid;
    if (private && uid == null) throw StateError('Sign in to add this file');
    final ref = FirebaseStorage.instanceFor(app: _production).ref(private ? 'tk2Uploads/$uid/$path' : path);
    await ref.putData(bytes, SettableMetadata(contentType: type, cacheControl: private ? 'private, no-store' : null));
    if (!private) return ref.getDownloadURL();
    await FirebaseFunctions.instanceFor(app: _production, region: _region).httpsCallable('tk2FinalizeFile').call<Map<String, dynamic>>({'path': path});
    return path;
  }

  /// Content type from the first bytes (JPEG, PNG, PDF); JPEG when unsure.
  static String _type(Uint8List b, String? hint) {
    if (b.length > 4 && b[0] == 0x89 && b[1] == 0x50) return 'image/png';
    if (b.length > 4 && b[0] == 0x25 && b[1] == 0x50 && b[2] == 0x44 && b[3] == 0x46) return 'application/pdf';
    if (hint == 'image/webp' || hint == 'image/heic' || (hint ?? '').startsWith('video/')) return hint!;
    if (b.length > 12 && b[4] == 0x66 && b[5] == 0x74 && b[6] == 0x79 && b[7] == 0x70) {
      // ....ftyp: iPhone photos (HEIC) share this box with videos; the brand says which.
      final brand = String.fromCharCodes(b.sublist(8, 12));
      return const {'heic', 'heix', 'heim', 'heis', 'mif1', 'msf1'}.contains(brand) ? 'image/heic' : 'video/mp4';
    }
    return 'image/jpeg';
  }

  static String _name() => '${DateTime.now().millisecondsSinceEpoch.toRadixString(36)}${Random().nextInt(1 << 20).toRadixString(36)}';

  /// Someone who first signed up as an agent also gets the owner side once they
  /// open an owner link. Not needed for the link itself, so errors are ignored.
  static Future<void> addOwnerRole() async {
    try {
      await FirebaseFunctions.instanceFor(app: _production, region: _region).httpsCallable('addAccountRole').call<Object?>({'role': 'owner'});
    } catch (_) {}
  }

  /// The confirm-visit check runs on the server (only the tenant can read the
  /// code). Returns null when done, else 'wrong' or 'window'.
  static Future<String?> confirmVisit(String visitId, String code) async {
    if (live) {
      final reply = await LiveVisitGateway(uid ?? '').call('complete', {'visitId': visitId, 'code': code});
      final status = reply['result'] as String?;
      return status == 'done' ? null : status ?? 'wrong';
    }
    final r = await FirebaseFunctions.instanceFor(app: _production,
      region: _region,
    ).httpsCallable('tk2ConfirmVisit').call<Map<String, dynamic>>({'visitId': visitId, 'code': code});
    final result = r.data['result'] as String?;
    return result == 'done' ? null : (result ?? 'wrong');
  }

  /// Millis from a Firestore value (Timestamp or number).
  static int millis(Object? v) => switch (v) {
    Timestamp t => t.millisecondsSinceEpoch,
    num n => n.toInt(),
    _ => 0,
  };
}
