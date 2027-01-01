import '../../features/payments/data/live_visit_gateway.dart';
import '../tk2_store.dart' show Tk2Visit;
import '../../features/broker/data/private_documents.dart';

typedef VisitPaymentCall =
    Future<Map<String, dynamic>> Function(
      String action,
      Map<String, dynamic> data,
    );

/// Checkout orchestration only. Amounts, booking, codes and refunds are owned by
/// the Python service. A persisted request survives a closed tab or lost callback.
class VisitPaymentRepository {
  VisitPaymentRepository({
    required this.call,
    required this.currentUid,
    required this.load,
    required this.save,
    required this.newRequestId,
    required this.checkout,
    this.live = false,
  });

  final bool live;
  final VisitPaymentCall call;
  final String? Function() currentUid;
  final Future<Map<String, dynamic>?> Function(String key) load;
  final Future<void> Function(String key, Map<String, dynamic>? value) save;
  final String Function() newRequestId;
  final Future<Map<String, String>> Function(Map<String, dynamic> options)
  checkout;
  bool _working = false;

  Future<T> _once<T>(Future<T> Function() operation) async {
    if (_working) {
      throw const DocumentFailure(
        'A checkout is already in progress. Wait for it to finish.',
      );
    }
    _working = true;
    try {
      return await operation();
    } finally {
      _working = false;
    }
  }

  String _identity() {
    final uid = currentUid();
    if (uid == null || uid.isEmpty) {
      throw const DocumentFailure('Sign in with your phone to book.');
    }
    return uid;
  }

  void _sameAccount(String uid) {
    if (currentUid() != uid) {
      throw const DocumentFailure('Your account changed. Reopen the booking.');
    }
  }

  String _key(String uid, String listingId) =>
      'tk2_visit_checkout_${uid}_$listingId';

  Future<Tk2Visit> pay({
    required String listingId,
    required String name,
    required DateTime at,
    int? expectedAmountPaise,
  }) => _once(
    () => _pay(
      listingId: listingId,
      name: name,
      at: at,
      amount: expectedAmountPaise,
    ),
  );

  Future<Tk2Visit> _pay({
    required String listingId,
    required String name,
    required DateTime at,
    required int? amount,
  }) async {
    if (live &&
        (amount == null ||
            (amount != 0 &&
                (amount < 1000 || amount > 50000 || amount % 100 != 0)))) {
      throw const DocumentFailure('Check the visit fee with the property agent.');
    }
    final uid = _identity();
    final key = _key(uid, listingId);
    var pending = await load(key);
    _sameAccount(uid);
    if (pending != null &&
        (pending['at'] != at.millisecondsSinceEpoch ||
            (live && pending['expectedAmountPaise'] != amount))) {
      throw const DocumentFailure(
        'Check your earlier payment before changing the visit time.',
      );
    }
    pending ??= {
      'requestId': newRequestId(),
      if (live) 'expectedAmountPaise': amount,
      'listingId': listingId,
      'at': at.millisecondsSinceEpoch,
    };
    await save(key, pending);
    _sameAccount(uid);
    var result = await call('tk2BeginVisitPayment', {...pending, 'name': name});
    _sameAccount(uid);
    if (result['visit'] == null) {
      final options = live
          ? LiveVisitGateway.checkedOptions(result, amount!)
          : result['checkout'];
      if (options is! Map ||
          (!live &&
              !(options['key'] as String? ?? '').startsWith('rzp_test_'))) {
        throw const DocumentFailure(
          'Your order is being checked. Tap Check payment status before paying again.',
        );
      }
      final id = result['id'];
      try {
        final callback = await checkout(Map<String, dynamic>.from(options));
        _sameAccount(uid);
        result = await call('tk2ConfirmVisitPayment', {
          'paymentId': id,
          'gatewayPaymentId': callback['paymentId'],
          'signature': callback['signature'],
        });
      } on DocumentFailure {
        if (!live) rethrow;
        _sameAccount(uid);
        result = await call('tk2VisitPaymentStatus', {
          'requestId': pending['requestId'],
        });
        if (result['visit'] == null) rethrow;
      }
      _sameAccount(uid);
      if (live && result['id'] != id) {
        throw const DocumentFailure(
          'Check the original booking before continuing.',
        );
      }
    }
    return _finish(uid, key, result);
  }

  Future<Tk2Visit> recover(String listingId) =>
      _once(() => _recover(listingId));

  Future<Tk2Visit> _recover(String listingId) async {
    final uid = _identity();
    final key = _key(uid, listingId);
    final pending = await load(key);
    _sameAccount(uid);
    if (pending == null) {
      throw const DocumentFailure(
        'No pending payment on this device. You can book a visit.',
      );
    }
    final result = await call('tk2VisitPaymentStatus', {
      'requestId': pending['requestId'],
    });
    _sameAccount(uid);
    return _finish(uid, key, result);
  }

  Future<Tk2Visit> _finish(
    String uid,
    String key,
    Map<String, dynamic> result,
  ) async {
    if (!const ['captured', 'free'].contains(result['state']) ||
        result['visit'] is! Map) {
      throw const DocumentFailure(
        'Payment is not captured yet. Check payment status, or continue the same checkout.',
      );
    }
    final visit = Tk2Visit.fromJson(
      Map<String, dynamic>.from(result['visit'] as Map),
    );
    if (visit.id.isEmpty || visit.customerUid != uid || visit.code.isEmpty) {
      throw const DocumentFailure(
        'Your booking is being checked. Tap Check payment status.',
      );
    }
    _sameAccount(uid);
    final pending = await load(key);
    _sameAccount(uid);
    if (live &&
        (pending == null ||
            result['mode'] != 'live' ||
            result['currency'] != 'INR' ||
            result['amountPaise'] != pending['expectedAmountPaise'] ||
            result['state'] != (visit.fee == 0 ? 'free' : 'captured') ||
            visit.paymentStatus != result['state'] ||
            visit.listingId != pending['listingId'] ||
            visit.at != pending['at'] ||
            visit.fee * 100 != pending['expectedAmountPaise'] ||
            visit.paymentMode != (visit.fee == 0 ? 'free' : 'live') ||
            visit.id != result['id'])) {
      throw const DocumentFailure('Check your booking before paying again.');
    }
    if (pending == null) {
      throw const DocumentFailure('Reopen your booking to check its status.');
    }
    await save(key, {...pending, 'visitId': visit.id});
    _sameAccount(uid);
    return visit;
  }

  /// Called only after the booking/journey has been saved locally.
  Future<void> acknowledge(String listingId, String visitId) async {
    final uid = _identity();
    final key = _key(uid, listingId);
    final pending = await load(key);
    _sameAccount(uid);
    if (pending?['visitId'] == visitId) await save(key, null);
  }

  Future<void> abandon(String listingId) => _once(() async {
    final uid = _identity();
    final key = _key(uid, listingId);
    final pending = await load(key);
    _sameAccount(uid);
    if (pending == null) return;
    final result = await call('tk2AbandonVisitPayment', {
      'requestId': pending['requestId'],
    });
    _sameAccount(uid);
    if (result['state'] != 'abandoned') {
      throw const DocumentFailure(
        'Check payment status before changing the visit.',
      );
    }
    await save(key, null);
  });

  Future<void> cancel(String visitId, String status) => _once(() async {
    final uid = _identity();
    await call('tk2CancelVisit', {'visitId': visitId, 'status': status});
    _sameAccount(uid);
  });
}
