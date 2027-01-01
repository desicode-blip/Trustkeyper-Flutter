import 'dart:async';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart' show AsyncSnapshot, ConnectionState;

import 'tk2_cloud.dart';
import 'tk2_reminders.dart';
import 'tk2_deal.dart';
import 'tk2_link.dart';
import 'tk2_store.dart';
import 'data/broker_records.dart';
import 'data/broker_closure.dart';
import 'data/firebase_visit_payments.dart';
import 'data/visit_payment_repository.dart';

/// Keeps [Tk2Store] in step with Firestore when the backend is on.
/// Screens never call this: the store does, after it saves on the device, so
/// the app keeps working offline and the design is unchanged.
///
/// Three users of one store:
/// - broker app: own profile, listings (private docs) and visits, live
/// - tenant web: listing opened from a link (public doc), own visits, live
/// - owner web: the invite, and the house the owner adds for that broker
class Tk2Sync {
  Tk2Sync(this.store, {this.brokerUid});
  final String? brokerUid;
  final Tk2Store store;
  BrokerRecords? records;
  Tk2RemindersClient? reminders;

  Future<void> unregisterReminders() async {
    final current = reminders;
    reminders = null;
    await current?.stop(logout: true);
  }
  late final VisitPaymentRepository visitPayments = firebaseVisitPayments();

  FirebaseFirestore get _db => Tk2Cloud.db;
  String get _uid {
    final uid = Tk2Cloud.uid ?? '';
    return brokerUid == null || uid == brokerUid ? uid : '';
  }
  final _subs = <StreamSubscription<Object?>>[];

  /// Listings being uploaded: a live update must not undo them on screen.
  final _pending = <String>{};
  final _queuedListings = <String>{};

  /// Broker of each listing opened on the web (needed to book a visit).
  final brokerOf = <String, String>{};

  /// Owner web: the invite this owner is answering.
  String? inviteId;
  String _inviteBroker = '';
  String _inviteBrokerPhone = '';

  /// Last error, for the debug console (writes retry on the next save).
  final error = ValueNotifier<String?>(null);

  void _try(Future<void> Function() job, String what) {
    unawaited(
      job().then((_) => error.value = null).catchError((Object e) {
        final code = e is FirebaseException ? e.code : 'failed';
        error.value = '$what: $code';
        debugPrint('TK2 sync: ${error.value}');
      }),
    );
  }

  // A cached empty result must never send a returning tenant to payment.
  final tenantVisits = ValueNotifier<AsyncSnapshot<List<Tk2Visit>>>(const AsyncSnapshot.nothing());
  int _generation = 0;
  Timer? _firstVisits;

  void stop() {
    _generation++;
    _firstVisits?.cancel();
    tenantVisits.value = const AsyncSnapshot.nothing();
    records?.stop();
    records = null;
    for (final s in _subs) {
      s.cancel();
    }
    _subs.clear();
    _dealsBy.clear();
    _dropTimer?.cancel();
    _dropTimer = null;
    drops.clear();
  }

  void clearWebSession() {
    stop();
    inviteId = null;
    _inviteBroker = '';
    _inviteBrokerPhone = '';
    _inviteBrokerUid = '';
  }

  // ------------------------------------------------------------- broker app

  /// After login: bring the saved profile, then follow listings and visits.
  /// Returns true when this phone number already had a TK2 profile.
  Future<bool> startBroker() async {
    stop();
    final uid = _uid;
    if (!Tk2Cloud.hasBrokerSession || uid.isEmpty) return false;
    await store.bindRecords(uid, Tk2Cloud.auth.currentUser!.phoneNumber ?? '', emailLogin: !Tk2Cloud.hasPhoneSession);
    if (_uid != uid) return false;
    final broker = _db.doc('tk2Brokers/$uid');
    final doc = await broker.get();
    if (_uid != uid) return false;
    final saved = doc.data();
    if (saved != null && (saved['name'] as String? ?? '').isNotEmpty) {
      store.applyProfile(saved);
    } else if (!Tk2Cloud.live) {
      profile();
    }
    var listening = false;
    final backup = BrokerRecords(store, _db, uid, () => _uid == uid, () {
      if (!listening) {
        listening = true;
        _followTenantLinks();
      }
    });
    records = backup;
    if (saved?['recordSchema'] != 1) {
      void markMigrated() {
        if (!backup.active || backup.status.value != BrokerBackup.current) return;
        backup.status.removeListener(markMigrated);
        _try(() => broker.set({'recordSchema': 1}, SetOptions(merge: true)), 'record migration');
      }
      backup.status.addListener(markMigrated);
    }
    backup.start();
    _subs.add(
      _db.collection('tk2Private').where('brokerUid', isEqualTo: _uid).snapshots().listen((q) {
        final listings = <Tk2Listing>[];
        final off = <String, Tk2Inactive>{};
        final sentAt = <String, int>{};
        for (final d in q.docs) {
          final j = d.data();
          if (j['ownerUid'] is String) _addedBy[d.id] = (ownerUid: j['ownerUid'] as String, inviteId: j['inviteId'] as String?);
          final l = Tk2Listing.fromJson(Map<String, dynamic>.from(j['listing'] as Map? ?? const {}));
          sentAt[d.id] = Tk2Cloud.millis(j['updatedAt']);
          listings.add(j['ownerAnswers'] is Map ? tk2WithOwnerAnswers(l, Map<String, dynamic>.from(j['ownerAnswers'] as Map)) : l);
          if (j['inactive'] is Map) off[d.id] = Tk2Inactive.fromJson(Map<String, dynamic>.from(j['inactive'] as Map));
        }
        listings.sort((a, b) => b.createdAt.compareTo(a.createdAt));
        store.applyListings(listings, off, keep: _pending, sentAt: sentAt);
      }, onError: (Object e) => error.value = 'listings: $e'),
    );
    _subs.add(_visits(_db.collection('tk2Visits').where('brokerUid', isEqualTo: _uid)));
    _subs.add(_deals('brokerUid', block: true));
    _followDrops();
    return saved != null && (saved['name'] as String? ?? '').isNotEmpty;
  }

