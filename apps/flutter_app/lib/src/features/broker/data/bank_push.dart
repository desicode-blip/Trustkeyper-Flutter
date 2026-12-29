import 'dart:async';

import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';

import 'push_token_readiness.dart';

enum BankPushStatus { enabled, muted, denied, unavailable }

bool isBankAlert(Map<String, dynamic> data) =>
    data['kind'] == 'tk2_reminder' && data['category'] == 'bank_verified';

/// Register before the desk unlocks. A notification never authorizes access.
class BankPush {
  BankPush(this.uid);
  final String uid;
  bool _closed = false;
  Future<BankPushStatus>? _pending;
  StreamSubscription<String>? _tokens;
  StreamSubscription<RemoteMessage>? _received, _opened;
  String? _registered;
  VoidCallback? onAlert;
  ValueChanged<BankPushStatus>? onStatus;

  static bool get supported =>
      !kIsWeb &&
      [
        TargetPlatform.android,
        TargetPlatform.iOS,
      ].contains(defaultTargetPlatform) &&
      Firebase.apps.isNotEmpty &&
      Firebase.app().options.projectId == 'trustkeyper';

  bool get _active =>
      !_closed && supported && FirebaseAuth.instance.currentUser?.uid == uid;

  void _receive(RemoteMessage message) {
    if (_active && isBankAlert(message.data)) onAlert?.call();
  }

  Future<BankPushStatus> prepare() =>
      _pending ??= _register().whenComplete(() => _pending = null);

  Future<BankPushStatus> _register() async {
    try {
      if (!_active) return BankPushStatus.unavailable;
      final messaging = FirebaseMessaging.instance;
      _received ??= FirebaseMessaging.onMessage.listen(_receive);
      _opened ??= FirebaseMessaging.onMessageOpenedApp.listen(_receive);
      final settings = await messaging.requestPermission();
      if (!_active) return BankPushStatus.unavailable;
      if (![
        AuthorizationStatus.authorized,
        AuthorizationStatus.provisional,
      ].contains(settings.authorizationStatus)) {
        return BankPushStatus.denied;
      }
      _tokens ??= messaging.onTokenRefresh.listen((token) async {
        if (!_active || token == _registered) return;
        final status = await _save(token);
        if (_active) onStatus?.call(status);
      }, onError: (_) {});
      final token = await readyMessagingToken(
        requiresApns: defaultTargetPlatform == TargetPlatform.iOS,
        readApnsToken: messaging.getAPNSToken,
        readMessagingToken: messaging.getToken,
        isActive: () => _active,
      ).timeout(const Duration(seconds: 12));
      if (token != null && _active) return _save(token);
    } catch (_) {
      // Notifications are optional. Bank submission must remain available.
    }
    return BankPushStatus.unavailable;
  }

  Future<BankPushStatus> _save(String token) async {
    try {
      if (!_active || token.isEmpty) return BankPushStatus.unavailable;
      final result = await FirebaseFunctions.instanceFor(region: 'asia-south1')
          .httpsCallable(
            'tk2RegisterReminders',
            options: HttpsCallableOptions(timeout: const Duration(seconds: 10)),
          )
          .call<Map<String, dynamic>>({
            'token': token,
            'bankOnly': true,
            'expectedUid': uid,
          });
      if (_active && result.data['registered'] == true) {
        final previous = _registered;
        _registered = token;
        if (previous != null && previous != token) {
          unawaited(remove(uid, previous));
        }
        return result.data['bankAlerts'] == true
            ? BankPushStatus.enabled
            : BankPushStatus.muted;
      }
    } catch (_) {
      // Keep the bank flow available when FCM or the network is unavailable.
    }
    return BankPushStatus.unavailable;
  }

  static Future<void> remove(String uid, String token) async {
    try {
      if (!supported || FirebaseAuth.instance.currentUser?.uid != uid) return;
      await FirebaseFunctions.instanceFor(region: 'asia-south1')
          .httpsCallable(
            'tk2RegisterReminders',
            options: HttpsCallableOptions(timeout: const Duration(seconds: 4)),
          )
          .call({'token': token, 'remove': true});
    } catch (_) {
      // Sign-out also invalidates the token locally.
    }
  }

  void dispose() {
    _closed = true;
    unawaited(_received?.cancel());
    unawaited(_opened?.cancel());
    unawaited(_tokens?.cancel());
  }
}
