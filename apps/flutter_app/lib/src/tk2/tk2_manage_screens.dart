import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../core/theme/app_colors.dart';
import 'tk2_manage.dart';
import 'tk2_plan_screens.dart';
import 'tk2_store.dart';
import 'tk2_tenants.dart' show tk2Call, tk2WhatsApp;
import 'tk2_widgets.dart';

// Screens for property management: Profile → Reminders, the "My Properties"
// part of the Properties tab, a managed house's page, rent/fee marking,
// repairs, renewal and the work log.

const _cardShadow = [BoxShadow(color: Color(0x14172231), blurRadius: 18, offset: Offset(0, 6))];

const _h2 = TextStyle(fontSize: 18, height: 24 / 18, fontWeight: FontWeight.w600, color: AppColors.heading);
const _body = TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.body);
const _muted = TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted);

void _push(BuildContext context, Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));

/// Opens a managed house (and a repair on it, when [repairId] is given).
void openTk2Managed(BuildContext context, Tk2Store store, String id, {String repairId = ''}) {
  _push(context, Tk2ManagedPage(store: store, id: id));
  if (repairId.isNotEmpty) _push(context, Tk2RepairPage(store: store, managedId: id, repairId: repairId));
}

/// New managed house; [listingId] pre-fills it from one of the broker's properties.
void openTk2ManagedForm(BuildContext context, Tk2Store store, {String? id, String listingId = ''}) =>
    _push(context, Tk2ManagedForm(store: store, id: id, listingId: listingId));

/// The standard "Confidential · only for you" panel (Add property step 5).
class Tk2ConfidentialPanel extends StatelessWidget {
  const Tk2ConfidentialPanel({required this.children, this.others = 'tenants', super.key}) : safe = false;

  /// The same look for details that payers do see, such as a UPI ID: it says
  /// how they are kept, not that nobody sees them.
  const Tk2ConfidentialPanel.safe({required this.children, super.key}) : safe = true, others = '';
  final List<Widget> children;
  final bool safe;

  static const safeTitle = 'Your details are safe';
  static const safeNote = 'Encrypted, and used only to pay you. We never ask for your UPI PIN or bank password.';

  /// Who never sees it: "tenants", "customers", "owners".
  final String others;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: AppColors.successSoft,
      borderRadius: BorderRadius.circular(20),
      border: Border.all(color: const Color(0xFFBFE6CF)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(Icons.lock_outline, color: AppColors.success),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    safe ? safeTitle : 'Confidential · only for you',
                    style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: AppColors.success),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    safe ? safeNote : 'This is never shared with $others – not in the message, not on the link.',
                    style: const TextStyle(fontSize: 14, height: 20 / 14, color: AppColors.success),
                  ),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),
        ...children,
      ],
    ),
  );
}

// ------------------------------------------------------------------ reminders

/// Profile → Reminders: what TrustKeyper reminds the broker about. Everything
/// is on to start with.
class Tk2RemindersScreen extends StatelessWidget {
  const Tk2RemindersScreen({required this.store, super.key});
  final Tk2Store store;

  static String summary(Tk2Reminders r) {
    final on = Tk2Reminders.kinds.where((k) => r.isOn(k.$1)).length;
    return on == Tk2Reminders.kinds.length ? 'All on · rent late after the ${tk2Ordinal(r.lateDay)}' : '$on of ${Tk2Reminders.kinds.length} on';
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final r = store.reminders;
      return Scaffold(
        backgroundColor: Colors.white,
        appBar: AppBar(backgroundColor: Colors.white, surfaceTintColor: Colors.white),
        body: ListView(
          padding: const EdgeInsets.fromLTRB(20, 4, 20, 32),
          children: [
            const Tk2Title('Reminders', subtitle: "What TrustKeyper reminds you about. When something needs you, it shows up as a task in Today's work."),
            const SizedBox(height: 18),
            for (final k in Tk2Reminders.kinds) ...[
              SwitchListTile.adaptive(
                key: ValueKey('reminder-${k.$1}'),
                contentPadding: EdgeInsets.zero,
                value: r.isOn(k.$1),
                onChanged: (on) => store.saveReminders(r.turn(k.$1, on)),
                title: Text(
                  k.$2,
                  style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                ),
                subtitle: Padding(
                  padding: const EdgeInsets.only(top: 4),
                  child: Text(
                    k.$1 == Tk2Reminders.rent || k.$1 == Tk2Reminders.ownerFee
                        ? k.$3.replaceFirst('the due day', 'the ${tk2Ordinal(r.lateDay)}')
                        : k.$1 == Tk2Reminders.renewal
                        ? k.$3.replaceFirst('before', '${r.renewDays} days before')
                        : k.$3,
                    style: _muted,
                  ),
                ),
              ),
              const Divider(height: 18, color: AppColors.border),
            ],
            const SizedBox(height: 10),
            const Text('Rent is late after', style: _h2),
            const SizedBox(height: 4),
            const Text('Rent and fees not marked paid by this day of the month become a task.', style: _muted),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final d in Tk2Reminders.lateDays)
                  ChoiceChip(
                    label: Text(tk2Ordinal(d)),
                    selected: r.lateDay == d,
                    onSelected: (_) => store.saveReminders(r.copyWith(lateDay: d)),
                  ),
              ],
            ),
            const SizedBox(height: 22),
            const Text('Remind me about renewal', style: _h2),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final d in Tk2Reminders.renewChoices)
                  ChoiceChip(
                    label: Text('$d days before'),
                    selected: r.renewDays == d,
                    onSelected: (_) => store.saveReminders(r.copyWith(renewDays: d)),
                  ),
              ],
            ),
          ],
        ),
      );
    },
  );
}

// -------------------------------------------------------------- my properties

/// "My Properties" in the Properties tab: houses the owner signed us to manage.
/// The tab's own "Add house" button at the top is the only way to add one here.
class Tk2MyProperties extends StatelessWidget {
  const Tk2MyProperties({required this.store, super.key});
  final Tk2Store store;

  @override
  Widget build(BuildContext context) => store.managed.isEmpty
      ? const _NoManagedHouses()
      : Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [for (final m in store.managed) Tk2ManagedCard(store: store, house: m)],
        );
}