  StreamSubscription<Object?> _visits(Query<Map<String, dynamic>> q, {bool withCodes = false}) {
    final uid = _uid;
    final generation = _generation;
    bool current() => generation == _generation && uid.isNotEmpty && _uid == uid;
    return q.snapshots(includeMetadataChanges: withCodes).where((s) =>
        !withCodes || (!s.metadata.isFromCache && !s.metadata.hasPendingWrites)).asyncMap((s) async {
      // Process snapshots in order so a delayed code read cannot reopen a closed visit.
      final visits = <Tk2Visit>[];
      for (final d in s.docs) {
        final j = d.data();
        if (withCodes && (!current() || j['customerUid'] != uid)) continue;
        var code = '';
        // The code doc can lag the visit by a moment; the code we made is kept then.
        if (withCodes && j['status'] == VisitStatus.booked && !d.metadata.hasPendingWrites) {
          try {
            code = (await d.reference.collection('secret').doc('code').get(const GetOptions(source: Source.server)).timeout(const Duration(seconds: 8))).data()?['code'] as String? ?? '';
          } catch (_) {}
        }
        visits.add(Tk2Visit.fromJson({
          ...j,
          'id': d.id,
          'paymentMode': j['paymentMode'] ?? 'pilot',
          'code': code,
          'createdAt': Tk2Cloud.millis(j['createdAt']),
          'at': Tk2Cloud.millis(j['at']),
          'changedAt': j['status'] == VisitStatus.done ? Tk2Cloud.millis(j['doneAt']) : Tk2Cloud.millis(j['updatedAt']),
        }));
      }
      return visits;
    }).listen((visits) {
      if (!current()) return;
      store.applyVisits(visits);
      if (withCodes) {
        _firstVisits?.cancel();
        tenantVisits.value = AsyncSnapshot.withData(ConnectionState.active, List.unmodifiable(visits));
      }
    }, onError: (Object e) {
      if (!current()) return;
      error.value = 'visits: $e';
      if (withCodes) {
        _firstVisits?.cancel();
        tenantVisits.value = AsyncSnapshot.withError(ConnectionState.done, e);
      }
    });
  }

  /// Name, phone, default token, contacts and account details.
  void profile() {
    if (_uid.isEmpty) return;
    final data = {...store.profileJson(includeRecords: false), 'updatedAt': FieldValue.serverTimestamp()};
    _try(() => _db.doc('tk2Brokers/$_uid').set(data, SetOptions(mergeFields: data.keys.toList())), 'profile');
  }

  /// Houses an owner added from an invite (kept on every later save).
  final _addedBy = <String, ({String ownerUid, String? inviteId})>{};

  /// The house owner filled this listing in from the broker's invite link.
  bool addedByOwner(String listingId) => _addedBy.containsKey(listingId);

  /// Saves a broker listing. The owner submits their draft at the last step.
  void listing(String id) {
    final l = store.listing(id);
    if (l == null || l.sample || _uid.isEmpty || inviteId != null) return;
    if (!_pending.add(id)) {
      _queuedListings.add(id);
      return;
    }
    _try(() async {
      try {
        await _writeListing(l, added: _addedBy[id]);
      } finally {
        _pending.remove(id);
        if (_queuedListings.remove(id)) listing(id);
      }
    }, 'listing $id');
  }

