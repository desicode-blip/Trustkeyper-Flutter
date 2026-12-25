import 'dart:async';
import 'dart:math';

import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/startup/tk2_local_scope.dart';
import 'gateway_checkout.dart';

abstract interface class FinanceGateway {
  String? get uid;
  Stream<String?> get userChanges;
  Future<Map<String, dynamic>> call(String action, Map<String, dynamic> data);
  Future<String> operation(String purpose);
  Future<void> pay(String invoiceId);
}

class FinanceFailure implements Exception {
  const FinanceFailure(this.message);
  final String message;
  @override
  String toString() => message;
}

class FirebaseFinanceGateway implements FinanceGateway {
  FirebaseFinanceGateway({
    FirebaseAuth? auth,
    FirebaseFunctions? functions,
    Future<Map<String, String>> Function(Map<String, dynamic>)? checkout,
  }) : auth = auth ?? FirebaseAuth.instance,
       functions =
           functions ?? FirebaseFunctions.instanceFor(region: 'asia-south1'),
       checkout = checkout ?? openGatewayCheckout;

  final FirebaseAuth auth;
  final FirebaseFunctions functions;
  final Future<Map<String, String>> Function(Map<String, dynamic>) checkout;

  @override
  String? get uid => auth.currentUser?.uid;
  @override
  Stream<String?> get userChanges =>
      auth.authStateChanges().map((user) => user?.uid).distinct();

  void sameUser(String? before) {
    if (before == null || uid != before) {
      throw const FinanceFailure('Your login changed. Reopen payments.');
    }
  }

  @override
  Future<Map<String, dynamic>> call(
    String action,
    Map<String, dynamic> data,
  ) async {
    final before = uid;
    sameUser(before);
    if (auth.app.options.projectId != 'trustkeyper-app-staging' &&
        !auth.app.options.projectId.startsWith('demo-')) {
      throw const FinanceFailure(
        'This payment workspace is available on staging only.',
      );
    }
    try {
      final result = await functions
          .httpsCallable(
            'tk2Finance$action',
            options: HttpsCallableOptions(timeout: const Duration(minutes: 3)),
          )
          .call(data);
      sameUser(before);
      return Map<String, dynamic>.from(result.data as Map);
    } on FirebaseFunctionsException catch (error) {
      sameUser(before);
      throw FinanceFailure(
        error.message ?? 'Refresh payment status before retrying.',
      );
    }
  }

  @override
  Future<String> operation(String purpose) async {
    final before = uid;
    sameUser(before);
    final preferences = await SharedPreferences.getInstance();
    sameUser(before);
    final key = tk2LocalKey(
      'finance.request.$before.$purpose',
      project: auth.app.options.projectId,
    );
    final existing = preferences.getString(key);
    if (existing != null) return existing;
    final random = Random.secure();
    final value = List.generate(
      16,
      (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
    ).join();
    if (!await preferences.setString(key, value)) {
      throw const FinanceFailure(
        'The payment request could not be saved. Refresh before paying.',
      );
    }
    sameUser(before);
    return value;
  }

  @override
  Future<void> pay(String invoiceId) async {
    final before = uid;
    final response = await call('Begin', {'invoiceId': invoiceId});
    sameUser(before);
    if (response['checkout'] is! Map) return;
    final options = Map<String, dynamic>.from(response['checkout'] as Map);
    if (!(options['key'] as String? ?? '').startsWith('rzp_test_')) {
      throw const FinanceFailure('Only Razorpay Test checkout is allowed.');
    }
    final result = await checkout(options);
    sameUser(before);
    if (result['paymentId'] == null || result['signature'] == null) {
      throw const FinanceFailure(
        'Checkout did not confirm payment. Refresh its status before retrying.',
      );
    }
    await call('Confirm', {'invoiceId': invoiceId, ...result});
    sameUser(before);
  }
}
