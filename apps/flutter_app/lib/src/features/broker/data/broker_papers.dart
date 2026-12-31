import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_storage/firebase_storage.dart';

import 'private_documents.dart';

/// The photos a broker adds once while completing onboarding.
enum BrokerPaper {
  aadhaarFront('aadhaar-front'),
  aadhaarBack('aadhaar-back'),
  selfie('selfie');

  const BrokerPaper(this.file);
  final String file;
}

/// Kept in the broker's own private folder. Storage rules let only that
/// broker's login read or change it.
class BrokerPapers {
  BrokerPapers({
    required this.uid,
    required this.store,
    required this.currentUid,
  });

  factory BrokerPapers.firebase(String uid) => BrokerPapers(
    uid: uid,
    store: FirebasePrivateDocumentStore(FirebaseStorage.instance),
    currentUid: () => FirebaseAuth.instance.currentUser?.uid,
  );

  final String uid;
  final PrivateDocumentStore store;
  final String? Function() currentUid;

  String path(BrokerPaper paper) =>
      'users/$uid/documents/onboarding/${paper.file}';

  void _check() {
    if (currentUid() != uid) {
      throw const DocumentFailure('Your login changed. Log in again.');
    }
  }

  /// Which photos are already saved.
  Future<Set<BrokerPaper>> saved() async {
    _check();
    final found = await Future.wait([
      for (final paper in BrokerPaper.values) store.metadata(path(paper)),
    ]);
    _check();
    return {
      for (final (i, row) in found.indexed)
        if (row != null) BrokerPaper.values[i],
    };
  }

  Future<void> save(BrokerPaper paper, DocumentFile file) async {
    _check();
    file.validate();
    if (!file.contentType.startsWith('image/')) {
      throw const DocumentFailure('Choose a photo.');
    }
    await store.write(path(paper), file, (_) {});
    _check();
  }
}
