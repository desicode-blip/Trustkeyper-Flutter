import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/tk2/data/broker_closure.dart';
import 'package:trustkeyper/src/tk2/tk2_account.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final now = DateTime.utc(2026, 12, 23, 12);
  Map<String, dynamic> check({
    DateTime? auth,
    String uid = 'one',
    bool synced = true,
    bool booked = false,
    bool dealing = false,
  }) => brokerClosure(
    owner: 'one',
    session: uid,
    authenticatedAt: auth,
    now: now,
    synced: synced,
    booked: booked,
    dealing: dealing,
  );

  test('closure requires a recent sign-in by the same property agent', () {
    expect(check(auth: now)['canClose'], true);
    for (final result in [
      check(),
      check(auth: now, uid: 'two'),
      check(auth: now.add(const Duration(seconds: 1))),
      check(auth: now.subtract(const Duration(minutes: 4))),
    ]) {
      expect(result['canClose'], false);
      expect(result['requiresLogin'], true);
    }
  });

  test('pending changes and booked visits block closure independently', () {
    expect(check(auth: now, synced: false)['canClose'], false);
    expect(check(auth: now, booked: true)['canClose'], false);
    expect(check(auth: now, dealing: true)['canClose'], false);
    expect(
      check(auth: now, booked: true, synced: false)['blockers'],
      hasLength(2),
    );
  });

  test('a stale confirmation cannot erase a new session', () async {
    SharedPreferences.setMockInitialValues({});
    final store = Tk2Store.forTest();
    await store.load();
    await store.bindRecords('one', '+12025550123');
    final gateway = Tk2AccountGateway(store);
    await store.bindRecords('two', '+12025550124');
    await store.setBroker('Second', '+12025550124');
    await expectLater(gateway.closure(), throwsStateError);
    await expectLater(
      gateway.close(reason: 'test', note: ''),
      throwsStateError,
    );
    expect(store.recordOwner, 'two');
    expect(store.brokerName, 'Second');
  });
}