  /// Before a link goes out: make sure the house is on the server, so the
  /// link opens for the tenant (else they see "This link is no longer
  /// active"). Saves it now if it is missing or still has photos on the
  /// phone. False when it could not be saved (no internet, sign-in expired).
  Future<bool> ensureOnline(String id) async {
    final l = store.listing(id);
    if (l == null || l.sample || _uid.isEmpty || !store.isActive(id)) return false;
    try {
      final saved = (await _db.doc('tk2Listings/$id').get(const GetOptions(source: Source.server))).data();
      final local = l.photos.any((p) => !p.startsWith('http'));
      if (saved != null && (saved['brokerUid'] != _uid || saved['id'] != id)) return false;
      if (saved != null && saved['active'] == true && !local &&
          saved['fee'] == l.visitFee && saved['vd'] == l.visitDays &&
          saved['vf'] == l.visitFrom && saved['vt'] == l.visitTo) {
        return true;
      }
      await _writeListing(l, added: _addedBy[id]);
      return true;
    } catch (e) {
      error.value = 'listing $id: ${e is FirebaseException ? e.code : 'failed'}';
      return false;
    }
  }

  Future<void> submitOwnerListing(String id, Map<String, dynamic> answers, {required String name, required String contact}) async {
    final invite = inviteId;
    final listing = store.listing(id);
    if (invite == null || listing == null || _uid.isEmpty) throw StateError('An owner invite is required');
    await _writeListing(listing, added: (ownerUid: _uid, inviteId: invite), ownerAnswers: {...answers, 'ownerName': name, 'ownerContact': contact});
  }

  Future<void> _writeListing(Tk2Listing listing, {required ({String ownerUid, String? inviteId})? added, Map<String, dynamic>? ownerAnswers}) async {
    final id = listing.id;
    final owner = ownerAnswers != null;
    final brokerUid = owner ? _inviteBrokerUid : _uid;
    final ref = _db.doc('tk2Listings/$id');
    Map<String, Object?> publicDoc(Tk2Listing l, {required bool active}) => Tk2Cloud.publicDoc(
      l.copyWith(token: l.tokenOr(store.defaultToken)),
      brokerUid: brokerUid,
      brokerName: owner ? _inviteBroker : store.brokerName,
      brokerPhone: owner ? _inviteBrokerPhone : store.brokerPhone,
      active: active,
      ownerUid: added?.ownerUid,
      inviteId: added?.inviteId,
    );

    // Brokers need a listing for Storage authorization. Invited owners use
    // their claimed invite, so no public draft is needed before the batch.
    if (!owner && listing.photos.any((p) => !p.startsWith('http')) && !(await ref.get(const GetOptions(source: Source.server))).exists) {
      await ref.set(publicDoc(listing, active: false));
    }
    final uploaded = await Tk2Cloud.uploadPhotos(listing, ownerInviteId: owner ? added!.inviteId : null);
    final batch = _db.batch()
      ..set(ref, publicDoc(uploaded, active: store.isActive(id)))
      ..set(_db.doc('tk2Private/$id'), {
        'brokerUid': brokerUid,
        if (added != null) 'ownerUid': added.ownerUid,
        if (added?.inviteId != null) 'inviteId': added!.inviteId,
        if (added == null && !owner) 'ownerContact': _recipient(listing.ownerPhone),
        if (owner) 'ownerAnswers': ownerAnswers,
        'listing': uploaded.toJson(),
        'inactive': store.inactive(id)?.toJson(),
        'updatedAt': FieldValue.serverTimestamp(),
      }, SetOptions(merge: true));
    if (owner) {
      batch.update(_db.doc('tk2Invites/${added!.inviteId}'), {'ownerUid': _uid, 'listingId': id, 'updatedAt': FieldValue.serverTimestamp()});
    }
    await batch.commit();
    if (!identical(uploaded, listing) && identical(store.listing(id), listing)) store.replacePhotos(id, uploaded.photos);
  }

  void removeListing(String id) => _try(() async {
    await _db.doc('tk2Private/$id').delete();
    await _db.doc('tk2Listings/$id').delete();
  }, 'remove $id');

  /// The listing an owner added from invite [inviteId], or null until they send it.
  String? listingForInvite(String inviteId) {
    for (final e in _addedBy.entries) {
      if (e.value.inviteId == inviteId) return e.key;
    }
    return null;
  }

  // ------------------------------------------------------- photo upload links

  /// The broker's open photo links: drop id → listing and photos already taken in.
  final drops = <String, ({String listingId, DateTime expires, Set<String> seen})>{};
  Timer? _dropTimer;