/// Nothing managed yet: what this page is for, in pictures more than words.
class _NoManagedHouses extends StatelessWidget {
  const _NoManagedHouses();

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.fromLTRB(20, 28, 20, 20),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(20),
      border: Border.all(color: AppColors.border),
      boxShadow: _cardShadow,
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Center(
          child: Container(
            width: 72,
            height: 72,
            decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(22)),
            child: const Icon(Icons.home_work_outlined, size: 36, color: AppColors.primaryDark),
          ),
        ),
        const SizedBox(height: 16),
        const Text('No managed houses yet', textAlign: TextAlign.center, style: _h2),
        const SizedBox(height: 6),
        const Text('Add a house when its owner signs you to manage it.', textAlign: TextAlign.center, style: _muted),
        const SizedBox(height: 20),
        const Divider(height: 1, color: AppColors.border),
        const SizedBox(height: 18),
        for (final (i, (icon, text)) in const [
          (Icons.currency_rupee, 'See who has paid rent'),
          (Icons.build_outlined, 'Keep track of repairs'),
          (Icons.autorenew, 'Know when to renew'),
        ].indexed) ...[
          if (i > 0) const SizedBox(height: 12),
          Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(12)),
                child: Icon(icon, size: 20, color: AppColors.primaryDark),
              ),
              const SizedBox(width: 12),
              Expanded(child: Text(text, style: _body)),
            ],
          ),
        ],
      ],
    ),
  );
}

/// A managed house in the list: who lives there, this month's rent with a
/// one-tap "Mark paid", open repairs and renewal.
class Tk2ManagedCard extends StatelessWidget {
  const Tk2ManagedCard({required this.store, required this.house, super.key});
  final Tk2Store store;
  final Tk2Managed house;

