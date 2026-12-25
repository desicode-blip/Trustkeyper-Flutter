import 'dart:convert';
import 'dart:math';
import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../broker/data/private_documents.dart';
import 'gateway_checkout.dart';

typedef LiveRow = Map<String, dynamic>;

/// Receipts, order IDs and the one outstanding request are bound to one account.
class LiveVisitGateway {
  LiveVisitGateway(this.uid);
  final String uid;
  String get key => 'tk_live_visit_pending_$uid';

  void check() {
    if (Firebase.app().options.projectId != 'trustkeyper' ||
        FirebaseAuth.instance.currentUser?.uid != uid) {
      throw const DocumentFailure('Sign in again before continuing.');
    }
  }

  Future<LiveRow> call(String action, [LiveRow data = const {}]) async {
    check();
    try {
      final result = await FirebaseFunctions.instanceFor(region: 'asia-south1')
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
    final response = await openGatewayCheckout(options);
    final confirmed = await call('confirm', {
      'paymentId': row['id'],
      'gatewayPaymentId': response['paymentId'],
      'signature': response['signature'],
    });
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
