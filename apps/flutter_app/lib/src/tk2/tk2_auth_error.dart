import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/services.dart';

/// Login feedback shared by the broker app and the owner/tenant website.
/// Never display provider messages: they can contain phone numbers or tokens.
String tk2AuthMessage(Object error) {
  final (code, message) = switch (error) {
    FirebaseAuthException(:final code, :final message) => (code, message),
    FirebaseFunctionsException(:final code, :final message) => (code, message),
    PlatformException(:final code, :final message) => (code, message),
    _ => ('', null),
  };
  // Android sometimes wraps a specific backend error in `internal-error`.
  // Recognize only these fixed markers; do not echo arbitrary provider text.
  final providerMessage = (message ?? '').toUpperCase();
  final reason = switch (code) {
    'internal-error' => switch (providerMessage) {
      final text when text.contains('BILLING_NOT_ENABLED') =>
        'billing-not-enabled',
      final text when text.contains('SMS_REGION_CODE_NOT_ALLOWED') =>
        'sms-region-code-not-allowed',
      final text when text.contains('INVALID_CERT_HASH') => 'invalid-cert-hash',
      final text when text.contains('APP_NOT_AUTHORIZED') =>
        'app-not-authorized',
      final text when text.contains('INVALID_APP_CREDENTIAL') =>
        'invalid-app-credential',
      final text when text.contains('MISSING_CLIENT_IDENTIFIER') =>
        'missing-client-identifier',
      final text when text.contains('QUOTA_EXCEEDED') => 'quota-exceeded',
      _ => code,
    },
    _ => code,
  };
  return switch (reason) {
    'invalid-verification-code' ||
    'invalid-argument' => 'That code is not right. Try again.',
    'invalid-phone-number' => 'Enter a valid phone number',
    'too-many-requests' ||
    'resource-exhausted' => 'Too many tries. Wait a few minutes.',
    'session-expired' ||
    'code-expired' ||
    'deadline-exceeded' => 'The code expired. Send a new one.',
    'network-request-failed' ||
    'unavailable' => 'Connection failed. Check your internet and try again.',
    'app-not-authorized' ||
    'invalid-app-credential' ||
    'missing-client-identifier' ||
    'invalid-cert-hash' =>
      'This app could not be verified for phone sign-in. Please contact TrustKeyper support. Reference: $reason.',
    'captcha-check-failed' || 'missing-activity-for-recaptcha' =>
      'Phone verification could not finish. Close and reopen the app, then try again. Reference: $reason.',
    'billing-not-enabled' ||
    'quota-exceeded' ||
    'sms-region-code-not-allowed' ||
    'operation-not-allowed' =>
      'Phone sign-in is temporarily unavailable. Please contact TrustKeyper support. Reference: $reason.',
    'internal-error' =>
      'Sign-in could not be completed. Try again later. Reference: internal-error.',
    _ => 'Something went wrong. Try again.',
  };
}