  @override
  Widget build(BuildContext context) {
    final m = house;
    final now = DateTime.now();
    final month = tk2MonthKey(now);
    final rentPaid = m.paidFor(month, Tk2Paid.rent);
    final lateRent = store.reminders.isOn(Tk2Reminders.rent) ? m.overdue(Tk2Paid.rent, now, store.reminders.lateDay) : const <String>[];
    final repairs = m.openRepairs.length;
    final days = m.daysToEnd(now);
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      // White behind the shadow, or the shadow shows through and the card looks grey.
      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(20), boxShadow: _cardShadow),
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(20),
        child: InkWell(
          key: ValueKey('managed-${m.id}'),
          borderRadius: BorderRadius.circular(20),
          onTap: () => openTk2Managed(context, store, m.id),
          child: Container(
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: AppColors.border),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(12)),
                      child: const Icon(Icons.home_work_outlined, color: AppColors.primaryDark),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            m.title.isEmpty ? 'Managed house' : m.title,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w700, color: AppColors.heading),
                          ),
                          const SizedBox(height: 2),
                          Text(m.hasTenant ? 'Tenant: ${m.tenantLabel}' : 'No tenant yet', maxLines: 1, overflow: TextOverflow.ellipsis, style: _muted),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    if (m.hasTenant && m.rent > 0)
                      rentPaid != null
                          ? Tk2Pill('${tk2MonthName(month, short: true)} rent paid', kind: 'ok', icon: Icons.check)
                          : lateRent.isNotEmpty
                          ? Tk2Pill(lateRent.length == 1 ? 'Rent late' : 'Rent late · ${lateRent.length} months', kind: 'need')
                          : Tk2Pill('${tk2MonthName(month, short: true)} rent due', kind: 'wait'),
                    if (repairs > 0) Tk2Pill(repairs == 1 ? '1 repair open' : '$repairs repairs open', kind: 'need', icon: Icons.build_outlined),
                    if (days != null && days <= store.reminders.renewDays)
                      Tk2Pill(days < 0 ? 'Agreement ended' : 'Renew in $days days', kind: 'wait', icon: Icons.autorenew),
                  ],
                ),
                if (m.hasTenant && m.rent > 0 && rentPaid == null) ...[
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton.icon(
                      key: ValueKey('mark-rent-${m.id}'),
                      onPressed: () => showTk2MarkPaid(context, store, m.id, lateRent.isNotEmpty ? lateRent.first : month, Tk2Paid.rent),
                      icon: const Icon(Icons.check_circle_outline, size: 18),
                      label: Text('Mark ${tk2MonthName(lateRent.isNotEmpty ? lateRent.first : month)} rent paid · ${Tk2Store.money(m.rent)}'),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

// ------------------------------------------------------------- the house page

/// One managed house: people, this month's money, agreement, repairs and
/// the management work log.
class Tk2ManagedPage extends StatefulWidget {
  const Tk2ManagedPage({required this.store, required this.id, super.key});
  final Tk2Store store;
  final String id;

  @override
  State<Tk2ManagedPage> createState() => _Tk2ManagedPageState();
}

class _Tk2ManagedPageState extends State<Tk2ManagedPage> {
  bool allWork = false;
  bool allMonths = false;
  bool closedRepairs = false;

  Tk2Store get store => widget.store;

  @override
  void initState() {
    super.initState();
    // Just added: ask which reminders this house wants (the second question).
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final m = store.managedHouse(widget.id);
      if (mounted && m != null && !m.remindersAsked) showTk2HouseRemindersSheet(context, store, m.id);
    });
  }

  Future<void> _menu(Tk2Managed m, String v) async {
    if (v == 'edit') return openTk2ManagedForm(context, store, id: m.id);
    final ok = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: const Text('Stop managing this house?'),
        content: const Text('Its rent, repairs and work log are removed from My Properties.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Keep')),
          TextButton(
            onPressed: () => Navigator.pop(d, true),
            style: TextButton.styleFrom(foregroundColor: AppColors.error),
            child: const Text('Stop managing'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    await store.removeManaged(m.id);
    if (mounted) Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final m = store.managedHouse(widget.id);
      if (m == null) {
        return Scaffold(
          appBar: AppBar(),
          body: const Center(child: Text('This house is not in My Properties any more.')),
        );
      }
      final now = DateTime.now();
      return Scaffold(
        backgroundColor: AppColors.surfaceMuted,
        appBar: AppBar(
          backgroundColor: AppColors.surfaceMuted,
          surfaceTintColor: Colors.transparent,
          actions: [
            PopupMenuButton<String>(
              icon: const Icon(Icons.more_horiz, color: AppColors.heading),
              onSelected: (v) => _menu(m, v),
              itemBuilder: (_) => const [
                PopupMenuItem(value: 'edit', child: Text('Edit details')),
                PopupMenuItem(
                  value: 'stop',
                  child: Text('Stop managing', style: TextStyle(color: AppColors.error)),
                ),
              ],
            ),
          ],
        ),
        body: ListView(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 32),
          children: [
            Text(
              m.title.isEmpty ? 'Managed house' : m.title,
              style: const TextStyle(fontSize: 26, height: 32 / 26, fontWeight: FontWeight.w700, color: AppColors.heading),
            ),
            if (m.address.isNotEmpty) ...[const SizedBox(height: 4), Text(m.address, style: _muted)],
            const SizedBox(height: 8),
            const Align(
              alignment: Alignment.centerLeft,
              child: Tk2Pill('Managed by you', kind: 'info', icon: Icons.verified_outlined),
            ),
            const SizedBox(height: 18),
            _people(m),
            const SizedBox(height: 24),
            _thisMonth(m, now),
            const SizedBox(height: 24),
            _agreement(m, now),
            const SizedBox(height: 24),
            _repairs(m),
            const SizedBox(height: 24),
            Tk2HousePlanCards(store: store, house: m),
            const SizedBox(height: 24),
            _work(m),
            const SizedBox(height: 24),
            Tk2ConfidentialPanel(
              children: [
                _privateRow(Icons.person_outline, 'Owner', m.ownerName.isEmpty ? 'Not added' : m.ownerName),
                _privateRow(Icons.call_outlined, 'Owner phone', m.ownerPhone.isEmpty ? 'Not added' : m.ownerPhone),
                _privateRow(Icons.payments_outlined, 'Your fee', m.feeText),
                _privateRow(Icons.swap_horiz, 'Rent', m.collectsRent ? 'You collect it and send it to the owner' : 'Tenant pays the owner directly'),
                if (m.signedOn.isNotEmpty) _privateRow(Icons.draw_outlined, 'Owner signed on', tk2LongDay(tk2ParseDay(m.signedOn)!)),
              ],
            ),
          ],
        ),
      );
    },
  );

  Widget _privateRow(IconData icon, String label, String value) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 20, color: AppColors.success),
        const SizedBox(width: 10),
        SizedBox(
          width: 118,
          child: Text(label, style: const TextStyle(fontSize: 14.5, color: AppColors.body)),
        ),
        Expanded(
          child: Text(
            value,
            style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppColors.heading),
          ),
        ),
      ],
    ),
  );

  Widget _box(List<Widget> children) => Container(
    padding: const EdgeInsets.fromLTRB(16, 6, 16, 6),
    decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(18), boxShadow: _cardShadow),
    child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children),
  );

  Widget _person(String role, String name, String phone) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 10),
    child: Row(
      children: [
        CircleAvatar(
          radius: 20,
          backgroundColor: AppColors.primarySoft,
          child: Text(
            tk2Initials(name.isEmpty ? role : name),
            style: const TextStyle(fontWeight: FontWeight.w700, color: AppColors.primaryDark),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(role, style: const TextStyle(fontSize: 13, color: AppColors.muted)),
              Text(
                name.isEmpty ? (phone.isEmpty ? 'Not added' : phone) : name,
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
              ),
            ],
          ),
        ),
        if (phone.isNotEmpty) ...[
          IconButton(
            tooltip: 'Call',
            onPressed: () => tk2Call(phone),
            icon: const Icon(Icons.call_outlined, color: AppColors.primary),
          ),
          IconButton(tooltip: 'WhatsApp', onPressed: () => tk2WhatsApp(phone), icon: tk2WhatsAppLogo(size: 22)),
        ],
      ],
    ),
  );

  Widget _people(Tk2Managed m) =>
      _box([_person('Tenant', m.tenantName, m.tenantPhone), const Divider(height: 1, color: AppColors.border), _person('Owner', m.ownerName, m.ownerPhone)]);

  Widget _moneyRow(Tk2Managed m, String month, String kind, String label, int amount) {
    final p = m.paidFor(month, kind);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 10),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                ),
                const SizedBox(height: 2),
                Text(
                  p == null
                      ? Tk2Store.money(amount)
                      : '${Tk2Store.money(p.amount)} · ${kind == Tk2Paid.payout ? 'sent' : 'paid'} ${tk2LongDay(DateTime.fromMillisecondsSinceEpoch(p.at))}',
                  style: _muted,
                ),
              ],
            ),
          ),
          if (p == null)
            FilledButton.tonal(
              key: ValueKey('mark-$kind-$month'),
              onPressed: () => showTk2MarkPaid(context, store, m.id, month, kind),
              child: Text(kind == Tk2Paid.payout ? 'Mark sent' : (kind == Tk2Paid.fee ? 'Mark received' : 'Mark paid')),
            )
          else
            InkWell(
              onTap: () => showTk2MarkPaid(context, store, m.id, month, kind),
              child: const Tk2Pill('Done', kind: 'ok', icon: Icons.check),
            ),
        ],
      ),
    );
  }

  Widget _thisMonth(Tk2Managed m, DateTime now) {
    final month = tk2MonthKey(now);
    final rows = <Widget>[];
    void add(Widget w) {
      if (rows.isNotEmpty) rows.add(const Divider(height: 1, color: AppColors.border));
      rows.add(w);
    }

    String due(String kind) {
      final late = m.overdue(kind, now, store.reminders.lateDay).where((k) => k != month).toList();
      return late.isEmpty ? '' : ' · ${late.length} earlier unpaid';
    }

    if (m.hasTenant && m.rent > 0) add(_moneyRow(m, month, Tk2Paid.rent, 'Rent from ${m.tenantLabel}${due(Tk2Paid.rent)}', m.rent));
    if (m.fee > 0) add(_moneyRow(m, month, Tk2Paid.fee, 'Your fee from ${m.ownerLabel}${due(Tk2Paid.fee)}', m.fee));
    if (m.collectsRent && m.rent > 0) add(_moneyRow(m, month, Tk2Paid.payout, 'Rent to send to ${m.ownerLabel}', m.payoutAmount));

    final earlier = [
      for (var i = 1; i <= (allMonths ? 12 : 3); i++)
        if (!DateTime(now.year, now.month - i).isBefore(tk2MonthStart(m.firstMonth))) tk2MonthKey(DateTime(now.year, now.month - i)),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('${tk2MonthName(month)} · rent and payments', style: _h2),
        const SizedBox(height: 4),
        Text('Late after the ${tk2Ordinal(store.reminders.lateDay)}: it becomes a task in Today\'s work.', style: _muted),
        const SizedBox(height: 10),
        if (rows.isEmpty)
          _box([
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 12),
              child: Text('Add the tenant and rent (Edit details) to track payments.', style: _body),
            ),
          ])
        else
          _box(rows),
        if (rows.isNotEmpty && earlier.isNotEmpty) ...[
          const SizedBox(height: 14),
          const Text(
            'Earlier months',
            style: TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.heading),
          ),
          const SizedBox(height: 8),
          for (final k in earlier) _monthLine(m, k),
          if (!allMonths)
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(onPressed: () => setState(() => allMonths = true), child: const Text('Show 12 months')),
            ),
        ],
      ],
    );
  }

  Widget _monthLine(Tk2Managed m, String month) {
    Widget chip(String kind, String label) {
      final p = m.paidFor(month, kind);
      return ActionChip(
        avatar: Icon(p == null ? Icons.radio_button_unchecked : Icons.check_circle, size: 18, color: p == null ? AppColors.warning : AppColors.success),
        label: Text(label),
        onPressed: () => showTk2MarkPaid(context, store, m.id, month, kind),
      );
    }

    final y = tk2MonthStart(month).year;
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        children: [
          SizedBox(width: 76, child: Text('${tk2MonthName(month, short: true)} $y', style: _body)),
          Expanded(
            child: Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                if (m.hasTenant && m.rent > 0) chip(Tk2Paid.rent, 'Rent'),
                if (m.fee > 0) chip(Tk2Paid.fee, 'Fee'),
                if (m.collectsRent && m.rent > 0) chip(Tk2Paid.payout, 'To owner'),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _agreement(Tk2Managed m, DateTime now) {
    final start = tk2ParseDay(m.agreementStart);
    final end = m.endDate;
    final days = m.daysToEnd(now);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text('Rent agreement', style: _h2),
        const SizedBox(height: 10),
        _box([
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 12),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        end == null ? 'Dates not added' : '${start == null ? '' : '${tk2LongDay(start)} – '}${tk2LongDay(end)}',
                        style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        days == null
                            ? 'Add the dates to get a renewal reminder.'
                            : days < 0
                            ? 'Ended ${-days} days ago'
                            : days == 0
                            ? 'Ends today'
                            : '$days days left · rent ${Tk2Store.money(m.rent)}',
                        style: TextStyle(fontSize: 14.5, color: days != null && days <= store.reminders.renewDays ? AppColors.warning : AppColors.muted),
                      ),
                    ],
                  ),
                ),
                if (end == null)
                  TextButton(
                    onPressed: () => openTk2ManagedForm(context, store, id: m.id),
                    child: const Text('Add dates'),
                  )
                else
                  FilledButton.tonal(key: const ValueKey('renew'), onPressed: () => showTk2Renew(context, store, m.id), child: const Text('Renew')),
              ],
            ),
          ),
        ]),
      ],
    );
  }

  Widget _repairs(Tk2Managed m) {
    final open = m.openRepairs;
    final done = [
      for (final r in m.repairs)
        if (!r.open) r,
    ]..sort((a, b) => b.updatedAt.compareTo(a.updatedAt));
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(child: Text(open.isEmpty ? 'Repairs and maintenance' : 'Repairs and maintenance · ${open.length} open', style: _h2)),
            TextButton.icon(
              key: const ValueKey('repair-add'),
              onPressed: () => showTk2RepairForm(context, store, m.id),
              icon: const Icon(Icons.add, size: 20),
              label: const Text('Add'),
            ),
          ],
        ),
        const SizedBox(height: 6),
        if (open.isEmpty && done.isEmpty) const Text('No requests yet. Add one when the tenant or owner reports something.', style: _muted),
        for (final r in open) _repairRow(m, r),
        if (done.isNotEmpty)
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(
              onPressed: () => setState(() => closedRepairs = !closedRepairs),
              child: Text(closedRepairs ? 'Hide closed' : 'Closed · ${done.length}'),
            ),
          ),
        if (closedRepairs)
          for (final r in done) _repairRow(m, r),
      ],
    );
  }

  Widget _repairRow(Tk2Managed m, Tk2Repair r) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        key: ValueKey('repair-${r.id}'),
        borderRadius: BorderRadius.circular(16),
        onTap: () => _push(context, Tk2RepairPage(store: store, managedId: m.id, repairId: r.id)),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              const Icon(Icons.build_outlined, color: AppColors.primaryDark),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      r.title,
                      style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                    ),
                    const SizedBox(height: 4),
                    Text('${r.category} · from ${r.raisedBy.toLowerCase() == 'me' ? 'you' : r.raisedBy.toLowerCase()}', style: _muted),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 140),
                child: Tk2Pill(r.statusLabel, kind: r.pill),
              ),
            ],
          ),
        ),
      ),
    ),
  );

  Widget _work(Tk2Managed m) {
    final items = [...m.work]..sort((a, b) => b.at.compareTo(a.at));
    final shown = allWork ? items : items.take(5).toList();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            const Expanded(child: Text('Management work', style: _h2)),
            TextButton.icon(
              key: const ValueKey('work-add'),
              onPressed: () => showTk2AddWork(context, store, m.id),
              icon: const Icon(Icons.add, size: 20),
              label: const Text('Add'),
            ),
          ],
        ),
        Text('Check-ups, owner updates, documents, keys. Last check-up: ${tk2LongDay(DateTime.fromMillisecondsSinceEpoch(m.lastCheckup))}.', style: _muted),
        const SizedBox(height: 10),
        if (items.isNotEmpty)
          _box([
            for (var i = 0; i < shown.length; i++) ...[
              if (i > 0) const Divider(height: 1, color: AppColors.border),
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 10),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SizedBox(
                      width: 70,
                      child: Text(tk2Day(DateTime.fromMillisecondsSinceEpoch(shown[i].at)), style: const TextStyle(fontSize: 13.5, color: AppColors.muted)),
                    ),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            Tk2Work.label(shown[i].kind),
                            style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                          ),
                          if (shown[i].text.isNotEmpty) Text(shown[i].text, style: _body),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ]),
        if (items.length > 5)
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(onPressed: () => setState(() => allWork = !allWork), child: Text(allWork ? 'Show less' : 'Show all ${items.length}')),
          ),
      ],
    );
  }
}

