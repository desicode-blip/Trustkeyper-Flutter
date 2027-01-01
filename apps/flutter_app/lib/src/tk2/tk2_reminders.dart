import 'dart:async';

import 'package:cloud_functions/cloud_functions.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

import '../features/broker/data/push_token_readiness.dart';
import 'tk2_cloud.dart';
import 'tk2_manage.dart';
import 'tk2_plan.dart';
import 'tk2_store.dart';

/// Only anonymous minute slots leave the device. Visit alerts are scheduled by
/// the booking service so a new booking can wake a phone with a closed app.
List<int> reminderSlots(Tk2Store store, DateTime now) {
  final settings = store.notify;
  final result = <int>{};
  void add(DateTime at) {
    final ms = at.millisecondsSinceEpoch;
    final slot = ms - ms % 60000;
    if (slot > now.millisecondsSinceEpoch) result.add(slot);
  }

  final end = DateTime(now.year, now.month, now.day + 30);
  final items = tk2PlanItems(store, now, end, now: now);
  for (final item in items) {
    if (item.done || item.kind != 'task' || !settings.isOn(Tk2Notify.tasks)) {
      continue;
    }
    add(
      item.time ??
          DateTime(item.day.year, item.day.month, item.day.day, settings.hour),
    );
  }
  final houses = store.managed;
  final tenants = store.tenants;
  for (var d = 0; d <= 30; d++) {
    final morning = DateTime(now.year, now.month, now.day + d, settings.hour);
    if (!morning.isAfter(now)) continue;
    if (settings.isOn(Tk2Notify.today) ||
        settings.isOn(Tk2Notify.tenants) &&
            tenants.any((t) => t.followUpDue(morning))) {
      add(morning);
      continue;
    }
    for (final task in tk2ManageTasks(houses, store.reminders, morning)) {
      final kind = switch (task.kind) {
        'repair' => Tk2Notify.repairs,
        'checkup' => Tk2Notify.inspection,
        'fee' || 'ownerFee' => Tk2Notify.rent,
        _ => task.kind,
      };
      if (settings.isOn(kind)) {
        add(morning);
        break;
      }
    }
  }
  return (result.toList()..sort()).take(128).toList();
}

class Tk2RemindersClient with WidgetsBindingObserver {
  Tk2RemindersClient(this.store, this.openPlan);
  final Tk2Store store;
  final registration = ValueNotifier<String>('Checking notification access…');
  int _attempt = 0;

  Future<void> retryRegistration() async {
    if (!active) return;
    _last = null;
    registration.value = 'Checking notification access…';
    await _prepare(prompt: true);
  }
  final VoidCallback openPlan;
  final String? uid = Tk2Cloud.uid;
  StreamSubscription<String>? _refresh;
  StreamSubscription<RemoteMessage>? _opened, _foreground;
  Timer? _debounce;
  String? _token;
  String? _last;
  bool _stopped = false;
  Future<void> _writes = Future.value();
  bool get active => !_stopped && uid != null && Tk2Cloud.uid == uid;

  Future<void> start() async {
    if (kIsWeb ||
        !active ||
        ![
          TargetPlatform.android,
          TargetPlatform.iOS,
        ].contains(defaultTargetPlatform)) {
      return;
    }
    WidgetsBinding.instance.addObserver(this);
    store.addListener(_schedule);
    _opened = FirebaseMessaging.onMessageOpenedApp.listen(_open);
    _foreground = FirebaseMessaging.onMessage.listen((message) {
      if (active &&
          message.data['kind'] == 'tk2_reminder' &&
          message.data['category'] == 'plan') {
        onPlanReminder?.call();
      } else if (message.data['category'] == 'owner_house') {
        // The app is open: the house itself arrives and rings (Tk2Shell).
      } else if (active && message.data['kind'] == 'tk2_reminder' && message.data['screen'] == 'notifications') {
        onVisitUpdate?.call(message.notification?.body ?? 'Your visit status changed.');
      }
    });
    try {
      final initial = await FirebaseMessaging.instance.getInitialMessage();
      if (initial != null) _open(initial);
      await _prepare(prompt: true);
    } catch (_) {
      _retry();
    }
  }

