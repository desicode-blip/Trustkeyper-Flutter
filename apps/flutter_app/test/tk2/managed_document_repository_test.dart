import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:image_picker/image_picker.dart' show XFile;
import 'package:trustkeyper/src/tk2/data/managed_document_repository.dart';

class _Gateway implements ManagedDocumentGateway {
  final uploads = <(String, Uint8List, String)>[];
  final reads = <String>[];
  Future<String> Function(String)? resolve;

  @override
  Future<void> upload(String path, Uint8List bytes, String type) async =>
      uploads.add((path, bytes, type));

  @override
  Future<String> downloadUrl(String path) {
    reads.add(path);
    return resolve?.call(path) ?? Future.value('https://example.invalid/$path');
  }
}

void main() {
  test('demo files stay local and never call a storage provider', () async {
    final gateway = _Gateway();
    final repository = ManagedDocumentRepository(
      gateway: gateway,
      currentUid: () => null,
    );
    final file = XFile.fromData(
      Uint8List.fromList([1, 2]),
      path: 'local/test.jpg',
    );
    expect(await repository.save('home', file), file.path);
    expect(await repository.url('cloud:tk2/people/old/managed/home/a.pdf'), '');
    expect(gateway.uploads, isEmpty);
    expect(gateway.reads, isEmpty);
  });

  test(
    'uploads use the current account namespace and detected PDF type',
    () async {
      final gateway = _Gateway();
      final repository = ManagedDocumentRepository(
        gateway: gateway,
        currentUid: () => 'broker',
        clock: () => DateTime.fromMillisecondsSinceEpoch(42),
      );
      final file = XFile.fromData(
        Uint8List.fromList([0x25, 0x50, 0x44, 0x46, 0x2d]),
        name: 'fixture.pdf',
      );
      expect(
        await repository.save('home', file),
        'cloud:tk2/people/broker/managed/home/42.pdf',
      );
      expect(
        gateway.uploads.single.$1,
        'tk2/people/broker/managed/home/42.pdf',
      );
      expect(gateway.uploads.single.$3, 'application/pdf');
    },
  );

  test(
    'a cached URL is reused only for the same authenticated account',
    () async {
      final gateway = _Gateway();
      var uid = 'first';
      final repository = ManagedDocumentRepository(
        gateway: gateway,
        currentUid: () => uid,
      );
      const reference = 'cloud:tk2/people/first/managed/home/file.pdf';
      expect(await repository.url(reference), isNotEmpty);
      expect(await repository.url(reference), isNotEmpty);
      expect(gateway.reads, hasLength(1));
      uid = 'second';
      expect(await repository.url(reference), '');
      expect(gateway.reads, hasLength(1));
      uid = 'first';
      expect(await repository.url(reference), isNotEmpty);
      expect(gateway.reads, hasLength(2));
    },
  );

  test(
    'an account switch while a URL is loading discards the stale result',
    () async {
      final gateway = _Gateway();
      final pending = Completer<String>();
      gateway.resolve = (_) => pending.future;
      String? uid = 'first';
      final repository = ManagedDocumentRepository(
        gateway: gateway,
        currentUid: () => uid,
      );
      final loading = repository.url(
        'cloud:tk2/people/first/managed/home/file.pdf',
      );
      uid = null;
      pending.complete('https://example.invalid/private-fixture');
      expect(await loading, '');
    },
  );

  test(
    'a failed URL lookup can be retried instead of caching the failure',
    () async {
      final gateway = _Gateway();
      gateway.resolve = (_) =>
          Future.error(StateError('synthetic offline failure'));
      final repository = ManagedDocumentRepository(
        gateway: gateway,
        currentUid: () => 'broker',
      );
      const reference = 'cloud:tk2/people/broker/managed/home/file.pdf';
      await expectLater(repository.url(reference), throwsStateError);
      gateway.resolve = (_) =>
          Future.value('https://example.invalid/recovered');
      expect(
        await repository.url(reference),
        'https://example.invalid/recovered',
      );
      expect(gateway.reads, hasLength(2));
    },
  );
}