// ------------------------------------------------------------------ sheets

Widget _sheet(BuildContext context, String title, List<Widget> children) => Padding(
  padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
  child: SafeArea(
    child: SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            title,
            style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w700, color: AppColors.heading),
          ),
          const SizedBox(height: 14),
          ...children,
        ],
      ),
    ),
  ),
);

Future<T?> _openSheet<T>(BuildContext context, Widget Function(BuildContext) builder) =>
    showModalBottomSheet<T>(context: context, isScrollControlled: true, showDragHandle: true, backgroundColor: Colors.white, builder: builder);

int _amount(TextEditingController c) => int.tryParse(c.text.replaceAll(RegExp(r'\D'), '')) ?? 0;

Widget _moneyField(TextEditingController c, String label, {Key? key, bool autofocus = false}) => TextField(
  key: key,
  controller: c,
  autofocus: autofocus,
  keyboardType: TextInputType.number,
  inputFormatters: [FilteringTextInputFormatter.digitsOnly],
  decoration: InputDecoration(labelText: label, prefixText: '₹ '),
);

/// Mark rent, fee or the owner's payout paid for [month] (or undo it).
Future<void> showTk2MarkPaid(BuildContext context, Tk2Store store, String managedId, String month, String kind) {
  final m = store.managedHouse(managedId);
  if (m == null) return Future.value();
  final done = m.paidFor(month, kind);
  final what = switch (kind) {
    Tk2Paid.fee => 'Your fee',
    Tk2Paid.payout => 'Rent to owner',
    _ => 'Rent',
  };
  final title = '$what · ${tk2MonthName(month)} ${tk2MonthStart(month).year}';
  if (done != null) {
    return _openSheet<void>(
      context,
      (sheet) => _sheet(sheet, title, [
        Text(
          '${Tk2Store.money(done.amount)} ${kind == Tk2Paid.payout ? 'sent' : 'paid'} on ${tk2LongDay(DateTime.fromMillisecondsSinceEpoch(done.at))}${done.note.isEmpty ? '' : ' · ${done.note}'}',
          style: _body,
        ),
        const SizedBox(height: 16),
        OutlinedButton(
          key: const ValueKey('unmark'),
          onPressed: () async {
            await store.saveManaged(m.unmarkPaid(month, kind));
            if (sheet.mounted) Navigator.of(sheet).pop();
          },
          style: OutlinedButton.styleFrom(foregroundColor: AppColors.error),
          child: Text(kind == Tk2Paid.payout ? 'Mark as not sent' : 'Mark as not paid'),
        ),
      ]),
    );
  }
  final amount = TextEditingController(
    text:
        '${switch (kind) {
          Tk2Paid.fee => m.fee,
          Tk2Paid.payout => m.payoutAmount,
          _ => m.rent,
        }}',
  );
  final note = TextEditingController();
  var on = DateTime.now();
  return _openSheet<void>(
    context,
    (sheet) => StatefulBuilder(
      builder: (sheet, setSheet) => _sheet(sheet, title, [
        _moneyField(amount, 'Amount', key: const ValueKey('paid-amount')),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: () async {
            final now = DateTime.now();
            final d = await showDatePicker(context: sheet, initialDate: on, firstDate: DateTime(now.year - 2), lastDate: now);
            if (d != null) setSheet(() => on = d);
          },
          icon: const Icon(Icons.event_outlined),
          label: Text('${kind == Tk2Paid.payout ? 'Sent' : 'Paid'} on ${tk2LongDay(on)}'),
        ),
        const SizedBox(height: 12),
        TextField(
          controller: note,
          decoration: const InputDecoration(labelText: 'Note (UPI ref, cash…)'),
        ),
        const SizedBox(height: 18),
        FilledButton(
          key: const ValueKey('paid-save'),
          onPressed: () async {
            await store.saveManaged(m.markPaid(month, kind, amount: _amount(amount), at: on, note: note.text.trim()));
            if (sheet.mounted) Navigator.of(sheet).pop();
          },
          child: Text(kind == Tk2Paid.payout ? 'Mark sent' : (kind == Tk2Paid.fee ? 'Mark received' : 'Mark paid')),
        ),
      ]),
    ),
  );
}

