import 'dart:async';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:flutter/foundation.dart';

import '../tk2_store.dart';

enum BrokerBackup { connecting, saving, current, retry }

/// Each broker has three private collections. Migration is create-only so
/// an old profile or another phone cannot revive deleted records.
class BrokerRecords {
  BrokerRecords(
    this.store,
    this.db,
    this.uid,
    this.isCurrent,
    this.onTenantsReady,
  );

  static const kinds = ['tenants', 'managed', 'tasks'];
  final Tk2Store store;
  final FirebaseFirestore db;
  final String uid;
  final bool Function() isCurrent;
  final VoidCallback onTenantsReady;
  final status = ValueNotifier(BrokerBackup.connecting);
  final _listeners =
      <StreamSubscription<QuerySnapshot<Map<String, dynamic>>>>[];
  final _ready = <String>{};
  final _writing = <String>{};
  final _migrating = <String>{};
  Timer? _retry;
  int _session = 0;
  bool _closed = false;
  bool get active => !_closed && isCurrent() && store.recordOwner == uid;

  CollectionReference<Map<String, dynamic>> _collection(String kind) =>
      db.collection('tk2Brokers/$uid/$kind');

  static Map<String, Object?> document(Map<String, Object?>? data) => {
    'deleted': data == null,
    'data': ?data,
    'updatedAt': FieldValue.serverTimestamp(),
  };

  void start() {
    if (!active) return;
    _retry?.cancel();
    _retry = null;
    final session = ++_session;
    _cancelListeners();
    _ready.clear();
    _migrating.clear();
    status.value = BrokerBackup.connecting;
    for (final kind in kinds) {
      final sub = _collection(kind)
          .snapshots(includeMetadataChanges: true)
          .listen(
            (snapshot) {
              if (!active || session != _session) return;
              try {
                final changes = <String, Map<String, dynamic>?>{};
                for (final change in snapshot.docChanges) {
                  final doc = change.doc;
                  if (doc.metadata.hasPendingWrites ||
                      store.pendingRecords.contains('$kind/${doc.id}')) {
                    continue;
                  }
                  final row = doc.data();
                  changes[doc.id] =
                      row == null ||
                          change.type == DocumentChangeType.removed ||
                          row['deleted'] == true
                      ? null
                      : Map<String, dynamic>.from(row['data'] as Map);
                }
                if (changes.isNotEmpty) store.applyRecords(kind, changes);
                if (!snapshot.metadata.isFromCache &&
                    !_ready.contains(kind) &&
                    _migrating.add(kind)) {
                  unawaited(
                    _seed(
                      kind,
                      snapshot.docs.map((d) => d.id).toSet(),
                      session,
                    ),
                  );
                }
              } catch (_) {
                _failed();
              }
            },
            onError: (Object _) {
              if (session == _session) _failed();
            },
          );
      _listeners.add(sub);
    }
    flush();
  }

  Future<void> _seed(String kind, Set<String> present, int session) async {
    try {
      for (final entry in store.recordRows(kind).entries) {
        if (!active || session != _session) return;
        final key = '$kind/${entry.key}';
        if (present.contains(entry.key) || store.pendingRecords.contains(key)) {
          continue;
        }
        final ref = _collection(kind).doc(entry.key);
        await db.runTransaction((tx) async {
          final current = await tx.get(ref);
          if (!active ||
              session != _session ||
              current.exists ||
              store.pendingRecords.contains(key)) {
            return;
          }
          tx.set(ref, document(entry.value));
        });
      }
      if (!active || session != _session) return;
      _ready.add(kind);
      if (kind == 'tenants') onTenantsReady();
      _refresh();
    } catch (_) {
      if (session == _session) _failed();
    }
  }

  /// A local edit is journalled with its record before sending. Never clear
  /// a newer edit when an earlier write completes.
  void flush() {
    if (!active || _retry != null) return;
    for (final key in store.pendingRecords.toList()) {
      if (_writing.add(key)) unawaited(_write(key));
    }
    _refresh();
  }

  Future<void> _write(String key) async {
    try {
      final parts = key.split('/');
      if (parts.length != 2 || !kinds.contains(parts.first)) {
        throw StateError('Invalid record path');
      }
      final ref = _collection(parts.first).doc(parts.last);
      while (active && store.pendingRecords.contains(key)) {
        final revision = store.recordRevision(key);
        final value = store.recordRows(parts.first)[parts.last];
        await ref.set(document(value));
        if (!active) return;
        await store.acknowledgeRecord(key, revision);
      }
    } catch (_) {
      _failed();
    } finally {
      _writing.remove(key);
      _refresh();
    }
  }

  void _refresh() {
    if (!active || _retry != null) return;
    status.value = _writing.isNotEmpty || store.pendingRecords.isNotEmpty
        ? BrokerBackup.saving
        : _ready.length == kinds.length
        ? BrokerBackup.current
        : BrokerBackup.connecting;
  }

  void _failed() {
    if (!active) return;
    status.value = BrokerBackup.retry;
    _retry ??= Timer(const Duration(minutes: 2), start);
  }

  void _cancelListeners() {
    for (final sub in _listeners) {
      unawaited(sub.cancel());
    }
    _listeners.clear();
  }

  void stop() {
    _closed = true;
    _retry?.cancel();
    _cancelListeners();
  }

  static Future<void> erase(FirebaseFirestore db, String uid) async {
    for (final kind in kinds) {
      final ref = db.collection('tk2Brokers/$uid/$kind');
      while (true) {
        final page = await ref
            .limit(200)
            .get(const GetOptions(source: Source.server));
        if (page.docs.isEmpty) break;
        final batch = db.batch();
        for (final doc in page.docs) {
          batch.delete(doc.reference);
        }
        await batch.commit();
      }
    }
  }
}
