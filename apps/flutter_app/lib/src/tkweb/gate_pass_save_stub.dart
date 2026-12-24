import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';

Future<void> saveGatePass(Uint8List bytes, String name, String mime, {required bool downloadOnly}) async {
  await FilePicker.saveFile(fileName: name, bytes: bytes, mimeType: mime);
}
