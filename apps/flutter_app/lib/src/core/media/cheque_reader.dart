import 'dart:async';

import 'package:flutter/services.dart';

/// What could be read from a cancelled cheque. A null part is typed by hand.
typedef ChequeDetails = ({String? number, String? ifsc});

/// Reads the printed text of a cheque photo on the phone itself (Apple
/// Vision). The photo is not uploaded or kept. Null when this phone cannot.
Future<ChequeDetails?> readCheque(Uint8List photo) async {
  try {
    final lines = await const MethodChannel('tk2/cheque')
        .invokeListMethod<String>('readText', photo)
        .timeout(const Duration(seconds: 20));
    return parseCheque(lines ?? const []);
  } on MissingPluginException {
    return null;
  } on PlatformException {
    return parseCheque(const []);
  } on TimeoutException {
    return parseCheque(const []);
  }
}

/// Only takes a number it can be sure of: money goes to it.
ChequeDetails parseCheque(List<String> lines) {
  String? ifsc;
  final labelled = <String>{}, others = <String>{};
  final label = RegExp(r'A\s*/\s*C|\bAC\b|ACC(OUN)?T|खाता');
  for (var i = 0; i < lines.length; i++) {
    final line = lines[i].toUpperCase();
    final code = RegExp(
      r'(?<![A-Z0-9])([A-Z]{4})[O0]([A-Z0-9]{6})(?![A-Z0-9])',
    ).allMatches(line).where((m) => RegExp(r'\d').hasMatch(m[2]!)).firstOrNull;
    if (code != null) ifsc ??= '${code[1]}0${code[2]}';
    // The magnetic line at the bottom holds the cheque and branch numbers.
    if (RegExp(r'[⑆⑈⑉⑇]|"\s*\d|\d\s*"|\d:').hasMatch(line)) continue;
    if (RegExp(r'PHONE|MOB|\bPH\b|TEL|MICR|PIN').hasMatch(line)) continue;
    final near =
        label.hasMatch(line) ||
        i > 0 &&
            label.hasMatch(lines[i - 1].toUpperCase()) &&
            !RegExp(r'\d{6}').hasMatch(lines[i - 1]);
    for (final m in RegExp(r'\d(?:[ -]?\d){8,17}(?!\d)').allMatches(line)) {
      final digits = m[0]!.replaceAll(RegExp(r'\D'), '');
      if (near) {
        labelled.add(digits);
      } else if (digits.length >= 11) {
        others.add(digits);
      }
    }
  }
  final found = labelled.isNotEmpty ? labelled : others;
  return (number: found.length == 1 ? found.single : null, ifsc: ifsc);
}