  void _followDrops() {
    _subs.add(
      _db.collection('tk2PhotoDrops').where('brokerUid', isEqualTo: _uid).snapshots().listen((q) {
        drops.clear();
        for (final d in q.docs) {
          final j = d.data();
          final expires = j['expiresAt'];
          drops[d.id] = (
            listingId: j['listingId'] as String? ?? '',
            expires: expires is Timestamp ? expires.toDate() : DateTime.now(),
            seen: {for (final u in (j['seen'] as List? ?? const [])) if (u is String) u},
          );
        }
        unawaited(collectDrops());
      }, onError: (Object e) => error.value = 'photo links: $e'),
    );
    _dropTimer?.cancel();
    _dropTimer = Timer.periodic(const Duration(minutes: 1), (_) => collectDrops());
  }

  /// "Get a link to upload photos": one open drop per house (7 days).
  Future<String> photoDrop(String listingId, String title) async {
    final now = DateTime.now();
    for (final e in drops.entries) {
      if (e.value.listingId == listingId && e.value.expires.isAfter(now.add(const Duration(days: 1)))) return e.key;
    }
    final ref = _db.collection('tk2PhotoDrops').doc();
    final expires = now.add(const Duration(days: 7));
    await ref.set({
      'brokerUid': _uid,
      'listingId': listingId,
      'title': title,
      'seen': <String>[],
      'createdAt': FieldValue.serverTimestamp(),
      'expiresAt': Timestamp.fromDate(expires),
    });
    drops[ref.id] = (listingId: listingId, expires: expires, seen: <String>{});
    return ref.id;
  }

  /// Photos uploaded to [dropId] that the app has not taken in yet. They are
  /// marked taken, so each one arrives once.
  Future<List<String>> takeDrop(String dropId) async {
    final drop = drops[dropId];
    if (drop == null) return const [];
    final fresh = [for (final u in await Tk2Cloud.dropPhotos(dropId)) if (!drop.seen.contains(u)) u];
    if (fresh.isEmpty) return const [];
    drop.seen.addAll(fresh);
    await _db.doc('tk2PhotoDrops/$dropId').update({'seen': FieldValue.arrayUnion(fresh)});
    return fresh;
  }

  /// Puts new uploads on their houses (up to 10 photos). A house open in the
  /// listing form is left to the form, which takes them in itself.
  Future<void> collectDrops() async {
    final now = DateTime.now();
    for (final e in [...drops.entries]) {
      final id = e.value.listingId;
      if (store.editingListing == id || e.value.expires.isBefore(now.subtract(const Duration(days: 1)))) continue;
      final l = store.listing(id);
      if (l == null || l.photos.length >= 10) continue;
      try {
        final fresh = await takeDrop(e.key);
        if (fresh.isEmpty) continue;
        final now = store.listing(id);
        if (now != null) await store.saveListing(now.copyWith(photos: [...now.photos, ...fresh].take(10).toList()));
      } catch (err) {
        error.value = 'photo link: $err';
      }
    }
  }

  // ------------------------------------------------------ tenant form links

  /// "Send link to tenant": the broker's open link for one tenant. The
  /// tenant fills it on the web without signing in (the id is the key).
  Future<String> tenantLink({required String name, required String phone}) async {
    final ref = _db.collection('tk2TenantLinks').doc();
    await ref.set({
      'brokerUid': _uid,
      'brokerName': store.brokerName,
      'brokerPhone': store.brokerPhone,
      'name': name,
      'phone': _recipient(phone),
      'status': 'waiting',
      'createdAt': FieldValue.serverTimestamp(),
    });
    return ref.id;
  }

  /// Broker: "Cancel link and add manually". The web form stops taking answers.
  Future<void> cancelTenantLink(String id) =>
      _db.doc('tk2TenantLinks/$id').update({'status': 'cancelled', 'updatedAt': FieldValue.serverTimestamp()});

  /// Filled forms land on their tenant by themselves, then the link closes.
  void _followTenantLinks() {
    final backup = records;
    _subs.add(
      _db.collection('tk2TenantLinks').where('brokerUid', isEqualTo: _uid).where('status', isEqualTo: 'filled').snapshots().listen((q) async {
        for (final d in q.docs) {
          if (backup == null || !backup.active) return;
          final answers = d.data()['answers'];
          if (answers is! Map) continue;
          final cards = store.tenants.where((t) => t.linkId == d.id);
          if (cards.isEmpty) continue;
          final key = 'tenants/${cards.first.id}';
          try {
            await store.takeTenantAnswers(d.id, Map<String, dynamic>.from(answers));
            await _db.waitForPendingWrites();
            if (!backup.active || store.pendingRecords.contains(key)) continue;
            await d.reference.update({'status': 'taken', 'updatedAt': FieldValue.serverTimestamp()});
          } catch (e) {
            error.value = 'tenant link: $e';
          }
        }
      }, onError: (Object e) => error.value = 'tenant links: $e'),
    );
  }

  /// Web: the tenant's link. Null when it does not exist.
  Future<Map<String, dynamic>?> openTenantLink(String id) async => (await _db.doc('tk2TenantLinks/$id').get()).data();