/// Renew: a new 11-month agreement starting the day after the old one ends.
Future<void> showTk2Renew(BuildContext context, Tk2Store store, String managedId) {
  final m = store.managedHouse(managedId);
  if (m == null) return Future.value();
  var start = m.endDate?.add(const Duration(days: 1)) ?? DateTime.now();
  final rent = TextEditingController(text: '${m.rent}');
  return _openSheet<void>(
    context,
    (sheet) => StatefulBuilder(
      builder: (sheet, setSheet) {
        final end = tk2AgreementEnd(start);
        return _sheet(sheet, 'Renew the agreement', [
          const Text('A new 11-month agreement. Longer ones need registration, which the app does not do yet.', style: _muted),
          const SizedBox(height: 14),
          OutlinedButton.icon(
            onPressed: () async {
              final d = await showDatePicker(context: sheet, initialDate: start, firstDate: DateTime(start.year - 1), lastDate: DateTime(start.year + 2));
              if (d != null) setSheet(() => start = d);
            },
            icon: const Icon(Icons.event_outlined),
            label: Text('Starts ${tk2LongDay(start)}'),
          ),
          const SizedBox(height: 6),
          Text('Ends ${tk2LongDay(end)}', style: _muted),
          const SizedBox(height: 14),
          _moneyField(rent, 'New monthly rent', key: const ValueKey('renew-rent')),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            children: [
              for (final p in [0, 5, 10])
                ActionChip(label: Text(p == 0 ? 'Same rent' : '+$p%'), onPressed: () => setSheet(() => rent.text = '${(m.rent * (100 + p) / 100).round()}')),
            ],
          ),
          const SizedBox(height: 18),
          FilledButton(
            key: const ValueKey('renew-save'),
            onPressed: () async {
              await store.saveManaged(m.renew(start, _amount(rent), DateTime.now()));
              if (sheet.mounted) Navigator.of(sheet).pop();
            },
            child: const Text('Save renewal'),
          ),
        ]);
      },
    ),
  );
}

/// Write down a piece of management work.
Future<void> showTk2AddWork(BuildContext context, Tk2Store store, String managedId) {
  var kind = 'checkup';
  final text = TextEditingController();
  return _openSheet<void>(
    context,
    (sheet) => StatefulBuilder(
      builder: (sheet, setSheet) => _sheet(sheet, 'Add management work', [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [for (final k in Tk2Work.kinds) ChoiceChip(label: Text(k.$2), selected: kind == k.$1, onSelected: (_) => setSheet(() => kind = k.$1))],
        ),
        const SizedBox(height: 14),
        TextField(
          key: const ValueKey('work-text'),
          controller: text,
          minLines: 2,
          maxLines: 5,
          textCapitalization: TextCapitalization.sentences,
          decoration: const InputDecoration(labelText: 'What was done'),
        ),
        const SizedBox(height: 18),
        FilledButton(
          key: const ValueKey('work-save'),
          onPressed: () async {
            final m = store.managedHouse(managedId);
            if (m != null) await store.saveManaged(m.addWork(Tk2Work(at: DateTime.now().millisecondsSinceEpoch, kind: kind, text: text.text.trim())));
            if (sheet.mounted) Navigator.of(sheet).pop();
          },
          child: const Text('Save'),
        ),
      ]),
    ),
  );
}

/// New repair or maintenance request.
Future<void> showTk2RepairForm(BuildContext context, Tk2Store store, String managedId) {
  final title = TextEditingController();
  final note = TextEditingController();
  var category = 'Plumbing';
  var by = 'Tenant';
  String? error;
  return _openSheet<void>(
    context,
    (sheet) => StatefulBuilder(
      builder: (sheet, setSheet) => _sheet(sheet, 'New repair request', [
        TextField(
          key: const ValueKey('repair-title'),
          controller: title,
          autofocus: true,
          textCapitalization: TextCapitalization.sentences,
          onChanged: (_) => setSheet(() => error = null),
          decoration: InputDecoration(labelText: 'What needs fixing?', errorText: error),
        ),
        const SizedBox(height: 14),
        const Text(
          'Kind of work',
          style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppColors.heading),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final c in Tk2Repair.categories) ChoiceChip(label: Text(c), selected: category == c, onSelected: (_) => setSheet(() => category = c)),
          ],
        ),
        const SizedBox(height: 14),
        const Text(
          'Who reported it?',
          style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppColors.heading),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          children: [
            for (final r in Tk2Repair.raisers)
              ChoiceChip(label: Text(r == 'Me' ? 'I found it' : r), selected: by == r, onSelected: (_) => setSheet(() => by = r)),
          ],
        ),
        const SizedBox(height: 14),
        TextField(
          controller: note,
          minLines: 1,
          maxLines: 4,
          textCapitalization: TextCapitalization.sentences,
          decoration: const InputDecoration(labelText: 'Details (optional)'),
        ),
        const SizedBox(height: 18),
        FilledButton(
          key: const ValueKey('repair-save'),
          onPressed: () async {
            if (title.text.trim().length < 3) return setSheet(() => error = 'Say what needs fixing');
            final m = store.managedHouse(managedId);
            if (m == null) return;
            final now = DateTime.now();
            final ms = now.millisecondsSinceEpoch;
            final r = Tk2Repair(
              id: 'r${now.microsecondsSinceEpoch.toRadixString(36)}',
              title: title.text.trim(),
              category: category,
              raisedBy: by,
              note: note.text.trim(),
              createdAt: ms,
              updatedAt: ms,
              log: [(at: ms, text: by == 'Me' ? 'You added this request.' : '$by reported it.')],
            );
            await store.saveManaged(m.putRepair(r));
            if (sheet.mounted) Navigator.of(sheet).pop();
          },
          child: const Text('Add request'),
        ),
      ]),
    ),
  );
}

