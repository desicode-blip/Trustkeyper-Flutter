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
import '../../direct_rent/data/direct_rent.dart';
import '../../direct_rent/presentation/rent_office.dart';
import '../data/broker_portal.dart';
part 'broker_portal_widgets.dart';
part 'broker_portal_brokers.dart';
part 'broker_portal_money.dart';
part 'broker_portal_problems.dart';
part 'broker_portal_commissions.dart';

class BrokerPortalScreen extends StatefulWidget {
  const BrokerPortalScreen({
    super.key,
    required this.gateway,
    this.onOpenOldTools,
    this.onLogout,
    this.adminName,
    this.now,
    this.rent,
  });
  final BrokerPortalGateway gateway;

  /// Rent paid straight to owners. Without it the Rent page is not shown.
  final RentGateway? rent;
  final VoidCallback? onOpenOldTools, onLogout;
  final String? adminName;
  final DateTime Function()? now;
  @override
  State<BrokerPortalScreen> createState() => _Portal();
}

const _menu = ['Home', 'Brokers', 'Money', 'Problems', 'Commissions', 'Rent'];
const _icons = [
  Icons.home_outlined,
  Icons.people_outline,
  Icons.wallet_outlined,
  Icons.report_problem_outlined,
  Icons.percent_rounded,
  Icons.currency_rupee,
];

