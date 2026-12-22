import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/admin/data/broker_portal_sample.dart';
import 'package:trustkeyper/src/features/admin/presentation/admin_auth_screen.dart';
import 'package:trustkeyper/src/features/admin/presentation/broker_portal_screen.dart';
import 'package:trustkeyper/src/tkweb/tkweb_admin.dart';

class _Auth implements AdminAuthGateway {
  _Auth(this.admin);
  bool admin;

  @override
  Future<bool> hasAdminAccess() async => admin;
  @override
  Future<void> signOut() async => admin = false;
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Future<void> _open(WidgetTester t, _Auth auth) async {
  t.view.devicePixelRatio = 1;
  t.view.physicalSize = const Size(1440, 900);
  addTearDown(t.view.reset);
  await t.pumpWidget(
    TkwAdminApp(auth: auth, gateway: SampleBrokerPortalGateway(), oldTools: const Text('Old panel')),
  );
  await t.pumpAndSettle();
}

void main() {
  testWidgets('Someone who is not an admin only sees the login', (t) async {
    await _open(t, _Auth(false));
    expect(find.byType(AdminLoginScreen), findsOneWidget);
    expect(find.byType(BrokerPortalScreen), findsNothing);
  });

  testWidgets('An admin gets the brokers, the old tools and back, then logs out', (t) async {
    await _open(t, _Auth(true));
    expect(find.byType(BrokerPortalScreen), findsOneWidget);
    await t.tap(find.text('Old app tools'));
    await t.pumpAndSettle();
    expect(find.text('Old panel'), findsOneWidget);
    await t.tap(find.text('Back to brokers'));
    await t.pumpAndSettle();
    expect(find.byType(BrokerPortalScreen), findsOneWidget);
    await t.tap(find.text('Log out'));
    await t.pumpAndSettle();
    expect(find.byType(AdminLoginScreen), findsOneWidget);
    expect(find.byType(BrokerPortalScreen), findsNothing);
  });
}
