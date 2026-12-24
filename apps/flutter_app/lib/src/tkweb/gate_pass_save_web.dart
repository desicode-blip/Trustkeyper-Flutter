import 'dart:async';
import 'dart:js_interop';
import 'dart:js_interop_unsafe';
import 'dart:typed_data';

import 'package:web/web.dart' as web;

// Called directly from a second tap, after the authenticated read has finished.
// Only the local file goes to the system sheet. Never share a storage URL.
Future<void> saveGatePass(Uint8List bytes, String name, String mime, {required bool downloadOnly}) async {
  final file = web.File([bytes.toJS].toJS, name, web.FilePropertyBag(type: mime));
  final navigator = web.window.navigator;
  if (!downloadOnly && navigator.has('canShare') && navigator.has('share')) {
    final data = web.ShareData(files: [file].toJS);
    if (navigator.canShare(data)) {
      try {
        await navigator.share(data).toDart;
      } catch (error) {
        if (error.toString().startsWith('AbortError')) return;
        rethrow;
      }
      return;
    }
  }

  // Safari can consume the download after click() returns.
  final url = web.URL.createObjectURL(file);
  final link = web.HTMLAnchorElement()
    ..href = url
    ..download = name
    ..style.display = 'none';
  try {
    web.document.body!.appendChild(link);
    link.click();
  } finally {
    link.remove();
    Timer(const Duration(seconds: 45), () => web.URL.revokeObjectURL(url));
  }
}
