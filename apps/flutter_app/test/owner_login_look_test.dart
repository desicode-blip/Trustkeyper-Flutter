import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:trustkeyper/src/core/theme/app_theme.dart';
import 'package:trustkeyper/src/core/widgets/phone_frame.dart';
import 'package:trustkeyper/src/features/auth/presentation/approved_auth_widgets.dart';
import 'package:trustkeyper/src/features/auth/presentation/auth_screens.dart';
import 'package:trustkeyper/src/features/auth/presentation/login_method.dart';

void main() {
  Future<GoRouter> open(WidgetTester tester, Size size, String at) async {
    tester.view
      ..physicalSize = size
      ..devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final router = GoRouter(
      initialLocation: at,
      routes: [
        GoRoute(path: '/login', builder: (_, _) => const LoginScreen()),
        GoRoute(
          path: '/desk',
          builder: (_, _) => const Scaffold(key: ValueKey('desk')),
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      MaterialApp.router(
        theme: AppTheme.light,
        routerConfig: router,
        builder: (_, child) => PhoneFrame(router: router, child: child!),
      ),
    );
    await tester.pumpAndSettle();
    return router;
  }

  testWidgets('the login is a centred phone-width page on a computer', (
    tester,
  ) async {
    final router = await open(tester, const Size(1400, 900), '/login');
    final page = tester.getRect(find.byType(LoginScreen));
    expect(page.width, PhoneFrame.maxWidth);
    expect(page.center.dx, 700);
    router.go('/desk');
    await tester.pumpAndSettle();
    expect(tester.getSize(find.byKey(const ValueKey('desk'))).width, 1400);
  });

  testWidgets('the login fills a phone and the picture folds while typing', (
    tester,
  ) async {
    await open(tester, const Size(360, 640), '/login');
    expect(tester.getSize(find.byType(LoginScreen)).width, 360);
    expect(find.byType(ApprovedLoginHero), findsOneWidget);
    tester.view.viewInsets = const FakeViewPadding(bottom: 280);
    await tester.pumpAndSettle();
    expect(find.byType(ApprovedLoginHero), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('a country can be picked', (tester) async {
    await open(tester, const Size(1400, 900), '/login');
    await tester.tap(find.byKey(const ValueKey('phone-country')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Singapore'));
    await tester.pumpAndSettle();
    expect(find.text('+65'), findsOneWidget);
  });

  testWidgets('a Singapore number is not shown as Indian', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: OtpScreen(destination: '+6581234567', method: LoginMethod.phone),
      ),
    );
    await tester.pump();
    expect(find.text('Sent to +6581234567'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  test('only login and owner pages are framed', () {
    expect(PhoneFrame.framed('/owner'), isTrue);
    expect(PhoneFrame.framed('/owner/support'), isTrue);
    expect(PhoneFrame.framed('/broker/approval'), isFalse);
    expect(PhoneFrame.framed('/'), isFalse);
  });
}