  /// Web: the tenant sends their answers. Only once, and only while the broker waits.
  Future<void> fillTenantLink(String id, Map<String, Object?> answers) =>
      _db.doc('tk2TenantLinks/$id').update({'answers': answers, 'status': 'filled', 'filledAt': FieldValue.serverTimestamp()});

  /// "Send link to owner": saves the invite and returns its id for the link.
  Future<String> invite({required String houseName, required String ownerName, required String recipient}) async {
    final ref = _db.collection('tk2Invites').doc();
    await ref.set({
      'brokerUid': _uid,
      'brokerName': store.brokerName,
      'brokerPhone': store.brokerPhone,
      'houseName': houseName,
      'ownerName': ownerName,
      'recipient': _recipient(recipient),
      'createdAt': FieldValue.serverTimestamp(),
    });
    return ref.id;
  }

  static String _recipient(String value) {
    final text = value.trim().toLowerCase();
    if (text.isEmpty || text.contains('@')) return text;
    final digits = text.replaceAll(RegExp(r'\D'), '');
    return !text.startsWith('+') && digits.length == 10 ? '+91$digits' : '+$digits';
  }

  Future<void> visitStatus(String id, String status) async {
    final visit = (await _db.doc('tk2Visits/$id').get()).data();
    if (Tk2Cloud.live || visit?['paymentVersion'] == 1) {
      await visitPayments.cancel(id, status);
    } else {
      await _db.doc('tk2Visits/$id').update({'status': status, 'updatedAt': FieldValue.serverTimestamp()});
    }
  }

  Future<String> gatePass(String visitId, String path) async {
    final url = await Tk2Cloud.uploadGatePass(visitId, path);
    await _db.doc('tk2Visits/$visitId').update({'gatePass': url, 'updatedAt': FieldValue.serverTimestamp()});
    return url;
  }

  bool get _backupComplete =>
      records?.status.value == BrokerBackup.current &&
      store.pendingRecords.isEmpty && _pending.isEmpty && _queuedListings.isEmpty;

  Future<Map<String, dynamic>> closure(String expectedUid) async {
    final user = Tk2Cloud.auth.currentUser;
    if (user == null || !Tk2Cloud.hasBrokerSession || user.uid != expectedUid ||
        expectedUid.isEmpty || expectedUid != store.recordOwner) {
      throw StateError('Sign in again');
    }
    final token = await user.getIdTokenResult(true);
    final visits = await _db.collection('tk2Visits').where('brokerUid', isEqualTo: expectedUid)
        .get(const GetOptions(source: Source.server));
    final deals = await _db.collection('tk2Deals').where('brokerUid', isEqualTo: expectedUid)
        .get(const GetOptions(source: Source.server));
    final now = DateTime.now();
    return brokerClosure(
      owner: expectedUid,
      session: store.recordOwner == expectedUid ? _uid : '',
      authenticatedAt: token.authTime,
      now: now,
      synced: (_erasing == expectedUid || _backupComplete) && !visits.metadata.hasPendingWrites,
      booked: visits.docs.any((doc) => doc.data()['status'] == VisitStatus.booked),
      dealing: deals.docs.any((doc) {
        final deal = _dealFromCloud(doc.id, doc.data());
        return deal.ended == null && deal.stage(now) != DealStage.living;
      }),
    );
  }

  /// Set once deletion has started for this login: sync is stopped then, so a
  /// retry after a lost connection must not wait for a finished backup.
  String _erasing = '';

  /// Everything a broker's links point at, besides the houses themselves.
  static const _linkCollections = ['tk2TenantLinks', 'tk2PhotoDrops', 'tk2Invites'];

  /// Deletes the broker's houses, photos, links, tenants, tasks and profile,
  /// then the login itself, last, so a failure half-way can be tried again.
  /// Visits, deals and payments stay: the other people in them need them.
  /// Keep the login bound to the broker who opened the confirmation screen.
  /// Never treat signing out after a failed Auth deletion as a successful close.
  Future<void> deleteAccount(String uid) async {
    final user = Tk2Cloud.auth.currentUser;
    if (user == null || user.uid != uid || (await closure(uid))['canClose'] != true) {
      throw StateError('Check account closure requirements again.');
    }
    void checkSession() {
      if (uid != _uid || uid != store.recordOwner) throw StateError('Sign in again');
    }
    final mine = await _db.collection('tk2Private').where('brokerUid', isEqualTo: uid)
        .get(const GetOptions(source: Source.server));
    checkSession();
    if (_erasing != uid && !_backupComplete || mine.metadata.hasPendingWrites) throw StateError('Sync first');
    await unregisterReminders();
    checkSession();
    if (_erasing != uid && !_backupComplete) throw StateError('Sync first');
    _erasing = uid;
    stop();
    try {
      await BrokerRecords.erase(_db, uid);
      for (final d in mine.docs) {
        checkSession();
        // Before the house: the storage rule reads its owner from there.
        await Tk2Cloud.deleteFolder('tk2/listings/${d.id}');
        final batch = _db.batch();
        batch.delete(d.reference);
        batch.delete(_db.doc('tk2Listings/${d.id}'));
        await batch.commit();
      }
      for (final name in _linkCollections) {
        checkSession();
        final links = await _db.collection(name).where('brokerUid', isEqualTo: uid)
            .get(const GetOptions(source: Source.server));
        for (final d in links.docs) {
          if (name == 'tk2PhotoDrops') await Tk2Cloud.deleteFolder('tk2/drops/${d.id}');
          await d.reference.delete();
        }
      }
      checkSession();
      await _db.doc('tk2Brokers/$uid').delete();
      checkSession();
      await user.delete();
      _erasing = '';
    } catch (_) {
      // The user may still be signed in. Do not publish a success result.
      if (uid == _uid && uid == store.recordOwner) {
        error.value = 'Account closure incomplete. Sign in again to check your account.';
      }
      rethrow;
    }
  }

