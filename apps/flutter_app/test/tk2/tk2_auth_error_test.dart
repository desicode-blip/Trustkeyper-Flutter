import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/tk2/tk2_auth_error.dart';

void main() {
  test('signing verification failures give a stable support reference', () {
    for (final code in [
      'app-not-authorized',
      'invalid-app-credential',
      'missing-client-identifier',
      'invalid-cert-hash',
    ]) {
      final message = tk2AuthMessage(FirebaseAuthException(code: code));
      expect(message, contains('could not be verified'));
      expect(message, contains('Reference: $code.'));
    }
  });

  test(
    'wrapped Android configuration errors retain only an allowed reason',
    () {
      for (final code in [
        'BILLING_NOT_ENABLED',
        'SMS_REGION_CODE_NOT_ALLOWED',
        'INVALID_CERT_HASH',
        'APP_NOT_AUTHORIZED',
        'INVALID_APP_CREDENTIAL',
        'MISSING_CLIENT_IDENTIFIER',
        'QUOTA_EXCEEDED',
      ]) {
        final message = tk2AuthMessage(
          FirebaseAuthException(
            code: 'internal-error',
            message: '$code: private-provider-payload',
          ),
        );
        expect(
          message,
          contains('Reference: ${code.toLowerCase().replaceAll('_', '-')}.'),
        );
        expect(message, isNot(contains('private-provider-payload')));
      }
    },
  );

  test('SMS availability failures do not ask users to repeatedly resend', () {
    for (final code in [
      'billing-not-enabled',
      'quota-exceeded',
      'sms-region-code-not-allowed',
      'operation-not-allowed',
    ]) {
      final message = tk2AuthMessage(FirebaseAuthException(code: code));
      expect(message, contains('temporarily unavailable'));
      expect(message, contains('Reference: $code.'));
    }
  });

  test(
    'reCAPTCHA failures explain recovery without bypassing verification',
    () {
      final message = tk2AuthMessage(
        PlatformException(
          code: 'captcha-check-failed',
          message: 'private-provider-payload',
        ),
      );
      expect(message, contains('Close and reopen the app'));
      expect(message, contains('Reference: captcha-check-failed.'));
      expect(message, isNot(contains('private-provider-payload')));
    },
  );

  test(
    'manual OTP mistakes, expiry, throttling and email errors remain useful',
    () {
      expect(
        tk2AuthMessage(
          FirebaseAuthException(code: 'invalid-verification-code'),
        ),
        'That code is not right. Try again.',
      );
      expect(
        tk2AuthMessage(FirebaseAuthException(code: 'invalid-phone-number')),
        'Enter a valid phone number',
      );
      expect(
        tk2AuthMessage(FirebaseAuthException(code: 'session-expired')),
        'The code expired. Send a new one.',
      );
      expect(
        tk2AuthMessage(FirebaseAuthException(code: 'too-many-requests')),
        'Too many tries. Wait a few minutes.',
      );
      expect(
        tk2AuthMessage(
          FirebaseFunctionsException(
            code: 'invalid-argument',
            message: 'private-provider-payload',
          ),
        ),
        'That code is not right. Try again.',
      );
      expect(
        tk2AuthMessage(
          FirebaseFunctionsException(code: 'unavailable', message: ''),
        ),
        contains('Check your internet'),
      );
    },
  );

  test(
    'unknown failures never expose provider messages, details or exception text',
    () {
      for (final error in <Object>[
        FirebaseAuthException(
          code: 'internal-error',
          message: 'private-provider-payload',
        ),
        FirebaseAuthException(
          code: 'private-provider-payload',
          message: 'private-provider-payload',
        ),
        FirebaseFunctionsException(
          code: 'internal',
          message: 'private-provider-payload',
          details: {'secret': 'private-provider-payload'},
        ),
        PlatformException(code: 'unknown', message: 'private-provider-payload'),
        StateError('private-provider-payload'),
      ]) {
        expect(
          tk2AuthMessage(error),
          isNot(contains('private-provider-payload')),
        );
      }
    },
  );
}