// ------------------------------------------------------------- repair page

/// One repair: its steps, the next thing to do, and what happened.
class Tk2RepairPage extends StatelessWidget {
  const Tk2RepairPage({required this.store, required this.managedId, required this.repairId, super.key});
  final Tk2Store store;
  final String managedId;
  final String repairId;

  static const _steps = [
    (Tk2Repair.newRequest, 'Request'),
    (Tk2Repair.waitingOwner, 'Owner OK'),
    (Tk2Repair.scheduled, 'Work booked'),
    (Tk2Repair.fixed, 'Fixed'),
    (Tk2Repair.closed, 'Closed'),
  ];

  int _stepIndex(String status) => switch (status) {
    Tk2Repair.waitingOwner => 1,
    Tk2Repair.approved => 1,
    Tk2Repair.scheduled => 2,
    Tk2Repair.fixed => 3,
    Tk2Repair.closed => 4,
    _ => 0,
  };

  Future<void> _save(Tk2Managed m, Tk2Repair r) => store.saveManaged(m.putRepair(r));

  Future<int?> _askAmount(BuildContext context, String title, String label, int start) async {
    final c = TextEditingController(text: start > 0 ? '$start' : '');
    return _openSheet<int>(
      context,
      (sheet) => _sheet(sheet, title, [
        _moneyField(c, label, key: const ValueKey('repair-amount'), autofocus: true),
        const SizedBox(height: 18),
        FilledButton(key: const ValueKey('repair-amount-save'), onPressed: () => Navigator.of(sheet).pop(_amount(c)), child: const Text('Save')),
      ]),
    );
  }

  Future<String?> _askPayer(BuildContext context) => _openSheet<String>(
    context,
    (sheet) => _sheet(sheet, 'Who pays the bill?', [
      for (final p in Tk2Repair.payers)
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: OutlinedButton(onPressed: () => Navigator.of(sheet).pop(p), child: Text(p == 'From rent' ? 'Taken from the rent' : p)),
        ),
    ]),
  );

  List<Widget> _actions(BuildContext context, Tk2Managed m, Tk2Repair r) {
    final now = DateTime.now();
    Widget primary(String label, Future<void> Function() go, {Key? key}) => FilledButton(key: key, onPressed: go, child: Text(label));
    Widget secondary(String label, Future<void> Function() go, {Key? key}) => OutlinedButton(key: key, onPressed: go, child: Text(label));
    return switch (r.status) {
      Tk2Repair.newRequest => [
        primary('Send quote to owner', () async {
          final q = await _askAmount(context, 'Quote for the owner', 'Quote amount', r.quote);
          if (q == null) return;
          await _save(m, r.step(Tk2Repair.waitingOwner, 'Quote ${Tk2Store.money(q)} sent to the owner.', now, quote: q));
        }, key: const ValueKey('repair-quote')),
        secondary('Small job, no approval needed', () => _save(m, r.step(Tk2Repair.approved, 'Small job: going ahead without owner approval.', now))),
      ],
      Tk2Repair.waitingOwner => [
        primary(
          'Owner approved',
          () => _save(m, r.step(Tk2Repair.approved, 'Owner approved the ${Tk2Store.money(r.quote)} quote.', now)),
          key: const ValueKey('repair-approve'),
        ),
        if (m.ownerPhone.isNotEmpty) secondary('Call owner', () => tk2Call(m.ownerPhone)),
        secondary('Owner said no', () => _save(m, r.step(Tk2Repair.closed, 'Owner did not approve. Closed.', now))),
      ],
      Tk2Repair.approved => [
        primary('Set the work time', () async {
          final d = await showDatePicker(context: context, initialDate: now, firstDate: DateTime(now.year - 1), lastDate: DateTime(now.year + 1));
          if (d == null || !context.mounted) return;
          final t = await showTimePicker(context: context, initialTime: const TimeOfDay(hour: 11, minute: 0));
          final at = DateTime(d.year, d.month, d.day, t?.hour ?? 11, t?.minute ?? 0);
          await _save(m, r.step(Tk2Repair.scheduled, 'Work booked for ${tk2LongDay(at)}, ${tk2Time(at)}.', now, scheduledAt: at.millisecondsSinceEpoch));
        }, key: const ValueKey('repair-schedule')),
      ],
      Tk2Repair.scheduled => [
        primary('Mark fixed and add the bill', () async {
          final bill = await _askAmount(context, 'Final bill', 'Bill amount', r.quote);
          if (bill == null || !context.mounted) return;
          final payer = await _askPayer(context) ?? 'Owner';
          await _save(m, r.step(Tk2Repair.fixed, 'Fixed. Bill ${Tk2Store.money(bill)}, paid by ${payer.toLowerCase()}.', now, bill: bill, paidBy: payer));
        }, key: const ValueKey('repair-fixed')),
      ],
      Tk2Repair.fixed => [
        primary(
          'Tenant says it works · Close',
          () => _save(m, r.step(Tk2Repair.closed, 'Tenant confirmed it works. Closed.', now)),
          key: const ValueKey('repair-close'),
        ),
        if (m.tenantPhone.isNotEmpty) secondary('Call tenant', () => tk2Call(m.tenantPhone)),
        secondary('Still not working', () => _save(m, r.step(Tk2Repair.approved, 'Tenant says it still does not work. Book the worker again.', now))),
      ],
      _ => [secondary('Open it again', () => _save(m, r.step(Tk2Repair.newRequest, 'Opened again.', now)))],
    };
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final m = store.managedHouse(managedId);
      final r = m?.repairs.where((x) => x.id == repairId).firstOrNull;
      if (m == null || r == null) {
        return Scaffold(
          appBar: AppBar(),
          body: const Center(child: Text('This request was removed.')),
        );
      }
      final at = _stepIndex(r.status);
      return Scaffold(
        backgroundColor: Colors.white,
        appBar: AppBar(
          backgroundColor: Colors.white,
          surfaceTintColor: Colors.white,
          actions: [
            IconButton(
              tooltip: 'Delete request',
              onPressed: () async {
                await store.saveManaged(
                  m.copyWith(
                    repairs: [
                      for (final x in m.repairs)
                        if (x.id != r.id) x,
                    ],
                  ),
                );
                if (context.mounted) Navigator.of(context).pop();
              },
              icon: const Icon(Icons.delete_outline, color: AppColors.error),
            ),
          ],
        ),
        body: ListView(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 32),
          children: [
            Text(
              r.title,
              style: const TextStyle(fontSize: 24, height: 30 / 24, fontWeight: FontWeight.w700, color: AppColors.heading),
            ),
            const SizedBox(height: 6),
            Text('${m.title} · ${r.category}', style: _muted),
            const SizedBox(height: 10),
            Align(
              alignment: Alignment.centerLeft,
              child: Tk2Pill(r.statusLabel, kind: r.pill),
            ),
            if (r.note.isNotEmpty) ...[const SizedBox(height: 12), Text(r.note, style: _body)],
            const SizedBox(height: 20),
            Row(
              children: [
                for (var i = 0; i < _steps.length; i++)
                  Expanded(
                    child: Column(
                      children: [
                        Icon(
                          i < at || r.status == Tk2Repair.closed
                              ? Icons.check_circle
                              : i == at
                              ? Icons.radio_button_checked
                              : Icons.radio_button_unchecked,
                          color: i <= at ? AppColors.primary : AppColors.border,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          _steps[i].$2,
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 12, color: i <= at ? AppColors.heading : AppColors.muted),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 20),
            if (r.open) ...[
              Text(
                'Next: ${r.nextStep}',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
              ),
              const SizedBox(height: 12),
            ],
            for (final a in _actions(context, m, r)) Padding(padding: const EdgeInsets.only(bottom: 8), child: a),
            if (r.quote > 0 || r.bill > 0) ...[
              const SizedBox(height: 12),
              if (r.quote > 0) Text('Quote: ${Tk2Store.money(r.quote)}', style: _body),
              if (r.bill > 0) Text('Bill: ${Tk2Store.money(r.bill)} · paid by ${r.paidBy.toLowerCase()}', style: _body),
            ],
            const SizedBox(height: 20),
            const Text('What happened', style: _h2),
            const SizedBox(height: 8),
            for (final l in r.log.reversed)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SizedBox(
                      width: 70,
                      child: Text(tk2Day(DateTime.fromMillisecondsSinceEpoch(l.at)), style: const TextStyle(fontSize: 13.5, color: AppColors.muted)),
                    ),
                    Expanded(child: Text(l.text, style: _body)),
                  ],
                ),
              ),
          ],
        ),
      );
    },
  );
}

