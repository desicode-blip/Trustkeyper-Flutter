import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'package:cloud_functions/cloud_functions.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart' show NumberFormat;
import 'package:pdfrx/pdfrx.dart';
import 'package:url_launcher/url_launcher.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/app_brand.dart';
import '../../../core/widgets/tap_away_keyboard.dart';
import '../data/broker_portal.dart';
part 'broker_portal_widgets.dart';
part 'broker_portal_brokers.dart';
part 'broker_portal_money.dart';
part 'broker_portal_problems.dart';
part 'broker_portal_commissions.dart';
part 'broker_portal_home.dart';
part 'broker_portal_people.dart';
part 'broker_portal_rent.dart';
part 'broker_portal_accounts.dart';

class BrokerPortalScreen extends StatefulWidget {
  const BrokerPortalScreen({
    super.key,
    required this.gateway,
    this.onOpenOldTools,
    this.onLogout,
    this.adminName,
    this.now,
  });
  final BrokerPortalGateway gateway;
  final VoidCallback? onOpenOldTools, onLogout;
  final String? adminName;
  final DateTime Function()? now;
  @override
  State<BrokerPortalScreen> createState() => _Portal();
}

/// The pages, in menu order.
abstract final class _At {
  static const home = 0, brokers = 1, tenants = 2, owners = 3, homes = 4;
  static const rent = 5, money = 6, problems = 7;

  /// On a phone these sit at the bottom; the rest opens under "More".
  static const phone = [home, brokers, tenants, rent];
}

const _menu = [
  'Home',
  'Brokers',
  'Tenants',
  'Owners',
  'Homes',
  'Rent',
  'Money',
  'Problems',
  'Commissions',
];
const _icons = [
  Icons.home_outlined,
  Icons.badge_outlined,
  Icons.people_outline,
  Icons.vpn_key_outlined,
  Icons.apartment_outlined,
  Icons.calendar_month_outlined,
  Icons.wallet_outlined,
  Icons.report_problem_outlined,
  Icons.percent_rounded,
];

/// Where the admin is, kept so that Back returns to the same spot.
typedef _Place = ({
  int section,
  int tab,
  String filter,
  String query,
  String? uid,
  String? person,
  String? receipt,
});

