import 'dart:convert';
import 'dart:math';
import 'package:cloud_functions/cloud_functions.dart';
import 'package:cloud_firestore/cloud_firestore.dart';
import '../../auth/data/account_roles.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../broker/data/private_documents.dart';
import 'gateway_checkout.dart';
import 'visit_site.dart';
import 'package:flutter/foundation.dart' show kIsWeb;

typedef LiveRow = Map<String, dynamic>;

/// Receipts, order IDs and the one outstanding request are bound to one account.
class LiveVisitGateway {
  LiveVisitGateway(this.uid);
  static FirebaseApp get app => kIsWeb && Uri.base.host == visitHost
      ? Firebase.app(visitAppName)
      : Firebase.app();
  static FirebaseAuth get auth => FirebaseAuth.instanceFor(app: app);
  FirebaseFunctions get functions =>
      FirebaseFunctions.instanceFor(app: app, region: 'asia-south1');
  FirebaseFirestore get database => FirebaseFirestore.instanceFor(app: app);

  final String uid;
  String get key => 'tk_live_visit_pending_$uid';

  void check() {
    if (app.options.projectId != 'trustkeyper' ||
        auth.currentUser?.uid != uid) {
      throw const DocumentFailure('Sign in again before continuing.');
    }
  }

  Future<LiveRow> call(String action, [LiveRow data = const {}]) async {
    check();
    try {
      final result = await functions
          .httpsCallable(
            'tkLiveVisits',
            options: HttpsCallableOptions(
              timeout: const Duration(seconds: 120),
            ),
          )
          .call<LiveRow>({...data, 'action': action});
      check();
      return result.data;
    } on FirebaseFunctionsException catch (e) {
      throw DocumentFailure(
        e.message ?? 'Check your visit status before retrying.',
      );
    }
  }

  Future<LiveRow> payoutStatus({bool savedOnly = false}) async {
    final result = await call('bank_status', {
      'preferSaved': true,
      'includeNotice': true,
      if (savedOnly) 'savedOnly': true,
    });
    if (result['state'] != 'profile') return result;
    final doc = await database.collection('users').doc(uid).get();
    check();
    final profile = doc.data();
    if (profile == null) return {'state': 'register'};
    if (profile['paused'] == true) return {'state': 'paused'};
    if (!(profile['roles'] as List? ?? []).contains('broker')) {
      return {'state': 'addRole'};
    }
    return {
      'state': profile['approvalStatus'] == 'rejected' ? 'review' : 'profile',
    };
  }

  Future<LiveRow> registerBroker(String name, {required bool existing}) async {
    check();
    if (existing) {
      await FirebaseAccountRoleGateway(functions: functions).add('broker');
    } else {
      final user = auth.currentUser!;
      final db = database;
      final doc = db.collection('users').doc(uid);
      await db.runTransaction((tx) async {
        if ((await tx.get(doc)).exists) return;
        check();
        tx.set(doc, {
          'displayName': name,
          'email': '',
          'phone': user.phoneNumber,
          'roles': ['broker'],
          'createdAt': FieldValue.serverTimestamp(),
          'updatedAt': FieldValue.serverTimestamp(),
        });
      });
    }
    return payoutStatus();
  }

  static String newId() {
    final random = Random.secure();
    return base64Url.encode(List.generate(18, (_) => random.nextInt(256)));
  }

  static LiveRow checkedOptions(LiveRow result, int amount) {
    final opts = result['checkout'];
    if (result['mode'] != 'live' ||
        result['state'] != 'ready' ||
        result['amountPaise'] != amount ||
        result['currency'] != 'INR' ||
        opts is! Map ||
        amount < 1000 ||
        amount > 50000 ||
        opts['amount'] != amount ||
        opts['currency'] != 'INR' ||
        opts['order_id'] is! String ||
        !RegExp(r'^order_[a-zA-Z0-9]+$').hasMatch(opts['order_id'] as String) ||
        opts['key'] is! String ||
        !(opts['key'] as String).startsWith('rzp_live_')) {
      throw const DocumentFailure(
        'Checkout details changed. Check status before paying.',
      );
    }
    return LiveRow.from(opts);
  }

  Future<LiveRow?> pending() async {
    check();
    final data = (await SharedPreferences.getInstance()).getString(key);
    return data == null ? null : LiveRow.from(jsonDecode(data) as Map);
  }

  Future<LiveRow> book(
    String listing,
    String name,
    DateTime at,
    int amount,
  ) async {
    if (kIsWeb && !validVisitSite(Uri.base, visitHost)) {
      throw const DocumentFailure(
        'Reopen the visit on trustkeyper.com to pay.',
      );
    }
    if (await pending() != null) {
      throw const DocumentFailure('Check the earlier checkout first.');
    }
    final request = {
      'requestId': newId(),
      'listingId': listing,
      'at': at.millisecondsSinceEpoch,
      'expectedAmountPaise': amount,
    };
    final prefs = await SharedPreferences.getInstance();
    check();
    if (!await prefs.setString(key, jsonEncode(request))) {
      throw const DocumentFailure('Unable to save the payment reference.');
    }
    final row = await call('begin', {...request, 'name': name});
    if (row['visit'] != null) return finish(row);
    final options = checkedOptions(row, amount);
    check();
    return confirmCheckout(row, options);
  }

  Future<Map<String, String>> checkout(LiveRow options) =>
      openGatewayCheckout(options);

  Future<LiveRow> confirmCheckout(LiveRow row, LiveRow options) async {
    LiveRow confirmed;
    try {
      final response = await checkout(options);
      confirmed = await call('confirm', {
        'paymentId': row['id'],
        'gatewayPaymentId': response['paymentId'],
        'signature': response['signature'],
      });
    } on DocumentFailure {
      // A failed or missing callback is never proof of payment. The server
      // fetches the signed-in tenant's original order directly from Razorpay.
      confirmed = await call('status', {'paymentId': row['id']});
      if (confirmed['visit'] == null) rethrow;
    }
    if (confirmed['id'] != row['id'] ||
        confirmed['amountPaise'] != row['amountPaise'] ||
        confirmed['currency'] != 'INR') {
      throw const DocumentFailure(
        'Check the original payment before continuing.',
      );
    }
    return finish(confirmed);
  }

  Future<LiveRow> finish(LiveRow row) async {
    if (row['mode'] != 'live' ||
        !['captured', 'free'].contains(row['state']) ||
        row['visit']?['customerUid'] != uid ||
        row['visit']?['id'] != row['id']) {
      throw const DocumentFailure(
        'No confirmed booking yet. Check status before paying again.',
      );
    }
    final receipt = await call('receipt', {'visitId': row['id']});
    await (await SharedPreferences.getInstance()).remove(key);
    return receipt;
  }

  Future<LiveRow?> recover({bool abandon = false}) async {
    final existing = await pending();
    if (existing == null) return null;
    final row = await call(abandon ? 'abandon' : 'status', {
      'requestId': existing['requestId'],
    });
    if (row['state'] == 'abandoned') {
      await (await SharedPreferences.getInstance()).remove(key);
      return null;
    }
    return finish(row);
  }
}