class _Portal extends State<BrokerPortalScreen> with WidgetsBindingObserver {
  Overview? data;
  BrokerPage? page;
  String? uid, receipt, error;
  int section = 0, tab = 0, version = 0;
  String filter = 'All', query = '';
  bool sortedOpen = false, loading = false, busy = false, visible = true;
  DateTime? updated;
  late final Timer timer;
  final search = TextEditingController();
  DateTime get now =>
      _ist((widget.now?.call() ?? DateTime.now()).millisecondsSinceEpoch);
  int get pages => widget.rent == null ? _menu.length - 1 : _menu.length;
  String get admin => widget.adminName?.trim().isNotEmpty == true
      ? widget.adminName!.trim()
      : 'Admin';
  BrokerPortalGateway get api => widget.gateway;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    timer = Timer.periodic(const Duration(seconds: 60), (_) {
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
    if (visible && !busy && !loading) refresh();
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

  void go(
    int index, {
    String chip = 'All',
    String? broker,
    int selected = 0,
    String? payment,
  }) {
    if (busy) return;
    tkHideKeyboard();
    search.clear();
    change(() {
      section = index;
      filter = chip;
      query = '';
      tab = selected;
      uid = broker;
      receipt = payment;
      page = null;
      if (broker != null) updated = null;
      sortedOpen = false;
      error = null;
    });
    refresh();
  }

  void back() {
    if (receipt != null) {
      change(() {
        receipt = null;
      });
      refresh();
    } else {
      go(section, chip: filter);
    }
  }

  Future<void> refresh() async {
    final key = ++version;
    change(() {
      loading = true;
    });
    try {
      final next = await api.overview();
      if (!mounted || key != version) return;
      final gone =
          uid != null &&
          !next.brokers.any((b) => b.uid == uid) &&
          next.truncated.isEmpty;
      final detail = uid == null || gone ? null : await api.broker(uid!);
      if (!mounted || key != version) return;
      change(() {
        data = next;
        page = detail;
        updated = now;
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
      if (uid != null &&
          e is FirebaseFunctionsException &&
          e.code == 'not-found') {
        tell('Broker no longer listed');
        go(1);
        return;
      }
      change(() {
        error = _message(e);
        if (error == _denied) {
          data = null;
          page = null;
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

  MoneyRow? get paymentRow => (page?.money ?? data?.money ?? <MoneyRow>[])
      .where((r) => r.id == receipt)
      .firstOrNull;
  Future<void> run(Future<void> Function() fn, {bool save = true}) async {
    if (busy) return;
    change(() {
      busy = true;
    });
    try {
      await fn();
      if (save && mounted) tell('Saved');
    } catch (e) {
      tell(_message(e));
    } finally {
      if (save && mounted) await refresh();
      change(() {
        busy = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 900;
    final items = [
      for (int i = 0; i < pages; i++)
        ListTile(
          selected: section == i,
          selectedColor: AppColors.primary,
          selectedTileColor: AppColors.primarySoft,
          leading: Icon(_icons[i]),
          title: Text(_menu[i]),
          onTap: () => go(i),
        ),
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
          _button('Try again', refresh),
        ]),
      if (data != null) ...[
        if (data!.truncated.isNotEmpty)
          () => const Text('Showing the newest records only'),
        if (receipt != null && paymentRow != null)
          ..._receipt(paymentRow!)
        else if (uid != null) ...[
          if (page != null) ..._broker(page!),
        ] else
          ...switch (section) {
            0 => _home(data!),
            1 => _brokers(data!),
            2 => _money(data!.money, searchable: true),
            3 => _problems(data!.problems),
            4 => _commissions(data!),
            _ => <Widget Function()>[],
          },
      ],
      if (section == 5)
        () => RentOffice(gateway: widget.rent!, stamp: updated),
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
                        for (int i = 0; i < pages; i++)
                          Expanded(
                            child: InkWell(
                              onTap: () => go(i),
                              child: Padding(
                                padding: const EdgeInsets.symmetric(
                                  vertical: 10,
                                ),
                                child: Column(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(
                                      _icons[i],
                                      color: i == section
                                          ? AppColors.primary
                                          : AppColors.muted,
                                    ),
                                    Padding(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 2,
                                      ),
                                      child: FittedBox(
                                        fit: BoxFit.scaleDown,
                                        child: Text(
                                          _menu[i],
                                          maxLines: 1,
                                          textAlign: TextAlign.center,
                                          style: TextStyle(
                                            fontSize: 16,
                                            color: i == section
                                                ? AppColors.primary
                                                : AppColors.muted,
                                          ),
                                        ),
                                      ),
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
                        Expanded(child: ListView(children: items)),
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
                            if (uid != null || receipt != null)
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
                            IconButton(
                              tooltip: 'Refresh',
                              onPressed: loading || busy ? null : refresh,
                              icon: const Icon(Icons.refresh),
                            ),
                            if (!wide)
                              PopupMenuButton<int>(
                                tooltip: 'Admin menu',
                                onSelected: (i) => [
                                  widget.onOpenOldTools,
                                  widget.onLogout,
                                ][i]?.call(),
                                itemBuilder: (_) => [
                                  for (int i = 0; i < 2; i++)
                                    PopupMenuItem(
                                      value: i,
                                      enabled: tools[i].enabled,
                                      child: tools[i].title!,
                                    ),
                                ],
                                child: Padding(
                                  padding: const EdgeInsets.all(6),
                                  child: _avatar(admin),
                                ),
                              ),
                          ],
                        ),
                      ),
                      if (data?.mode == 'test' && section != 5)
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
                                key: ValueKey('$section/$uid/$tab/$receipt'),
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

  List<Widget Function()> _home(Overview d) {
    final jobs = [
      (
        'Urgent problems',
        d.problems.where((p) => !p.sorted && p.level == 'urgent').length,
        3,
        'Act now',
        Icons.error,
        AppColors.error,
      ),
      (
        'Things to check',
        d.problems.where((p) => !p.sorted && p.level != 'urgent').length,
        3,
        'Check',
        Icons.warning,
        AppColors.warning,
      ),
      (
        'Brokers waiting for money',
        d.brokers.where((b) => b.waitingPaise > 0).length,
        1,
        'Waiting',
        Icons.wallet,
        AppColors.primary,
      ),
      (
        'Banks to check',
        d.brokers.where(_needsBank).length,
        1,
        'Banks to check',
        Icons.account_balance,
        AppColors.warning,
      ),
      (
        'Choose Our staff or Outside',
        d.brokers.where(_unmarked).length,
        1,
        'Unmarked',
        Icons.people,
        AppColors.primary,
      ),
    ];
    final visits =
        d.requests
            .where((r) => r.type == 'visit' && r.status == 'booked')
            .toList()
          ..sort((a, b) => a.atMs.compareTo(b.atMs));
    return [
      () => _title(
        'Good ${now.hour < 12
            ? 'morning'
            : now.hour < 17
            ? 'afternoon'
            : 'evening'}, $admin',
      ),
      if (jobs.every((j) => j.$2 == 0))
        () => _card([
          _tag('All good today', Icons.check_circle, AppColors.success),
        ], color: AppColors.successSoft),
      for (final j in jobs)
        if (j.$2 > 0)
          () => _card([
            Row(
              children: [
                Expanded(child: _tag(j.$1, j.$5, j.$6)),
                _title('${j.$2}'),
                const Icon(Icons.chevron_right),
              ],
            ),
          ], tap: () => go(j.$3, chip: j.$4)),
      () => _card([
        _wrap([
          for (final pair in [
            ('Customers paid', d.totals.paidPaise),
            ('Bank fee', d.totals.feePaise),
            ('Brokers get', d.totals.brokersGetPaise),
            ('Already sent', d.totals.sentPaise),
          ])
            SizedBox(
              width: 150,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [Text(pair.$1), _title(_cash(pair.$2))],
              ),
            ),
        ]),
        if (d.totals.feeUnknown > 0)
          Text(
            'Bank fee not known yet for ${d.totals.feeUnknown} '
            '${d.totals.feeUnknown == 1 ? 'payment' : 'payments'}',
          ),
      ], tap: () => go(2)),
      for (final day in ['Today', 'Tomorrow']) ...[
        () => _title('$day’s visits'),
        if (!visits.any((r) => _day(r.atMs) == day))
          () => const Text('No visits'),
        for (final r in visits)
          if (_day(r.atMs) == day) () => _request(r),
      ],
    ];
  }
}
