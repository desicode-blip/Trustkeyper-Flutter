import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/auth/data/account_roles.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_desk_gate.dart';

class _Gateway implements AccountRoleGateway {
  _Gateway(this.deskAccess, {this.fail = false});
  final bool deskAccess;
  final bool fail;
  @override
  Future<AccountRoles> read() async {
    if (fail) throw StateError('offline');
    return AccountRoles(
      name: 'Raj',
      roles: const ['broker'],
      deskAccess: deskAccess,
    );
  }

  @override
  Future<String> select(String role) async => '/broker';
  @override
  Future<String> add(String role) async => '/broker';
}

void main() {
  Future<List<Uri>> pump(
    WidgetTester tester,
    AccountRoleGateway gateway,
  ) async {
    final opened = <Uri>[];
    await tester.pumpWidget(
      MaterialApp(
        home: BrokerDeskGate(
          gateway: gateway,
          openLink: (uri) async {
            opened.add(uri);
            return true;
          },
        ),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    return opened;
  }

  testWidgets('authorised property agent is sent to the Rental Desk', (tester) async {
    final opened = await pump(tester, _Gateway(true));
    expect(opened.single.toString(), rentalDeskUrl);
    expect(find.text('Taking you to the Rental Desk...'), findsOneWidget);
  });

  testWidgets(
    'anyone else sees the contact-admin message and is not sent anywhere',
    (tester) async {
      final opened = await pump(tester, _Gateway(false));
      expect(opened, isEmpty);
      expect(
        find.text('You are not authorised as a property agent yet'),
        findsOneWidget,
      );
      expect(find.textContaining('+91 8088516875'), findsWidgets);
    },
  );

  testWidgets('a failed check never lets the person in', (tester) async {
    final opened = await pump(tester, _Gateway(true, fail: true));
    expect(opened, isEmpty);
    expect(find.text('Try again'), findsOneWidget);
  });
}
