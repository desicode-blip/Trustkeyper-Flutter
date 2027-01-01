import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/core/widgets/primary_button.dart';

void main() {
  testWidgets('a waiting button shows a moving loader, never a tick', (
    tester,
  ) async {
    Future<void> show(String label, VoidCallback? onPressed) =>
        tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: PrimaryButton(
                label: label,
                icon: Icons.check,
                onPressed: onPressed,
              ),
            ),
          ),
        );
    await show('Verify', () {});
    expect(find.byIcon(Icons.check), findsOneWidget);
    expect(find.byType(CircularProgressIndicator), findsNothing);
    await show('Checking…', null);
    expect(find.text('Checking…'), findsOneWidget);
    expect(find.byIcon(Icons.check), findsNothing);
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(tester.hasRunningAnimations, isTrue);
  });
}
