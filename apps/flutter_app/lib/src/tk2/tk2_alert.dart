import 'package:flutter/services.dart';

const _channel = MethodChannel('tk2/alert');

/// Rings the "new visit" bell (also for a house an owner just sent) and vibrates. On iPhone it plays at the media
/// volume even when the phone is on silent (AppDelegate.swift, TK2AlertPlugin).
/// Elsewhere it falls back to the system alert sound.
Future<void> tk2RingNewVisit() async {
  try {
    if (await _channel.invokeMethod<bool>('ring') ?? false) return;
  } on MissingPluginException {
    // Android and the web have no TK2 bell.
  } on PlatformException {
    // Could not play: use the system sound.
  }
  await SystemSound.play(SystemSoundType.alert);
  await HapticFeedback.vibrate();
}