  VoidCallback? onPlanReminder;
  VoidCallback? openNotifications;
  ValueChanged<String>? onVisitUpdate;
  void _open(RemoteMessage message) {
    if (!active || message.data['kind'] != 'tk2_reminder') return;
    if (message.data['screen'] == 'notifications' && openNotifications != null) {
      openNotifications!();
    } else {
      openPlan();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (active && state == AppLifecycleState.resumed) unawaited(_prepare());
  }

  Future<void> _prepare({bool prompt = false}) async {
    if (!active) return;
    final attempt = ++_attempt;
    try {
      final messaging = FirebaseMessaging.instance;
      final permission = prompt
          ? await messaging.requestPermission()
          : await messaging.getNotificationSettings();
      if (!active || attempt != _attempt) return;
      if (permission.authorizationStatus != AuthorizationStatus.authorized &&
          permission.authorizationStatus != AuthorizationStatus.provisional) {
        registration.value = 'Notifications are off. Allow TrustKeyper in your phone settings, then check again.';
        await _refresh?.cancel();
        _refresh = null;
        await _remove();
        return;
      }
      final apple = defaultTargetPlatform == TargetPlatform.iOS;
      if (apple && _token == null) registration.value = 'Waiting for Apple Push Notifications…';
      _refresh ??= messaging.onTokenRefresh.listen(
        _use,
        onError: (_) => _retry(),
      );
      final token = await readyMessagingToken(
        requiresApns: apple,
        readApnsToken: messaging.getAPNSToken,
        readMessagingToken: messaging.getToken,
        isActive: () => active && attempt == _attempt,
      );
      if (!active || attempt != _attempt) return;
      if (token != null) {
        _use(token);
      } else {
        _retry(apple: apple);
      }
    } catch (_) {
      if (attempt == _attempt) _retry();
    }
  }

  void _use(String token) {
    if (!active) return;
    if (_token != token) {
      final previous = _token;
      if (previous != null) unawaited(_unregister(previous));
      _token = token;
      _last = null;
    }
    _schedule();
  }

  void _retry({bool apple = false}) {
    if (!active) return;
    registration.value = apple
        ? 'Apple push registration is pending. Check the network and device signing. Retrying automatically.'
        : 'Could not register this phone. Retrying automatically.';
    _debounce?.cancel();
    _debounce = Timer(const Duration(minutes: 2), () => unawaited(_prepare()));
  }

  void _schedule() {
    if (!active || _token == null) return;
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 750), () {
      _writes = _writes.then((_) => _save());
    });
  }

  Future<void> _call(Map<String, Object> data) async {
    await FirebaseFunctions.instanceFor(region: 'asia-south1')
        .httpsCallable(
          'tk2RegisterReminders',
          options: HttpsCallableOptions(timeout: const Duration(seconds: 20)),
        )
        .call(data);
  }

  Future<void> _save() async {
    final token = _token;
    if (!active || token == null) return;
    try {
      final now = DateTime.now();
      final slots = reminderSlots(store, now);
      final visits =
          store.notify.isOn(Tk2Notify.visits) &&
          !store.notesMuted.contains('visits');
      final bankAlerts = !store.notesMuted.contains('money');
      final stamp = '$bankAlerts-${now.day}-$visits-$slots';
      if (_last == stamp) {
        registration.value = 'This phone is registered for reminders.';
        return;
      }
      registration.value = 'Saving your reminder schedule…';
      await _call({'token': token, 'visits': visits, 'slots': slots, 'bankAlerts': bankAlerts, 'expectedUid': uid!});
      if (active && token == _token) {
        _last = stamp;
        registration.value = 'This phone is registered for reminders.';
      }
    } catch (_) {
      _retry();
    }
  }

  Future<void> _unregister(String token) async {
    if (Tk2Cloud.uid != uid) return;
    try {
      await _call({
        'token': token,
        'remove': true,
      }).timeout(const Duration(seconds: 4));
    } catch (_) {
      // A disconnected phone must still be able to sign out.
    }
  }

  Future<void> _remove() async {
    final token = _token;
    _token = null;
    _last = null;
    if (token == null) return;
    await _writes.timeout(const Duration(seconds: 4), onTimeout: () {});
    await _unregister(token);
  }

  Future<void> stop({bool logout = false}) async {
    _stopped = true;
    _debounce?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    store.removeListener(_schedule);
    await _opened?.cancel();
    await _foreground?.cancel();
    await _refresh?.cancel();
    if (logout) {
      await _remove();
      if (Tk2Cloud.uid == uid && !kIsWeb) {
        try {
          await FirebaseMessaging.instance.deleteToken().timeout(
            const Duration(seconds: 4),
          );
        } catch (_) {}
      }
    }
  }
}