class _Portal extends State<BrokerPortalScreen> with WidgetsBindingObserver {
  Overview? data;
  BrokerPage? page;
  PersonPage? human;
  String? uid, person, receipt, error;
  final trail = <_Place>[];
  int month = 0;
  int section = 0, tab = 0, version = 0;
  String filter = 'All', query = '';
  bool signupsOpen = false;
  bool sortedOpen = false, loading = false, busy = false, visible = true;
  DateTime? updated;
  late final Timer timer;
  final search = TextEditingController();
  DateTime get now => _ist(nowMs);
  String get admin => widget.adminName?.trim() ?? '';
  int get nowMs =>
      (widget.now?.call() ?? DateTime.now()).millisecondsSinceEpoch;
  BrokerPortalGateway get api => widget.gateway;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    // Each refresh reads every record, so an open page stays modest.
    timer = Timer.periodic(const Duration(minutes: 5), (_) {
      if (visible &&
          !loading &&
          !busy &&
          ModalRoute.of(context)?.isCurrent == true) {
        refresh();
      }
    });
    refresh();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    visible = state == AppLifecycleState.resumed;
    final age = updated == null ? null : now.difference(updated!);
    if (visible && !busy && !loading && (age == null || age.inMinutes >= 5)) {
      refresh();
    }
  }

  @override
  void dispose() {
    timer.cancel();
    search.dispose();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  void change(VoidCallback fn) {
    if (mounted) setState(fn);
  }

  void tell(String text) {
    if (mounted) {
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(content: Text(text)));
    }
  }

  _Place get here => (
    section: section,
    tab: tab,
    filter: filter,
    query: query,
    uid: uid,
    person: person,
    receipt: receipt,
  );

  /// Opens a page. [inside] keeps the way back to this one.
  void go(
    int index, {
    String chip = 'All',
    String? broker,
    String? someone,
    int selected = 0,
    String? payment,
    bool inside = false,
  }) {
    if (busy) return;
    final from = here;
    if (!inside && broker == null && someone == null && payment == null) {
      trail.clear();
    } else {
      trail.add(from);
    }
    _open((
      section: index,
      tab: selected,
      filter: chip,
      query: '',
      uid: broker,
      person: someone,
      receipt: payment,
    ));
  }

  void back() {
    if (busy) return;
    _open(
      trail.isEmpty
          ? (
              section: section,
              tab: 0,
              filter: 'All',
              query: '',
              uid: null,
              person: null,
              receipt: null,
            )
          : trail.removeLast(),
    );
  }

  void _open(_Place to) {
    tkHideKeyboard();
    search.text = to.query;
    final samePage = to.uid == uid && to.person == person;
    change(() {
      section = to.section;
      filter = to.filter;
      query = to.query;
      tab = to.tab;
      uid = to.uid;
      person = to.person;
      receipt = to.receipt;
      if (!samePage) {
        page = null;
        human = null;
      }
      sortedOpen = false;
      error = null;
    });
    // Lists are already here; only a person's own page is fetched.
    if (data == null || (!samePage && (uid != null || person != null))) {
      refresh(lists: data == null);
    }
  }

  Future<void> refresh({bool lists = true}) async {
    final key = ++version;
    change(() {
      loading = true;
    });
    try {
      final next = lists || data == null ? await api.overview() : data!;
      if (!mounted || key != version) return;
      final gone =
          uid != null &&
          !next.brokers.any((b) => b.uid == uid) &&
          next.truncated.isEmpty;
      final detail = uid == null || gone ? null : await api.broker(uid!);
      final someone = person == null ? null : await api.person(person!);
      if (!mounted || key != version) return;
      change(() {
        data = next;
        page = detail;
        human = someone;
        if (lists) updated = now;
        error = null;
        if (gone || detail?.broker.uid == '') {
          uid = null;
          page = null;
          receipt = null;
          tell('Broker no longer listed');
        }
        if (receipt != null && paymentRow == null) {
          receipt = null;
          tell('Payment no longer listed');
        }
      });
    } catch (e) {
      if (!mounted || key != version) return;
      if ((uid != null || person != null) &&
          e is FirebaseFunctionsException &&
          e.code == 'not-found') {
        tell(uid != null ? 'Broker no longer listed' : 'No longer listed');
        go(uid != null ? _At.brokers : section);
        return;
      }
      change(() {
        error = _message(e);
        if (error == _denied) {
          data = null;
          page = null;
          human = null;
          updated = null;
        }
      });
    } finally {
      if (key == version) {
        change(() {
          loading = false;
        });
      }
    }
  }

  MoneyRow? get paymentRow => <MoneyRow>[
    ...?data?.money,
    ...?page?.money,
  ].where((r) => r.id == receipt).firstOrNull;

  /// Returns whether it worked.
  Future<bool> run(Future<void> Function() fn, {bool save = true}) async {
    if (busy) return false;
    var worked = false;
    change(() {
      busy = true;
    });
    try {
      await fn();
      worked = true;
      if (save && mounted) tell('Saved');
    } catch (e) {
      tell(_message(e));
    } finally {
      if (save && mounted) await refresh();
      change(() {
        busy = false;
      });
    }
    return worked;
  }

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 900;
    final open = data?.problems.where((p) => !p.sorted).length ?? 0;
    final counts = {
      _At.home: data?.signups.length ?? 0,
      _At.problems: open,
      _At.rent: data?.rents.where((r) => r.lateMonths > 0).length ?? 0,
    };
    Widget entry(int i, VoidCallback tap) => ListTile(
      selected: section == i,
      selectedColor: AppColors.primary,
      selectedTileColor: AppColors.primarySoft,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      leading: Icon(_icons[i]),
      title: Text(_menu[i]),
      trailing: (counts[i] ?? 0) == 0
          ? null
          : _count(
              counts[i]!,
              i == _At.home ? AppColors.primary : AppColors.error,
            ),
      onTap: tap,
    );
    final items = [
      for (int i = 0; i < _menu.length; i++) entry(i, () => go(i)),
    ];
    final tools = [
      ListTile(
        leading: const Icon(Icons.apps),
        title: const Text('Old app tools'),
        onTap: widget.onOpenOldTools,
        enabled: widget.onOpenOldTools != null,
      ),
      ListTile(
        leading: const Icon(Icons.logout),
        title: const Text('Log out'),
        onTap: widget.onLogout,
        enabled: widget.onLogout != null,
      ),
    ];
    final rows = <Widget Function()>[
      if (error != null)
        () => _card([
          _tag(error!, Icons.error_outline, AppColors.error),
          if (updated != null) Text('Not updated since ${_time(updated!)}'),
          _button('Try again', () => refresh()),
        ]),
      if (data != null) ...[
        if (data!.truncated.isNotEmpty)
          () => const Text('Showing the newest records only'),
        if (receipt != null && paymentRow != null)
          ..._receipt(paymentRow!)
        else if (uid != null) ...[
          if (page != null) ..._broker(page!),
        ] else if (person != null) ...[
          if (human != null) ..._personPage(human!),
        ] else
          ...switch (section) {
            _At.home => _home(data!),
            _At.brokers => _brokers(data!),
            _At.tenants => _people(data!, 'tenant'),
            _At.owners => _people(data!, 'owner'),
            _At.homes => _homes(data!),
            _At.rent => _rent(data!),
            _At.money => _moneyPage(data!),
            _At.problems => _problems(data!.problems),
            _ => _commissions(data!),
          },
      ],
    ];
    return Theme(
      data: ThemeData(
        fontFamily: 'Roboto',
        fontFamilyFallback: const ['GeneralSans'],
        colorScheme: ColorScheme.fromSeed(
          seedColor: AppColors.primary,
          primary: AppColors.primary,
        ),
        textTheme: const TextTheme(
          bodyMedium: TextStyle(fontSize: 16, color: AppColors.body),
          bodyLarge: TextStyle(fontSize: 16, color: AppColors.body),
        ),
        scaffoldBackgroundColor: AppColors.surfaceMuted,
      ),
      child: TkTapAwayKeyboard(
        child: Scaffold(
          bottomNavigationBar: wide
              ? null
              : Material(
                  color: AppColors.background,
                  child: SafeArea(
                    top: false,
                    child: Row(
                      children: [
                        for (final i in _At.phone)
                          _bottom(
                            _menu[i],
                            _icons[i],
                            i == section,
                            () => go(i),
                          ),
                        _bottom(
                          'More',
                          Icons.menu,
                          !_At.phone.contains(section),
                          () => showModalBottomSheet<void>(
                            context: context,
                            isScrollControlled: true,
                            showDragHandle: true,
                            builder: (ctx) => SafeArea(
                              child: ListView(
                                shrinkWrap: true,
                                padding: const EdgeInsets.fromLTRB(
                                  12,
                                  0,
                                  12,
                                  12,
                                ),
                                children: [
                                  for (int i = 0; i < _menu.length; i++)
                                    if (!_At.phone.contains(i))
                                      entry(i, () {
                                        Navigator.pop(ctx);
                                        go(i);
                                      }),
                                  const Divider(),
                                  for (final tool in tools)
                                    ListTile(
                                      leading: tool.leading,
                                      title: tool.title,
                                      enabled: tool.enabled,
                                      onTap: () {
                                        Navigator.pop(ctx);
                                        tool.onTap?.call();
                                      },
                                    ),
                                ],
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
          body: SafeArea(
            child: Row(
              children: [
                if (wide)
                  Container(
                    width: 252,
                    color: AppColors.background,
                    child: Column(
                      children: [
                        const Padding(
                          padding: EdgeInsets.all(24),
                          child: AppBrand(height: 30),
                        ),
                        Expanded(
                          child: ListView(
                            padding: const EdgeInsets.symmetric(horizontal: 12),
                            children: items,
                          ),
                        ),
                        ...tools,
                      ],
                    ),
                  ),
                Expanded(
                  child: Column(
                    children: [
                      Material(
                        color: AppColors.background,
                        child: Row(
                          children: [
                            if (uid != null ||
                                person != null ||
                                receipt != null ||
                                trail.isNotEmpty)
                              IconButton(
                                tooltip: 'Back',
                                onPressed: busy ? null : back,
                                icon: const Icon(Icons.arrow_back),
                              ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: _title(
                                receipt != null ? 'Receipt' : _menu[section],
                              ),
                            ),
                            if (wide && updated != null)
                              Text(
                                'Updated ${_time(updated!)}',
                                style: const TextStyle(color: AppColors.muted),
                              ),
                            IconButton(
                              tooltip: 'Refresh',
                              onPressed: loading || busy
                                  ? null
                                  : () => refresh(),
                              icon: const Icon(Icons.refresh),
                            ),
                          ],
                        ),
                      ),
                      if (data?.mode == 'test')
                        Container(
                          width: double.infinity,
                          color: AppColors.warningSoft,
                          padding: const EdgeInsets.all(6),
                          child: const Text(
                            'Practice money. Nothing real is sent.',
                            textAlign: TextAlign.center,
                            style: TextStyle(
                              fontSize: 14,
                              color: AppColors.warning,
                            ),
                          ),
                        ),
                      if (loading || busy) const LinearProgressIndicator(),
                      Expanded(
                        child: AbsorbPointer(
                          absorbing: busy,
                          child: Center(
                            child: ConstrainedBox(
                              constraints: const BoxConstraints(maxWidth: 1100),
                              child: ListView.builder(
                                key: ValueKey(
                                  '$section/$uid/$person/$tab/$receipt',
                                ),
                                padding: const EdgeInsets.all(16),
                                itemCount: rows.length,
                                itemBuilder: (_, i) => Padding(
                                  padding: const EdgeInsets.only(bottom: 12),
                                  child: rows[i](),
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