// ------------------------------------------------------------- add / edit

/// Add or edit a managed house. A new one can start from one of the
/// broker's properties (owner, rent and the tenant who moved in come along).
class Tk2ManagedForm extends StatefulWidget {
  const Tk2ManagedForm({required this.store, this.id, this.listingId = '', super.key});
  final Tk2Store store;
  final String? id;
  final String listingId;

  @override
  State<Tk2ManagedForm> createState() => _Tk2ManagedFormState();
}

class _Tk2ManagedFormState extends State<Tk2ManagedForm> {
  Tk2Store get store => widget.store;
  late final Tk2Managed? editing = widget.id == null ? null : store.managedHouse(widget.id!);

  final title = TextEditingController();
  final address = TextEditingController();
  final tenantName = TextEditingController();
  final tenantPhone = TextEditingController();
  final ownerName = TextEditingController();
  final ownerPhone = TextEditingController();
  final rent = TextEditingController();
  final feeValue = TextEditingController();
  String listingId = '';
  int rentDay = 1;
  String feeKind = 'percent';
  bool collectsRent = false;
  DateTime? start;
  DateTime? end;
  DateTime signedOn = DateTime.now();
  String? titleError;
  bool saving = false;

  @override
  void initState() {
    super.initState();
    final m = editing;
    if (m != null) {
      listingId = m.listingId;
      title.text = m.title;
      address.text = m.address;
      tenantName.text = m.tenantName;
      tenantPhone.text = m.tenantPhone;
      ownerName.text = m.ownerName;
      ownerPhone.text = m.ownerPhone;
      rent.text = m.rent > 0 ? '${m.rent}' : '';
      rentDay = m.rentDay;
      feeKind = m.feeKind;
      feeValue.text = m.feeValue > 0 ? '${m.feeValue}' : '';
      collectsRent = m.collectsRent;
      start = tk2ParseDay(m.agreementStart);
      end = tk2ParseDay(m.agreementEnd);
      signedOn = tk2ParseDay(m.signedOn) ?? DateTime.fromMillisecondsSinceEpoch(m.createdAt);
    } else if (widget.listingId.isNotEmpty) {
      _fromListing(widget.listingId);
    }
  }

  @override
  void dispose() {
    for (final c in [title, address, tenantName, tenantPhone, ownerName, ownerPhone, rent, feeValue]) {
      c.dispose();
    }
    super.dispose();
  }

  /// Fills the form from one of the broker's properties and its latest deal.
  void _fromListing(String id) {
    final l = store.listing(id);
    listingId = id;
    if (l == null || l.sample) return;
    title.text = l.publicTitle.isEmpty ? l.name : l.publicTitle;
    address.text = l.fullAddress;
    ownerName.text = l.ownerName;
    ownerPhone.text = l.ownerPhone;
    if (l.rent > 0) rent.text = '${l.rent}';
    final deal = store.deals.where((d) => d.listingId == id && d.ended == null).firstOrNull;
    if (deal != null) {
      tenantName.text = deal.tenantName;
      tenantPhone.text = deal.tenantPhone;
      if (deal.rent > 0) rent.text = '${deal.rent}';
    }
  }

  Future<void> _pickDate(String which) async {
    final now = DateTime.now();
    final initial = switch (which) {
      'start' => start ?? now,
      'end' => end ?? tk2AgreementEnd(start ?? now),
      _ => signedOn,
    };
    final d = await showDatePicker(context: context, initialDate: initial, firstDate: DateTime(now.year - 3), lastDate: DateTime(now.year + 3));
    if (d == null) return;
    setState(() {
      switch (which) {
        case 'start':
          start = d;
          end = tk2AgreementEnd(d);
        case 'end':
          end = d;
        default:
          signedOn = d;
      }
    });
  }

