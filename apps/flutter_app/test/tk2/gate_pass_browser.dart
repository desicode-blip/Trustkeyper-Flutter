// Standalone browser smoke test. From apps/flutter_app, run
// dart compile js -O2 test/tk2/gate_pass_browser.dart -o build/verify.js
// Load verify.js from a script tag in the body of a temporary HTML page.
import 'dart:js_interop';
import 'dart:typed_data';
import 'package:trustkeyper/src/tk2/gate_pass_read_web.dart';
import 'package:trustkeyper/src/tkweb/gate_pass_save_web.dart';
import 'package:web/web.dart' as web;

void check(bool b, String why) {
  if (!b) throw StateError(why);
}

Future<void> main() async {
  try {
    final bytes = Uint8List.fromList(List.generate(295809, (i) => i % 256));
    final url = web.URL.createObjectURL(web.Blob([bytes.toJS].toJS));
    final (s, data) = await readGatePassBytes(Uri.parse(url), 'fixture', bytes.length);
    check(s == 200 && data.length == bytes.length, 'reader $s');
    for (int i = 0; i < bytes.length; i++) {
      check(data[i] == bytes[i], 'data');
    }
    final (big, empty) = await readGatePassBytes(Uri.parse(url), 'fixture', bytes.length - 1);
    check(big == 413 && empty.isEmpty, 'bound');
    web.URL.revokeObjectURL(url);
    String? target;
    String? filename;
    web.document.addEventListener(
      'click',
      ((web.Event e) {
        final link = e.target as web.HTMLAnchorElement;
        e.preventDefault();
        target = link.href;
        filename = link.download;
      }).toJS,
      true.toJS,
    );
    await saveGatePass(data, 'gate-pass.jpg', 'image/jpeg', downloadOnly: true);
    check(target?.startsWith('blob:') == true && filename == 'gate-pass.jpg', 'file');
    final response = await web.window.fetch(target!.toJS).toDart;
    check(response.headers.get('Content-Type') == 'image/jpeg', 'mime');
    final loaded = (await response.arrayBuffer().toDart).toDart.asUint8List();
    check(loaded.length == bytes.length, 'size');
    for (int i = 0; i < bytes.length; i++) {
      check(loaded[i] == bytes[i], 'saved data');
    }
    web.document.body!.textContent = 'PASSED: binary, size guard, MIME, filename and byte comparison';
  } catch (e) {
    web.document.body!.textContent = 'FAILED: $e';
  }
}
