import 'dart:typed_data';

import 'package:firebase_storage/firebase_storage.dart';
import 'package:image_picker/image_picker.dart' show XFile;

import '../tk2_cloud.dart';

/// File transport only. Widgets do not construct Firebase storage requests.
abstract interface class ManagedDocumentGateway {
  Future<void> upload(String path, Uint8List bytes, String contentType);
  Future<String> downloadUrl(String path);
}

class FirebaseManagedDocumentGateway implements ManagedDocumentGateway {
  @override
  Future<void> upload(String path, Uint8List bytes, String contentType) async {
    await FirebaseStorage.instance
        .ref(path)
        .putData(
          bytes,
          SettableMetadata(
            contentType: contentType,
            cacheControl: 'private, no-store',
          ),
        );
  }

  @override
  Future<String> downloadUrl(String path) =>
      FirebaseStorage.instance.ref(path).getDownloadURL();
}

/// Account-scoped document access and local/demo fallback.
class ManagedDocumentRepository {
  ManagedDocumentRepository({
    required this.gateway,
    required this.currentUid,
    DateTime Function()? clock,
  }) : clock = clock ?? DateTime.now;

  final ManagedDocumentGateway gateway;
  final String? Function() currentUid;
  final DateTime Function() clock;
  String? _cacheUid;
  int _session = 0;
  final _urls = <String, Future<String>>{};

  String? _account() {
    final uid = currentUid();
    if (uid != _cacheUid) {
      _cacheUid = uid;
      _session++;
      _urls.clear();
    }
    return uid;
  }

  Future<String> save(String managedId, XFile file) async {
    final uid = _account();
    if (uid == null) return file.path;
    final bytes = await file.readAsBytes();
    if (_account() != uid) {
      throw StateError('Account changed. Choose the file again.');
    }
    final pdf =
        bytes.length > 4 &&
        bytes[0] == 0x25 &&
        bytes[1] == 0x50 &&
        bytes[2] == 0x44 &&
        bytes[3] == 0x46;
    final png = bytes.length > 4 && bytes[0] == 0x89 && bytes[1] == 0x50;
    final (type, extension) = pdf
        ? ('application/pdf', 'pdf')
        : (png ? ('image/png', 'png') : ('image/jpeg', 'jpg'));
    final path =
        'tk2/people/$uid/managed/$managedId/${clock().millisecondsSinceEpoch}.$extension';
    await gateway.upload(path, bytes, type);
    if (_account() != uid) {
      throw StateError('Account changed. Reopen this house to continue.');
    }
    return 'cloud:$path';
  }

  Future<String> url(String reference) async {
    final uid = _account();
    if (!reference.startsWith('cloud:') || uid == null) return '';
    final path = reference.substring(6);
    if (!path.startsWith('tk2/people/$uid/managed/')) return '';
    final session = _session;
    final future = _urls.putIfAbsent(path, () => gateway.downloadUrl(path));
    try {
      final value = await future;
      return _account() == uid && _session == session ? value : '';
    } catch (_) {
      if (_session == session && identical(_urls[path], future)) {
        _urls.remove(path);
      }
      rethrow;
    }
  }
}

final managedDocuments = ManagedDocumentRepository(
  gateway: FirebaseManagedDocumentGateway(),
  currentUid: () => Tk2Cloud.uid,
);