  // ---------------------------------------------------------------- web app

  // Reading a past booking must not replace the current link's broker.
  Future<({Tk2Listing listing, String name, String phone})?> visitProperty(String id) async {
    final j = (await _db.doc('tk2Listings/$id').get(const GetOptions(source: Source.server))).data();
    if (j == null || j['id'] != id || j['t'] is! String || j['active'] == false) return null;
    return (listing: tk2ListingFromPublic(j), name: j['bn'] as String? ?? '', phone: j['bp'] as String? ?? '');
  }

  /// Tenant link #l-ID: the public listing (null when removed or turned off).
  Future<Tk2Listing?> openListing(String id) async {
    final j = (await _db.doc('tk2Listings/$id').get()).data();
    if (j == null || (Tk2Cloud.live && (j['id'] != id || j['t'] is! String))) return null;
    // Off the market: only the tenant who blocked it can still open it.
    if (j['active'] == false) {
      final mine = _uid.isNotEmpty && await _db.doc('tk2Deals/${_uid}_$id').get().then((d) => d.exists).catchError((Object _) => false);
      if (!mine) return null;
    }
    brokerOf[id] = j['brokerUid'] as String? ?? '';
    store.brokerName = j['bn'] as String? ?? '';
    store.brokerPhone = j['bp'] as String? ?? '';
    return tk2ListingFromPublic(j);
  }

  String _inviteBrokerUid = '';

  /// Verify ownership before using any invite details in this session.
  Future<Tk2OwnerInvite> claimInvite(String id, String ownerName) async {
    if (_uid.isEmpty) throw StateError('Sign in to open this invite');
    final ref = _db.doc('tk2Invites/$id');
    final j = await _db.runTransaction((tx) async {
      final data = (await tx.get(ref)).data();
      if (data == null || data['brokerUid'] == _uid) throw StateError('Invite unavailable');
      if (data['ownerUid'] != _uid) {
        tx.update(ref, {'ownerUid': _uid, 'ownerName': ownerName, 'updatedAt': FieldValue.serverTimestamp()});
      }
      return data;
    });
    inviteId = id;
    _inviteBroker = j['brokerName'] as String? ?? '';
    _inviteBrokerPhone = j['brokerPhone'] as String? ?? '';
    _inviteBrokerUid = j['brokerUid'] as String? ?? '';
    final listing = j['listingId'] as String?;
    return (
      brokerName: _inviteBroker,
      listingId: listing ?? '',
      papersOnly: j['ask'] == 'papers',
      papers: _papers(id, j),
      owners: listing == null ? 0 : await _ownersOf(listing),
    );
  }

  static Map<String, String> _papers(String id, Map<String, dynamic>? invite) => {
    for (final e in (invite?['papers'] as Map? ?? const {}).entries)
      if ('${e.value}'.startsWith('tk2/owners/$id/')) '${e.key}': '${e.value}',
  };

  /// How many owners the person said the house has (0 = not known).
  Future<int> _ownersOf(String listingId) async {
    try {
      final answers = (await _db.doc('tk2Private/$listingId').get()).data()?['ownerAnswers'];
      return answers is Map && answers['owners'] is int ? answers['owners'] as int : 0;
    } catch (_) {
      return 0;
    }
  }

  /// Web: saves what the owner sent (paper name → private file) on their invite.
  Future<void> saveOwnerPapers(String inviteId, Map<String, String> papers) => _db.doc('tk2Invites/$inviteId').update({
    'papers': papers,
    'papersAt': FieldValue.serverTimestamp(),
    'updatedAt': FieldValue.serverTimestamp(),
  });

