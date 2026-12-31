import 'dart:math';

import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:intl/intl.dart';

/// Rent paid from the tenant's bank straight to the owner. TrustKeyper never
/// receives it. The rules live on the server (functions/.../direct_rent); this
/// file only reads and sends.
class RentData {
  RentData(Map<dynamic, dynamic> data) : data = Map<String, dynamic>.from(data);
  final Map<String, dynamic> data;

  String text(String key) => data[key] is String ? data[key] as String : '';
  int amount(String key) => data[key] is num ? (data[key] as num).toInt() : 0;
  bool flag(String key) => data[key] == true;
  RentData child(String key) =>
      RentData(data[key] is Map ? data[key] as Map : const {});
  bool has(String key) => data[key] is Map && (data[key] as Map).isNotEmpty;
  List<RentData> rows(String key) => [
    for (final row in data[key] is List ? data[key] as List : const [])
      if (row is Map) RentData(row),
  ];
  List<String> words(String key) => [
    for (final word in data[key] is List ? data[key] as List : const [])
      if (word is String) word,
  ];
}

class RentFailure implements Exception {
  const RentFailure(this.message);
  final String message;
  @override
  String toString() => message;
}

abstract interface class RentGateway {
  /// One callable, without its "tkRent" beginning, e.g. "Home" or "AdminOverview".
  Future<RentData> call(String action, [Map<String, dynamic> data]);
}

class FirebaseRentGateway implements RentGateway {
  FirebaseRentGateway({FirebaseAuth? auth, FirebaseFunctions? functions})
    : auth = auth ?? FirebaseAuth.instance,
      functions =
          functions ?? FirebaseFunctions.instanceFor(region: 'asia-south1');
  final FirebaseAuth auth;
  final FirebaseFunctions functions;

  /// Staging and local tests always ask the server's switch. The production app
  /// does not even ask, unless it is built with this setting.
  static bool get available {
    if (Firebase.apps.isEmpty) return false;
    final project = Firebase.app().options.projectId;
    return project == 'trustkeyper-app-staging' ||
        project.startsWith('demo-') ||
        const bool.fromEnvironment('TK_DIRECT_RENT');
  }

  @override
  Future<RentData> call(
    String action, [
    Map<String, dynamic> data = const {},
  ]) async {
    final uid = auth.currentUser?.uid;
    if (uid == null) throw const RentFailure('Sign in first.');
    try {
      final result = await functions
          .httpsCallable(
            'tkRent$action',
            options: HttpsCallableOptions(timeout: const Duration(minutes: 1)),
          )
          .call<dynamic>(data);
      if (auth.currentUser?.uid != uid) {
        throw const RentFailure('Your login changed. Open this page again.');
      }
      return RentData(result.data as Map);
    } on FirebaseFunctionsException catch (error) {
      throw RentFailure(
        ['internal', 'unavailable', 'not-found'].contains(error.code) &&
                (error.message ?? '').length < 12
            ? 'No connection. Check the payment status before you pay again.'
            : error.message ?? 'Something went wrong. Try again.',
      );
    }
  }
}

/// Stands in for the phone number where TrustKeyper itself gets a part.
const rentUs = 'trustkeyper';

String rentRequestId() {
  final random = Random.secure();
  return List.generate(
    16,
    (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
  ).join();
}

String rentMoney(int paise) => NumberFormat.currency(
  locale: 'en_IN',
  symbol: '₹',
  decimalDigits: paise % 100 == 0 ? 0 : 2,
).format(paise / 100);

const _months = [
  'January', 'February', 'March', 'April', 'May', 'June', //
  'July', 'August', 'September', 'October', 'November', 'December',
];

/// "2027-01" → "January 2027".
String rentMonth(String month) {
  final number = month.length == 7 ? int.tryParse(month.substring(5)) ?? 0 : 0;
  return number < 1 || number > 12
      ? month
      : '${_months[number - 1]} ${month.substring(0, 4)}';
}

/// "2027-01-05" → "5 Jan 2027".
String rentDay(String day) {
  final date = DateTime.tryParse(day);
  return date == null
      ? day
      : '${date.day} ${_months[date.month - 1].substring(0, 3)} ${date.year}';
}

/// A time in India, whatever the phone is set to.
String rentTime(int ms) {
  if (ms <= 0) return '';
  final d = DateTime.fromMillisecondsSinceEpoch(
    ms,
    isUtc: true,
  ).add(const Duration(hours: 5, minutes: 30));
  final hour = (d.hour + 11) % 12 + 1;
  return '${d.day} ${_months[d.month - 1].substring(0, 3)} ${d.year}, '
      '$hour:${d.minute.toString().padLeft(2, '0')} ${d.hour < 12 ? 'AM' : 'PM'}';
}

/// "75,000" or "75000.50" → paise. Null when it is not an amount.
int? rentPaise(String typed) {
  final text = typed.replaceAll(RegExp(r'[₹,\s]'), '');
  if (!RegExp(r'^\d{1,7}(\.\d{1,2})?$').hasMatch(text)) return null;
  final parts = text.split('.');
  final paise =
      int.parse(parts.first) * 100 +
      (parts.length == 1 ? 0 : int.parse(parts.last.padRight(2, '0')));
  return paise > 0 ? paise : null;
}

/// (label, pill colour) for one rent month.
(String, String) rentState(RentData invoice) => switch (invoice.text('state')) {
  'paid' => (
    switch (invoice.text('verification')) {
      'owner_told_office' => 'Paid · owner told TrustKeyper',
      'office_confirmed' => 'Paid · TrustKeyper confirmed',
      'everyone_confirmed' => 'Paid · everyone confirmed',
      _ => 'Paid · owner confirmed',
    },
    'ok',
  ),
  'awaiting_confirmation' => (
    invoice.text('kind') == 'fee' || invoice.amount('together') > 1
        ? 'Sent · waiting to be confirmed'
        : 'Waiting for the owner to confirm',
    'wait',
  ),
  'payment_initiated' => ('Payment started', 'wait'),
  'disputed' => (
    invoice.text('kind') == 'fee' || invoice.amount('together') > 1
        ? 'A payment was not received'
        : 'Owner has not received it',
    'need',
  ),
  'partly_paid' => (
    invoice.amount('together') > 1 ? 'Part sent' : 'Part paid',
    'wait',
  ),
  _ => invoice.flag('overdue') ? ('Overdue', 'need') : ('Due', 'info'),
};

/// (label, pill colour) for one payment.
(String, String) rentAttemptState(RentData attempt) =>
    switch (attempt.text('state')) {
      'confirmed' => (
        switch (attempt.text('confirmedSource')) {
          'owner_told_office' => 'Received · owner told TrustKeyper',
          'office_confirmed' => 'Received · TrustKeyper confirmed',
          _ => 'Received · owner confirmed',
        },
        'ok',
      ),
      'awaiting' => ('Waiting to be confirmed', 'wait'),
      'disputed' => ('Not received', 'need'),
      'failed' => ('Failed', 'mute'),
      'cancelled' => ('Cancelled', 'mute'),
      _ => ('Started', 'wait'),
    };

String rentMethod(RentData attempt) => switch (attempt.text('method')) {
  'bank' => 'Bank transfer',
  'upi_qr' => 'UPI QR code',
  'upi_copy' => 'UPI ID',
  _ => 'UPI app',
};
