import 'dart:convert';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../features/broker/data/private_documents.dart';
import '../../features/payments/data/gateway_checkout.dart';
import '../../core/startup/tk2_local_scope.dart';
import 'visit_payment_repository.dart';

VisitPaymentRepository firebaseVisitPayments() => VisitPaymentRepository(
  currentUid: () => FirebaseAuth.instance.currentUser?.uid,
  newRequestId: () =>
      FirebaseFirestore.instance.collection('tk2VisitPayments').doc().id,
  call: (action, data) async {
    try {
      final result = await FirebaseFunctions.instanceFor(region: 'asia-south1')
          .httpsCallable(
            action,
            options: HttpsCallableOptions(timeout: const Duration(seconds: 90)),
          )
          .call<Map<String, dynamic>>(data);
      return result.data;
    } on FirebaseFunctionsException catch (error) {
      throw DocumentFailure(
        error.message ??
            'Payment status is uncertain. Check status before paying again.',
      );
    }
  },
  load: (name) async {
    final key = tk2LocalKey(
      name,
      project: FirebaseAuth.instance.app.options.projectId,
    );
    final value = (await SharedPreferences.getInstance()).getString(key);
    if (value == null) return null;
    try {
      return Map<String, dynamic>.from(jsonDecode(value) as Map);
    } catch (_) {
      throw const DocumentFailure(
        'Saved checkout needs review. Check your bookings before starting another payment.',
      );
    }
  },
  save: (name, value) async {
    final key = tk2LocalKey(
      name,
      project: FirebaseAuth.instance.app.options.projectId,
    );
    final preferences = await SharedPreferences.getInstance();
    final saved = value == null
        ? await preferences.remove(key)
        : await preferences.setString(key, jsonEncode(value));
    if (!saved) {
      throw const DocumentFailure(
        'Checkout could not be saved safely. Check your bookings before paying again.',
      );
    }
  },
  checkout: openGatewayCheckout,
);
