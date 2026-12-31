import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/features/account/data/account_gateway.dart';
import 'package:trustkeyper/src/features/auth/data/firebase_auth_service.dart';
import 'package:trustkeyper/src/tk2/tk2_account.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

class _User extends Fake implements User {
  @override
  String get uid => 'broker';
  @override
  String? phoneNumber = '+910000000000';
  @override
  String? get email => 'synthetic@example.test';
  int refreshed = 0;
  @override
  Future<String?> getIdToken([bool forceRefresh = false]) async => 'token${refreshed++}';
}

class _Auth extends Fake implements FirebaseAuth {
  User? user = _User();
  @override
  User? get currentUser => user;
}

class _Login extends Fake implements FirebaseAuthService {
  final calls = <String>[];
  @override
  Future<String> requestEmailOtp(String email) async {
    calls.add('send $email');
    return 'challenge';
  }

  @override
  Future<AuthResult> verifyEmailOtp({required String email, required String code, required String challengeId}) async {
    calls.add('verify $email $code $challengeId');
    return const AuthResult(route: '/broker');
  }
}

class _Functions extends Fake implements FirebaseFunctions {
  _Functions(this.answer);
  final Future<Object?> Function(String name, Object? input) answer;
  @override
  HttpsCallable httpsCallable(String name, {HttpsCallableOptions? options}) => _Callable(name, answer);
}

class _Callable extends Fake implements HttpsCallable {
  _Callable(this.name, this.answer);
  final String name;
  final Future<Object?> Function(String, Object?) answer;
  @override
  Future<HttpsCallableResult<T>> call<T>([dynamic parameters]) async => _Result<T>(await answer(name, parameters) as T);
}

class _Result<T> extends Fake implements HttpsCallableResult<T> {
  _Result(this.data);
  @override
  final T data;
}

void main() {
  late Tk2Store store;
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    deletingAccountUid = '';
    store = Tk2Store.forTest()..recordOwner = 'broker'..brokerName = 'Synthetic';
  });
  tearDown(() => deletingAccountUid = '');

  Tk2LiveAccountGateway gateway(Future<Object?> Function(String, Object?) answer, {_Auth? auth}) =>
      Tk2LiveAccountGateway(store, functions: _Functions(answer), auth: auth ?? _Auth());

  test('a confirmed deletion clears this phone', () async {
    final result = await gateway((name, input) async {
      expect(name, 'closeAccount');
      expect((input! as Map)['confirmed'], true);
      expect(deletingAccountUid, 'broker');
      return {'closed': true, 'permanent': true};
    }).close(reason: '', note: '');
    expect(result['closed'], true);
    expect(store.brokerName, '');
    expect(store.recordOwner, '');
  });

  test('a refusal keeps everything and the normal paused screen', () async {
    final refused = gateway((_, _) async => throw FirebaseFunctionsException(code: 'failed-precondition', message: 'Booked'));
    await expectLater(refused.close(reason: '', note: ''), throwsA(isA<FirebaseFunctionsException>()));
    expect(store.brokerName, 'Synthetic');
    expect(deletingAccountUid, '');
  });

  test('a half-finished deletion keeps the screen open for a retry', () async {
    final failed = gateway((_, _) async => throw FirebaseFunctionsException(code: 'unavailable', message: 'Try again'));
    await expectLater(failed.close(reason: '', note: ''), throwsA(isA<FirebaseFunctionsException>()));
    expect(store.brokerName, 'Synthetic');
    expect(deletingAccountUid, 'broker');
  });

  test('an account without a phone number gets the code by email', () async {
    final user = _User()..phoneNumber = null;
    final auth = _Auth()..user = user;
    final login = _Login();
    final live = Tk2LiveAccountGateway(store, functions: _Functions((_, _) async => null), auth: auth, login: login);
    expect(live.reloginEmail, 'synthetic@example.test');
    await expectLater(live.confirmRelogin('123456'), throwsA(isA<FirebaseAuthFailure>()));
    await live.sendReloginCode();
    await live.confirmRelogin('123456');
    expect(login.calls, ['send synthetic@example.test', 'verify synthetic@example.test 123456 challenge']);
    expect(user.refreshed, 1);
    auth.user = null;
    await expectLater(live.sendReloginCode(), throwsA(isA<FirebaseAuthFailure>()));
    // With a number, the code always goes to the phone.
    expect(gateway((_, _) async => null).reloginEmail, '');
  });

  test('another login never deletes this account', () async {
    final other = gateway((_, _) async => fail('must not call the server'), auth: _Auth()..user = null);
    await expectLater(other.close(reason: '', note: ''), throwsStateError);
  });
}
