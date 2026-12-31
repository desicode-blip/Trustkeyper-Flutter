import '../features/account/data/account_gateway.dart';
import '../features/auth/data/firebase_auth_service.dart' show FirebaseAuthFailure;
import 'data/broker_relogin.dart';
import 'tk2_cloud.dart';
import 'tk2_store.dart';
import 'tk2_sync.dart';

/// The main app's account screens (My details, Bank, Delete account) run
/// unchanged in TrustKeeper 2 through this gateway. Demo build: details are
/// kept on the phone in [Tk2Store]; the email code is 123456.
/// The cloud pilot uses phone sign-in while broker profile email is pending.
class Tk2AccountGateway implements AccountGateway, AccountReloginGateway {
  Tk2AccountGateway(this.store) : _owner = store.recordOwner, _cloud = store.sync;
  final String _owner;
  final Tk2Sync? _cloud;
  final Tk2Store store;
  BrokerRelogin? _relogin;

  static const demoCode = '123456';

  Map<String, dynamic> get _values => {
    'displayName': store.brokerName,
    'phone': store.brokerPhone,
    'phoneVerified': store.brokerPhone.isNotEmpty,
    'email': '',
    'emailVerified': false,
    'city': '',
    'reraNumber': '',
    'language': 'en',
    'bankName': '',
    'bankAccountLast4': '',
    'bankVerified': false,
    ...store.account,
    if (store.sync != null) 'emailVerified': false,
  };

  @override
  Future<AccountProfileData> read() async => AccountProfileData(_values);

  @override
  Future<AccountProfileData> save(Map<String, dynamic> details) async {
    final allowed = {...details};
    if (store.sync != null) {
      allowed.remove('email');
      allowed.remove('emailVerified');
    }
    await store.saveAccount(allowed);
    return AccountProfileData(_values);
  }

  @override
  Future<String> requestEmail(String email) async {
    if (store.sync != null) throw StateError('Broker email verification is unavailable during the staging pilot.');
    return 'tk2-email';
  }

  @override
  Future<void> verifyEmail(String email, String challenge, String code) async {
    if (store.sync != null) throw StateError('Broker email verification is unavailable during the staging pilot.');
    if (challenge != 'tk2-email' || code != demoCode) {
      throw StateError('That code is not right. Demo code: $demoCode.');
    }
    await store.saveAccount({'email': email, 'emailVerified': true});
  }

  void _checkSession() {
    if (_cloud != store.sync || _owner != store.recordOwner) {
      throw StateError('Account changed. Open your profile again.');
    }
  }

  @override
  Future<Map<String, dynamic>> closure() async {
    _checkSession();
    final cloud = _cloud;
    if (cloud != null) return cloud.closure(_owner);
    return {'canClose': true, 'blockers': <String>[], 'duePaise': 0, 'requiresLogin': false, 'permanent': true, 'status': 'open'};
  }

  @override
  Future<Map<String, dynamic>> close({required String reason, required String note}) async {
    _checkSession();
    await store.wipe(expectedUid: _owner);
    return {'closed': true, 'recordsRetained': _cloud != null};
  }

  @override
  String get reloginPhone => store.brokerPhone;

  @override
  Future<void> sendReloginCode() async {
    _checkSession();
    final relogin = _relogin = BrokerRelogin(Tk2Cloud.auth, _owner);
    final message = await relogin.send();
    if (message != null) throw FirebaseAuthFailure(message);
  }

  @override
  Future<void> confirmRelogin(String code) async {
    _checkSession();
    final message = await _relogin?.confirm(code) ?? (_relogin == null ? 'Request a new code.' : null);
    if (message != null) throw FirebaseAuthFailure(message);
  }

  @override
  Future<void> logout() => store.sync != null ? store.signOut() : store.setBroker('', '');
}
