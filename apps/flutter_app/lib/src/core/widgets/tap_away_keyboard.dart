import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Closes the keyboard: the text box loses focus and the keyboard is told to
/// hide (it can stay up when its text box was removed while still typing).
void tkHideKeyboard() {
  FocusManager.instance.primaryFocus?.unfocus();
  SystemChannels.textInput.invokeMethod<void>('TextInput.hide');
}

/// Rule for every TrustKeyper app (broker, customer, captain, owner/tenant
/// web): a tap on any empty part of any screen, sheet or dialog closes the
/// keyboard. Buttons and text boxes still get their own taps first.
/// Wrap the app once, in MaterialApp's builder.
class TkTapAwayKeyboard extends StatelessWidget {
  const TkTapAwayKeyboard({required this.child, super.key});
  final Widget child;

  @override
  Widget build(BuildContext context) => GestureDetector(
    behavior: HitTestBehavior.translucent,
    onTap: tkHideKeyboard,
    child: child,
  );
}
