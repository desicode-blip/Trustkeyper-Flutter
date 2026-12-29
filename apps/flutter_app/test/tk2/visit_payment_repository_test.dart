import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/broker/data/private_documents.dart';
import 'package:trustkeyper/src/tk2/data/visit_payment_repository.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

void main() {
  late String? uid;
  late Map<String, Map<String, dynamic>> saved;
  late List<(String, Map<String, dynamic>)> calls;
  late int opened;
  late int generated;
  late Map<String, dynamic> result;
  final time = DateTime(2027, 1, 1, 10);
  Map<String, dynamic> booking() => {
    'id': 'booking01',
    'state': 'captured',
    'mode': 'test',
    'amountPaise': 13700,
    'currency': 'INR',
    'visit': {
      'id': 'booking01',
      'customerUid': 'tenant',
      'listingId': 'home',
      'customerName': 'Test Tenant',
      'customerPhone': '+919000000123',
      'at': time.millisecondsSinceEpoch,
      'createdAt': 1,
      'fee': 137,
      'code': '4821',
      'paymentMode': 'test',
      'paymentStatus': 'captured',
    },
  };
  VisitPaymentRepository repository({
    bool live = false,
    VisitPaymentCall? call,
    Future<Map<String, String>> Function(Map<String, dynamic>)? checkout,
  }) => VisitPaymentRepository(
    live: live,
    currentUid: () => uid,
    newRequestId: () => 'request_${++generated}',
    load: (key) async => saved[key],
    save: (key, value) async {
      if (value == null) {
        saved.remove(key);
      } else {
        saved[key] = Map.from(value);
      }
    },
    call:
        call ??
        (action, data) async {
          calls.add((action, Map.from(data)));
          return action == 'tk2ConfirmVisitPayment' ? booking() : result;
        },
    checkout:
        checkout ??
        (options) async {
          opened++;
          return {
            'paymentId': 'pay_Synthetic01',
            'signature': 'synthetic-callback',
          };
        },
  );

  setUp(() {
    uid = 'tenant';
    saved = {};
    calls = [];
    opened = 0;
    generated = 0;
    result = {
      'id': 'booking01',
      'state': 'ready',
      'amountPaise': 13700,
      'checkout': {
        'key': 'rzp_test_Synthetic',
        'amount': 13700,
        'order_id': 'order_Synthetic01',
        'currency': 'INR',
      },
    };
  });

  test(
    'live property checkout pins the quote and recovers a lost callback',
    () async {
      var checks = 0;
      final receipt = booking()..['mode'] = 'live';
      (receipt['visit'] as Map)['paymentMode'] = 'live';
      result.addAll({'mode': 'live', 'currency': 'INR'});
      (result['checkout'] as Map)['key'] = 'rzp_live_Synthetic';
      final repo = repository(
        live: true,
        call: (action, data) async {
          calls.add((action, Map.from(data)));
          if (action == 'tk2BeginVisitPayment') return result;
          if (action == 'tk2VisitPaymentStatus') {
            return ++checks == 1 ? result : receipt;
          }
          throw const DocumentFailure('lost reply');
        },
      );
      await expectLater(
        repo.pay(
          listingId: 'home',
          name: 'Tenant',
          at: time,
          expectedAmountPaise: 13700,
        ),
        throwsA(isA<DocumentFailure>()),
      );
      expect(opened, 1);
      expect(calls.first.$2['expectedAmountPaise'], 13700);
      await expectLater(
        repo.pay(
          listingId: 'home',
          name: 'Tenant',
          at: time,
          expectedAmountPaise: 15000,
        ),
        throwsA(isA<DocumentFailure>()),
      );
      final visit = await repo.recover('home');
      expect(visit.code, isNotEmpty);
      expect(visit.listingId, 'home');
      expect(opened, 1);
      await repo.acknowledge('home', visit.id);
      expect(saved, isEmpty);
    },
  );

  test(
    'live flow rejects staging keys, missing quotes and another property receipt',
    () async {
      final repo = repository(live: true);
      await expectLater(
        repo.pay(listingId: 'home', name: 'Tenant', at: time),
        throwsA(isA<DocumentFailure>()),
      );
      expect(calls, isEmpty);
      await expectLater(
        repo.pay(
          listingId: 'home',
          name: 'Tenant',
          at: time,
          expectedAmountPaise: 13700,
        ),
        throwsA(isA<DocumentFailure>()),
      );
      expect(opened, 0);
      result = booking()..['mode'] = 'live';
      (result['visit'] as Map).addAll(<String, Object>{
        'paymentMode': 'live',
        'listingId': 'other',
      });
      await expectLater(repo.recover('home'), throwsA(isA<DocumentFailure>()));
      expect(saved, isNotEmpty);
    },
  );

  test(
    'free live visit issues a booking code without opening checkout',
    () async {
      result = booking()
        ..addAll({'mode': 'live', 'amountPaise': 0, 'state': 'free'});
      (result['visit'] as Map).addAll(<String, Object>{
        'paymentMode': 'free',
        'paymentStatus': 'free',
        'fee': 0,
      });
      final visit = await repository(live: true).pay(
        listingId: 'home',
        name: 'Tenant',
        at: time,
        expectedAmountPaise: 0,
      );
      expect(visit.code, isNotEmpty);
      expect(opened, 0);
    },
  );

  test(
    'checkout uses the server order and confirms before accepting a visit',
    () async {
      final repo = repository(
        checkout: (options) async {
          opened++;
          expect(options['amount'], 13700);
          expect(options['order_id'], 'order_Synthetic01');
          return {
            'paymentId': 'pay_Synthetic01',
            'signature': 'synthetic-callback',
          };
        },
      );
      final visit = await repo.pay(
        listingId: 'home',
        name: 'Test Tenant',
        at: time,
      );
      expect(visit.paymentStatus, 'captured');
      expect(calls.map((call) => call.$1), [
        'tk2BeginVisitPayment',
        'tk2ConfirmVisitPayment',
      ]);
      expect(calls.first.$2.containsKey('amount'), isFalse);
      expect(calls.last.$2['gatewayPaymentId'], 'pay_Synthetic01');
      expect(opened, 1);
      expect(saved.singleValue['visitId'], visit.id);
      await repo.acknowledge('home', visit.id);
      expect(saved, isEmpty);
    },
  );

  test(
    'a free booking bypasses checkout and survives until journey acknowledgement',
    () async {
      result = booking()..['state'] = 'free';
      final repo = repository();
      final visit = await repo.pay(
        listingId: 'home',
        name: 'Test Tenant',
        at: time,
      );
      expect(visit.id, 'booking01');
      expect(opened, 0);
      await repo.acknowledge('home', 'wrong-visit');
      expect(saved, isNotEmpty);
    },
  );

  test(
    'lost begin response preserves and reuses the same request after restart',
    () async {
      final repo = repository(
        call: (action, data) async {
          calls.add((action, Map.from(data)));
          throw const DocumentFailure('Synthetic lost response');
        },
      );
      await expectLater(
        repo.pay(listingId: 'home', name: 'Test Tenant', at: time),
        throwsA(isA<DocumentFailure>()),
      );
      final original = saved.singleValue['requestId'];
      result = booking();
      await repository().pay(listingId: 'home', name: 'Test Tenant', at: time);
      expect(calls.last.$2['requestId'], original);
      expect(generated, 1);
    },
  );

  test('status recovery never opens or creates another checkout', () async {
    final repo = repository(
      checkout: (_) async =>
          throw const DocumentFailure('Synthetic closed checkout'),
    );
    await expectLater(
      repo.pay(listingId: 'home', name: 'Test Tenant', at: time),
      throwsA(isA<DocumentFailure>()),
    );
    result = booking();
    expect((await repository().recover('home')).id, 'booking01');
    expect(calls.last.$1, 'tk2VisitPaymentStatus');
    expect(opened, 0);
    expect(generated, 1);
  });

  test(
    'authorized or uncertain results never become a successful booking',
    () async {
      final repo = repository(
        call: (action, data) async =>
            action == 'tk2BeginVisitPayment' ? result : {'state': 'ready'},
      );
      await expectLater(
        repo.pay(listingId: 'home', name: 'Test Tenant', at: time),
        throwsA(isA<DocumentFailure>()),
      );
      expect(saved, isNotEmpty);
    },
  );

  test(
    'session change during checkout prevents confirmation under another account',
    () async {
      final repo = repository(
        checkout: (_) async {
          uid = 'other';
          return {
            'paymentId': 'pay_Synthetic01',
            'signature': 'synthetic-callback',
          };
        },
      );
      await expectLater(
        repo.pay(listingId: 'home', name: 'Test Tenant', at: time),
        throwsA(isA<DocumentFailure>()),
      );
      expect(calls.map((c) => c.$1), ['tk2BeginVisitPayment']);
      expect(saved.keys.single, contains('_tenant_'));
      await expectLater(repo.recover('home'), throwsA(isA<DocumentFailure>()));
    },
  );

  test('repeated taps cannot open simultaneous checkouts', () async {
    final blocked = Completer<Map<String, String>>();
    final repo = repository(checkout: (_) => blocked.future);
    final first = repo.pay(listingId: 'home', name: 'Test Tenant', at: time);
    await Future<void>.delayed(Duration.zero);
    await expectLater(
      repo.pay(listingId: 'home', name: 'Test Tenant', at: time),
      throwsA(isA<DocumentFailure>()),
    );
    blocked.complete({
      'paymentId': 'pay_Synthetic01',
      'signature': 'synthetic-callback',
    });
    await first;
    expect(generated, 1);
  });

  test(
    'cancel pending checkout requires server confirmation before clearing retry identity',
    () async {
      final repo = repository(
        checkout: (_) async =>
            throw const DocumentFailure('Synthetic closed checkout'),
      );
      await expectLater(
        repo.pay(listingId: 'home', name: 'Test Tenant', at: time),
        throwsA(isA<DocumentFailure>()),
      );
      result = {'state': 'abandoned'};
      await repo.abandon('home');
      expect(calls.last.$1, 'tk2AbandonVisitPayment');
      expect(saved, isEmpty);
    },
  );

  test(
    'earliest slot rounds seconds up and never violates server one-hour lead',
    () {
      final now = DateTime(2027, 1, 4, 14, 5, 37, 250);
      final earliest = Tk2Listing.example.earliestVisit(now, now)!;
      expect(earliest, DateTime(2027, 1, 4, 15, 10));
      expect(
        earliest.difference(now),
        greaterThanOrEqualTo(const Duration(hours: 1)),
      );
    },
  );

  test('exact paise and refund status survive persistence', () {
    final visit = Tk2Visit.fromJson({
      ...booking()['visit'] as Map<String, dynamic>,
      'status': 'customerCancelled',
      'refundStatus': 'pending',
      'refundAmountPaise': 13426,
    });
    final restored = Tk2Visit.fromJson(
      Map<String, dynamic>.from(visit.toJson()),
    );
    expect(restored.feeStatus, 'refundPending');
    expect(restored.refundAmountPaise, 13426);
    expect(Tk2Store.moneyPaise(13426), '₹134.26');
    expect(Tk2Store.moneyPaise(6850), '₹68.50');
  });

  test(
    'refund retry identifies the existing visit without submitting a new amount',
    () async {
      await repository().cancel('booking01', 'customerCancelled');
      expect(calls.single.$1, 'tk2CancelVisit');
      expect(calls.single.$2, {
        'visitId': 'booking01',
        'status': 'customerCancelled',
      });
      expect(opened, 0);
      expect(generated, 0);
    },
  );
}

extension on Map<String, Map<String, dynamic>> {
  Map<String, dynamic> get singleValue => values.single;
}