  Future<void> _save() async {
    setState(() => titleError = title.text.trim().length < 2 ? 'Give the house a name' : null);
    if (titleError != null) return;
    setState(() => saving = true);
    final base = editing ?? const Tk2Managed(id: '', remindersAsked: false);
    final m = base.copyWith(
      listingId: listingId,
      title: title.text.trim(),
      address: address.text.trim(),
      tenantName: tenantName.text.trim(),
      tenantPhone: tenantPhone.text.trim(),
      ownerName: ownerName.text.trim(),
      ownerPhone: ownerPhone.text.trim(),
      rent: _amount(rent),
      rentDay: rentDay,
      feeKind: feeKind,
      feeValue: feeKind == 'none' ? 0 : _amount(feeValue),
      collectsRent: collectsRent,
      agreementStart: start == null ? '' : tk2IsoDay(start!),
      agreementEnd: end == null ? '' : tk2IsoDay(end!),
      signedOn: tk2IsoDay(signedOn),
    );
    final saved = await store.saveManaged(m);
    if (!mounted) return;
    if (editing == null) {
      Navigator.of(context).pushReplacement(
        MaterialPageRoute<void>(
          builder: (_) => Tk2ManagedPage(store: store, id: saved.id),
        ),
      );
    } else {
      Navigator.of(context).pop();
    }
  }

  Widget _field(TextEditingController c, String label, IconData icon, {bool phone = false, bool filled = false, String? error, Key? key}) => TextField(
    key: key,
    controller: c,
    keyboardType: phone ? TextInputType.phone : TextInputType.text,
    textCapitalization: phone ? TextCapitalization.none : TextCapitalization.words,
    onChanged: error == null ? null : (_) => setState(() => titleError = null),
    decoration: InputDecoration(labelText: label, prefixIcon: Icon(icon), errorText: error, filled: filled, fillColor: Colors.white),
  );

  Widget _label(String text) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Text(
      text,
      style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.heading),
    ),
  );

  Widget _date(String label, DateTime? value, String which) => OutlinedButton.icon(
    onPressed: () => _pickDate(which),
    style: OutlinedButton.styleFrom(alignment: Alignment.centerLeft, padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14)),
    icon: const Icon(Icons.event_outlined),
    label: Text(value == null ? label : '$label: ${tk2LongDay(value)}'),
  );

  @override
  Widget build(BuildContext context) {
    final own = [
      for (final l in store.listings)
        if (!l.sample) l,
    ];
    final rentNow = _amount(rent);
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(backgroundColor: Colors.white, surfaceTintColor: Colors.white),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
        children: [
          Tk2Title(
            editing == null ? 'Add a managed house' : 'Edit managed house',
            subtitle: editing == null ? 'The owner signed you as property manager. Rent, repairs and renewals of this house come into the app.' : null,
          ),
          const SizedBox(height: 20),
          if (editing == null && own.isNotEmpty) ...[
            _label('Which property?'),
            DropdownButtonFormField<String>(
              key: const ValueKey('managed-from'),
              initialValue: listingId.isEmpty ? '' : listingId,
              isExpanded: true,
              items: [
                const DropdownMenuItem(value: '', child: Text('Another house (type it in)')),
                for (final l in own)
                  DropdownMenuItem(
                    value: l.id,
                    child: Text(l.publicTitle.isEmpty ? l.name : l.publicTitle, overflow: TextOverflow.ellipsis),
                  ),
              ],
              onChanged: (v) => setState(() {
                if (v == null || v.isEmpty) {
                  listingId = '';
                } else {
                  _fromListing(v);
                }
              }),
            ),
            const SizedBox(height: 16),
          ],
          _field(title, 'House name', Icons.home_outlined, error: titleError, key: const ValueKey('managed-title')),
          const SizedBox(height: 12),
          _field(address, 'Address', Icons.place_outlined),
          const SizedBox(height: 22),
          _label('Tenant'),
          _field(tenantName, 'Tenant name', Icons.person_outline, key: const ValueKey('managed-tenant')),
          const SizedBox(height: 12),
          _field(tenantPhone, 'Tenant phone', Icons.call_outlined, phone: true),
          const SizedBox(height: 12),
          _moneyField(rent, 'Monthly rent', key: const ValueKey('managed-rent')),
          const SizedBox(height: 12),
          DropdownButtonFormField<int>(
            initialValue: rentDay,
            decoration: const InputDecoration(labelText: 'Rent due on', prefixIcon: Icon(Icons.calendar_month_outlined)),
            items: [for (var d = 1; d <= 28; d++) DropdownMenuItem(value: d, child: Text('${tk2Ordinal(d)} of every month'))],
            onChanged: (v) => setState(() => rentDay = v ?? 1),
          ),
          const SizedBox(height: 22),
          _label('Rent agreement'),
          _date('Starts', start, 'start'),
          const SizedBox(height: 8),
          _date('Ends', end, 'end'),
          if (start != null) ...[const SizedBox(height: 4), const Text('11 months from the start. Change it if yours is different.', style: _muted)],
          const SizedBox(height: 22),
          _label('Management'),
          _date('Owner signed us on', signedOn, 'signed'),
          const SizedBox(height: 18),
          Tk2ConfidentialPanel(
            children: [
              _field(ownerName, 'Owner name', Icons.person_outline, filled: true),
              const SizedBox(height: 12),
              _field(ownerPhone, 'Owner phone', Icons.call_outlined, phone: true, filled: true),
              const SizedBox(height: 16),
              _label('Your management fee'),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final k in const [('percent', '% of rent'), ('fixed', 'Fixed a month'), ('none', 'No monthly fee')])
                    ChoiceChip(label: Text(k.$2), selected: feeKind == k.$1, onSelected: (_) => setState(() => feeKind = k.$1)),
                ],
              ),
              if (feeKind != 'none') ...[
                const SizedBox(height: 12),
                TextField(
                  key: const ValueKey('managed-fee'),
                  controller: feeValue,
                  keyboardType: TextInputType.number,
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                  onChanged: (_) => setState(() {}),
                  decoration: InputDecoration(
                    labelText: feeKind == 'percent' ? 'Percent of rent' : 'Fee a month',
                    prefixText: feeKind == 'percent' ? null : '₹ ',
                    suffixText: feeKind == 'percent' ? '%' : null,
                    helperText: feeKind == 'percent' && rentNow > 0 && _amount(feeValue) > 0
                        ? '${Tk2Store.money((rentNow * _amount(feeValue) / 100).round())} a month'
                        : null,
                    filled: true,
                    fillColor: Colors.white,
                  ),
                ),
              ],
              const SizedBox(height: 8),
              SwitchListTile.adaptive(
                contentPadding: EdgeInsets.zero,
                value: collectsRent,
                onChanged: (v) => setState(() => collectsRent = v),
                title: const Text('I collect the rent and send it to the owner', style: TextStyle(fontSize: 15, color: AppColors.heading)),
              ),
            ],
          ),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
          child: FilledButton(
            key: const ValueKey('managed-save'),
            onPressed: saving ? null : _save,
            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(54), shape: const StadiumBorder()),
            child: Text(editing == null ? 'Add to My Properties' : 'Save'),
          ),
        ),
      ),
    );
  }
}
