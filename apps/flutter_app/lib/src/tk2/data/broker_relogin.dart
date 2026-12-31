import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';

import '../tk2_auth_error.dart';

/// Checks again that the person holding the phone owns the signed-in account,
/// with a code sent to its own number. The account never changes here: a code
/// for another number is refused by Firebase.
class BrokerRelogin {
  BrokerRelogin(this.auth, this.uid);
  final FirebaseAuth auth;
  final String uid;
  PhoneAuthCredential? _automatic;
  String? _verificationId;

  User get _user {
    final user = auth.currentUser;
    if (user == null || uid.isEmpty || user.uid != uid) throw StateError('Account changed');
    return user;
  }

  String get phone => auth.currentUser?.uid == uid ? auth.currentUser?.phoneNumber ?? '' : '';

  /// Returns the red message to show, or null when the code was sent.
  Future<String?> send() async {
    _automatic = null;
    _verificationId = null;
    try {
      _user;
      if (phone.isEmpty) return 'This account has no phone number. Contact TrustKeyper support.';
      if (kIsWeb) {
        _verificationId = (await auth.signInWithPhoneNumber(phone)).verificationId;
        return null;
      }
      final sent = Completer<String?>();
      void done(String? message) {
        if (!sent.isCompleted) sent.complete(message);
      }
      await auth.verifyPhoneNumber(
        phoneNumber: phone,
        verificationCompleted: (credential) {
          _automatic = credential;
          done(null);
        },
        verificationFailed: (e) => done(tk2AuthMessage(e)),
        codeSent: (id, _) {
          _verificationId = id;
          done(null);
        },
        codeAutoRetrievalTimeout: (_) {},
      );
      return await sent.future.timeout(const Duration(seconds: 45), onTimeout: () => 'The code did not come. Try again.');
    } catch (e) {
      return tk2AuthMessage(e);
    }
  }

  /// Returns the red message to show, or null when the person is confirmed.
  Future<String?> confirm(String code) async {
    try {
      final user = _user;
      if (_automatic != null || _verificationId != null) {
        await user.reauthenticateWithCredential(
          _automatic ?? PhoneAuthProvider.credential(verificationId: _verificationId!, smsCode: code),
        );
      } else {
        return 'Request a new code.';
      }
      await _user.getIdToken(true);
      return null;
    } catch (e) {
      return tk2AuthMessage(e);
    }
  }
}
