import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/broker/data/private_documents.dart';
import 'package:trustkeyper/src/features/payments/data/live_visit_gateway.dart';

void main() {
  LiveRow valid() => {
    'state': 'ready',
    'mode': 'live',
    'amountPaise': 50000,
    'currency': 'INR',
    'checkout': {
      'amount': 50000,
      'key': 'rzp_live_Synthetic',
      'currency': 'INR',
      'order_id': 'order_Synthetic',
    },
  };
  test('Only the reviewed Live INR amount can launch checkout', () {
    expect(LiveVisitGateway.checkedOptions(valid(), 50000)['amount'], 50000);
    for (final row in [
      valid()..['amountPaise'] = 49999,
      valid()..['state'] = 'captured',
      valid()..['mode'] = 'test',
      valid()..['currency'] = 'USD',
    ]) {
      expect(
        () => LiveVisitGateway.checkedOptions(row, 50000),
        throwsA(isA<DocumentFailure>()),
      );
    }
    for (final change in [
      {'amount': 50001},
      {'currency': 'USD'},
      {'key': 'rzp_test_Synthetic'},
      {'order_id': 'bad'},
    ]) {
      final row = valid();
      (row['checkout'] as Map).addAll(change);
      expect(
        () => LiveVisitGateway.checkedOptions(row, 50000),
        throwsA(isA<DocumentFailure>()),
      );
    }
  });
  test('Requests do not collide and pending storage is per user', () {
    final ids = List.generate(100, (_) => LiveVisitGateway.newId()).toSet();
    expect(ids.length, 100);
    expect(
      ids.every((id) => RegExp(r'^[a-zA-Z0-9_-]{24}$').hasMatch(id)),
      isTrue,
    );
    expect(LiveVisitGateway('a').key, isNot(LiveVisitGateway('b').key));
  });
}