  /// Papers an owner already sent from the sign-up link of this house. The
  /// broker and that owner can read them; empty for anyone else.
  Future<Map<String, String>> ownerPapers(String listingId) async {
    try {
      final id = (await _db.doc('tk2Private/$listingId').get()).data()?['inviteId'] as String?;
      return id == null ? const {} : _papers(id, (await _db.doc('tk2Invites/$id').get()).data());
    } catch (_) {
      return const {};
    }
  }

  /// Web: follow own visits (with their codes) and own deals after signing in.
  /// One person can be a tenant in one deal and an owner in another.
  void startTenant() {
    if (_uid.isEmpty) return;
    stop();
    tenantVisits.value = const AsyncSnapshot.waiting();
    _firstVisits = Timer(const Duration(seconds: 15), () {
      tenantVisits.value = AsyncSnapshot.withError(ConnectionState.done, TimeoutException('Visits unavailable'));
    });
    _subs.add(_visits(_db.collection('tk2Visits').where('customerUid', isEqualTo: _uid), withCodes: true));
    _subs.add(_deals('tenantUid'));
    _subs.add(_deals('verifiedOwnerUid'));
  }

  // ------------------------------------------------------------------ deals
  // tk2Deals/{id}: one document per finalised house. Each person writes only
  // their own part ('b' broker, 't' tenant, 'o' owner); the rules enforce it.

  final _dealsBy = <String, List<Tk2Deal>>{};

  StreamSubscription<Object?> _deals(String field, {bool block = false}) => _db.collection('tk2Deals').where(field, isEqualTo: _uid).snapshots().listen((q) {
    _dealsBy[field] = [
      for (final d in q.docs) _dealFromCloud(d.id, d.data()),
    ];
    final all = {
      for (final list in _dealsBy.values)
        for (final d in list) d.id: d,
    };
    store.applyDeals(all.values.toList(), block: block);
  }, onError: (Object e) => error.value = 'deals: $e');

  /// Whose listing this is (the broker's own, or the one a tenant opened).
  String brokerUidFor(String listingId) => brokerOf[listingId] ?? (inviteId == null ? _uid : _inviteBrokerUid);

  /// Which side of [d] the signed-in person is on (web).
  DealRole? roleIn(Tk2Deal d) {
    if (_uid.isEmpty) return null;
    if (d.tenantUid == _uid) return DealRole.tenant;
    if (d.brokerUid == _uid) return DealRole.broker;
    return d.ownerUid == _uid ? DealRole.owner : null;
  }

  /// Sends what [role] changed. The broker may also correct the owner's name and number, and end the deal.
  void dealPart(Tk2Deal d, DealRole role) => _try(
    () => _db.doc('tk2Deals/${d.id}').update({
      Tk2Deal.who(role)[0]: _clientDealPart(d, role),
      if (role == DealRole.broker) ...{'ownerName': d.ownerName, 'ownerPhone': d.ownerPhone},
      'updatedAt': FieldValue.serverTimestamp(),
    }),
    'deal ${d.id}',
  );

  /// Try to open as a party first. A verified owner can claim using only the
  /// id, so the deal contents remain private until the claim succeeds.
  Future<Tk2Deal?> openDeal(String id) async {
    if (_uid.isEmpty) return null;
    final ref = _db.doc('tk2Deals/$id');
    const server = GetOptions(source: Source.server);
    Map<String, dynamic>? j;
    try {
      j = (await ref.get(server)).data();
    } on FirebaseException catch (e) {
      if (e.code != 'permission-denied') rethrow;
      try {
        await ref.update({'verifiedOwnerUid': _uid, 'updatedAt': FieldValue.serverTimestamp()});
      } on FirebaseException catch (e) {
        if (e.code != 'permission-denied' && e.code != 'not-found') rethrow;
      }
      j = (await ref.get(server)).data();
    }
    if (j == null) return null;
    final d = _dealFromCloud(id, j);
    brokerOf[d.listingId] = d.brokerUid;
    await store.putDeal(d);
    return d;
  }

  static const _completionFields = {
    DealRole.tenant: {'tokenPaid', 'tokenAt', 'paid', 'paidAt', 'signed', 'signedAt'},
    DealRole.owner: {'feePaid', 'feeAt', 'brokPaid', 'paidAt', 'signed', 'signedAt'},
  };

  Map<String, dynamic> _clientDealPart(Tk2Deal deal, DealRole role) {
    final client = {...deal.part(role)}..removeWhere((key, _) => _completionFields[role]?.contains(key) ?? false);
    if (role == DealRole.owner) {
      final replies = client.remove('rep') as Map? ?? const {};
      client['repairApprovals'] = {
        for (final entry in replies.entries)
          if (entry.value is Map && entry.value['ok'] is bool) '${entry.key}': entry.value['ok'],
      };
    }
    return client;
  }

