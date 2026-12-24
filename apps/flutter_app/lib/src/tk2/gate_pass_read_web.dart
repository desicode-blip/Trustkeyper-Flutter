import 'dart:async';
import 'dart:js_interop';
import 'dart:typed_data';

import 'package:web/web.dart' as web;

// Request binary data directly, without a public download token or a JS stream
// conversion. Keep the same size and time limits as the native private reader.
Future<(int, Uint8List)> readGatePassBytes(Uri uri, String token, int maxBytes) {
  final result = Completer<(int, Uint8List)>();
  final request = web.XMLHttpRequest()
    ..open('GET', uri.toString())
    ..setRequestHeader('Authorization', 'Firebase $token')
    ..responseType = 'arraybuffer'
    ..timeout = 30000;
  void fail(int status) {
    if (!result.isCompleted) result.complete((status, Uint8List(0)));
  }

  request.onprogress = ((web.ProgressEvent event) {
    if (event.loaded > maxBytes || event.total > maxBytes) {
      fail(413);
      request.abort();
    }
  }).toJS;
  request.onloadend = ((web.Event _) {
    if (result.isCompleted) return;
    if (request.status != 200) return fail(request.status);
    try {
      final buffer = (request.response as JSArrayBuffer).toDart;
      if (buffer.lengthInBytes > maxBytes) return fail(413);
      result.complete((200, buffer.asUint8List()));
    } catch (_) {
      fail(0);
    }
  }).toJS;
  request.send();
  return result.future;
}