  Tk2Deal _dealFromCloud(String id, Map<String, dynamic> data) {
    final completion = data['completion'] as Map? ?? const {};
    final deal = {...data, 'id': id, 'ownerUid': data['verifiedOwnerUid'], 'createdAt': Tk2Cloud.millis(data['createdAt'])};
    for (final entry in _completionFields.entries) {
      final key = Tk2Deal.who(entry.key)[0];
      final client = Map<String, dynamic>.from(data[key] as Map? ?? const {});
      final server = completion[key] as Map? ?? const {};
      client.removeWhere((key, _) => entry.value.contains(key));
      if (entry.key == DealRole.owner) {
        final approvals = client.remove('repairApprovals') as Map? ?? const {};
        final payments = server['rep'] as Map? ?? const {};
        client['rep'] = {
          for (final id in {...approvals.keys, ...payments.keys})
            '$id': {
              if (approvals[id] is bool) 'ok': approvals[id],
              if (payments[id] is Map && payments[id]['paid'] == true) ...{'paid': true, 'at': payments[id]['at']},
            },
        };
      }
      deal[key] = {...client, for (final field in entry.value) if (server.containsKey(field)) field: server[field]};
    }
    return Tk2Deal.fromJson(deal);
  }

  static String _slug(String society) => society.trim().toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-');

  /// A society's shared steps (null when no broker has written them yet).
  Future<List<dynamic>?> fetchPlaybook(String society) async {
    if (_slug(society).length < 2) return null;
    final j = (await _db.doc('tk2Playbooks/${_slug(society)}').get()).data();
    return j == null ? null : List<dynamic>.from(j['steps'] as List? ?? const []);
  }

  /// Shares a society's steps with other brokers. The first broker creates
  /// the playbook; later edits are kept as 'proposed' until TrustKeyper checks
  /// them (the team copies them into 'steps').
  void playbook(String society, List<dynamic> steps) => _try(() async {
    final ref = _db.doc('tk2Playbooks/${_slug(society)}');
    final mine = {'brokerUid': _uid, 'steps': steps, 'at': FieldValue.serverTimestamp()};
    if ((await ref.get()).exists) {
      await ref.update({'proposed': mine, 'updatedAt': FieldValue.serverTimestamp()});
    } else {
      await ref.set({'name': society.trim(), 'steps': steps, 'brokerUid': _uid, 'checked': false, 'updatedAt': FieldValue.serverTimestamp()});
    }
  }, 'playbook $society');

  Future<Tk2Visit> bookVisit({required String listingId, required String name, required DateTime at}) =>
      visitPayments.pay(listingId: listingId, name: name, at: at,
          expectedAmountPaise: Tk2Cloud.live ? (store.listing(listingId)?.visitFee ?? -1) * 100 : null);

  Future<Tk2Visit> recoverVisitPayment(String listingId) => visitPayments.recover(listingId);

  /// Tenant journeys kept by the web session.
  void session(Map<String, Map<String, dynamic>> trips) {
    if (_uid.isEmpty) return;
    for (final e in trips.entries) {
      final broker = brokerOf[e.key];
      if (broker == null || broker.isEmpty) continue;
      _try(
        () => _db.doc('tk2Trips/${_uid}_${e.key}').set({
          'customerUid': _uid,
          'brokerUid': broker,
          'listingId': e.key,
          'answers': e.value,
          'updatedAt': FieldValue.serverTimestamp(),
        }),
        'trip ${e.key}',
      );
    }
  }
}

/// A house the owner added: their name, number and who has the keys fill the
/// broker's private block, unless the broker already typed them.
Tk2Listing tk2WithOwnerAnswers(Tk2Listing l, Map<String, dynamic> a) {
  String t(String k) => (a[k] as String? ?? '').trim();
  final keys = switch (t('keys')) {
    'Me' => 'With owner',
    'Security' => 'With security',
    _ => '',
  };
  final holder = const {'Another broker', 'Another property broker'}.contains(t('keys')) ? 'Another property agent' : t('keys');
  final who = [holder, t('keyName'), t('keyPhone')].where((x) => x.isNotEmpty && x != 'Me').join(' · ');
  final note = [if (who.isNotEmpty) 'Keys: $who', if (t('keyNote').isNotEmpty) t('keyNote')].join('\n');
  return l.copyWith(
    fromOwner: true,
    ownerName: l.ownerName.isEmpty ? t('ownerName') : null,
    ownerPhone: l.ownerPhone.isEmpty && !t('ownerContact').contains('@') ? t('ownerContact') : null,
    keys: l.keys.isEmpty && keys.isNotEmpty ? keys : null,
    note: l.note.isEmpty && note.isNotEmpty ? note : null,
  );
}

/// What an owner's sign-up link leads to, once its recipient has signed in.
typedef Tk2OwnerInvite = ({String brokerName, String listingId, bool papersOnly, Map<String, String> papers, int owners});
