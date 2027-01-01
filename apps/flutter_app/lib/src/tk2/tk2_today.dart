import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/theme/app_colors.dart';
import '../features/broker/data/property_onboarding.dart';
import 'tk2_deal.dart';
import 'tk2_deal_page.dart';
import 'tk2_manage.dart';
import 'tk2_manage_screens.dart';
import 'tk2_owner_setup.dart';
import 'tk2_plan.dart';
import 'tk2_plan_screens.dart';
import 'tk2_store.dart';
import 'tk2_tenant.dart';
import 'tk2_tenants.dart';
import 'tk2_visits.dart';
import 'tk2_widgets.dart';

/// One thing the agent should do today. Kept as plain data (kind + id) so
/// the list can be tested without screens.
class Tk2Task {
  const Tk2Task({required this.kind, required this.id, required this.tag, required this.name, required this.reason, this.phone = '', this.at});

  /// visit · deal · managed · followup · onboarding · share · rent · free · details
  final String kind;
  final String id;

  /// Visit · Deal step · Tenant · Property
  final String tag;
  final String name;
  final String reason;
  final String phone;

  /// Set when it has a time today (visits, own tasks with a time).
  final DateTime? at;
}

/// Today's work, most urgent first: visits due, deal steps, tenants to call
/// back, houses waiting on the agent, homes to share, properties to finish,
/// homes to re-check, tenant details to ask. Same idea as the Rental Desk's
/// Today's work, kept short for the phone.
List<Tk2Task> tk2TodayTasks(Tk2Store store, List<PropertyOnboarding> onboarding, DateTime now) {
  final out = <Tk2Task>[];
  final endOfToday = DateTime(now.year, now.month, now.day + 1);
  String first(String name) => name.trim().split(RegExp(r'\s+')).first;

  // 1. Visits today, or passed without the code typed.
  for (final v in store.upcoming) {
    final at = DateTime.fromMillisecondsSinceEpoch(v.at);
    if (!at.isBefore(endOfToday)) continue;
    final home = store.listing(v.listingId)?.publicTitle ?? '';
    final passed = at.isBefore(now);
    out.add(
      Tk2Task(
        kind: 'visit',
        id: v.id,
        tag: 'Visit',
        name: v.customerName.isEmpty ? v.customerPhone : v.customerName,
        reason: passed
            ? "Visit time passed. Type ${v.customerName.isEmpty ? 'the' : "${first(v.customerName)}'s"} visit code to get paid"
            : 'Visit at ${tk2Time(at)}${home.isEmpty ? '' : ' · $home'}',
        phone: v.customerPhone,
        at: at,
      ),
    );
  }

  // 2. Deal steps waiting on the agent.
  for (final d in store.deals) {
    if (d.ended != null) continue;
    final tasks = d.tasks(DealRole.broker, now);
    if (tasks.isEmpty) continue;
    out.add(Tk2Task(kind: 'deal', id: d.id, tag: 'Deal step', name: d.nameOf(DealRole.tenant), reason: tasks.first.label, phone: d.tenantPhone));
  }

  // 2b. Managed houses (My Properties): late rent, owner payments, renewals,
  // repairs and check-ups, as the broker set in Profile → Reminders.
  for (final m in tk2ManageTasks(store.managed, store.reminders, now)) {
    out.add(Tk2Task(kind: 'managed', id: m.repairId.isEmpty ? m.managedId : '${m.managedId}/${m.repairId}', tag: m.tag, name: m.name, reason: m.reason, phone: m.phone));
  }

  // 2c. The broker's own tasks (Plan tab) for today or left from earlier.
  for (final t in tk2PlanTasksDue(store, now)) {
    final late = t.date.isBefore(DateTime(now.year, now.month, now.day));
    final when = late ? 'From ${tk2DayLabel(t.date)}' : (t.time.isEmpty ? 'Today' : 'Today at ${tk2Time(t.at)}');
    out.add(Tk2Task(kind: 'plan', id: t.id, tag: 'My task', name: t.title, reason: t.note.isEmpty ? when : '$when · ${t.note}', at: late || t.time.isEmpty ? null : t.at));
  }

  // 3. Tenants to call back today (or overdue).
  final tenants = store.tenants;
  final listed = <String>{};
  for (final t in tenants) {
    if (!t.followUpDue(now)) continue;
    listed.add(t.id);
    out.add(Tk2Task(kind: 'followup', id: t.id, tag: 'Tenant', name: t.name, reason: t.followUpWhy.isEmpty ? 'Call back today' : t.followUpWhy, phone: t.phone));
  }

  // 4. Houses being set up that need the agent.
  // Onboarding only: the owner sent the house, so check and share it.
  for (final h in onboarding) {
    final house = tk2HouseFromOwner(store, h);
    if (house == null || !store.needsReview(house)) continue;
    out.add(Tk2Task(kind: 'onboarding', id: h.id, tag: 'Property', name: house.publicTitle, reason: '${h.ownerName.split(' ').first} added the house. Check and share it', phone: h.channel == 'email' ? '' : h.contact));
  }

  // 5. Tenants with homes that suit them, not sent yet.
  for (final t in tenants) {
    if (listed.contains(t.id) || !t.looking) continue;
    final fresh = [for (final m in tk2MatchHomes(t, store)) if (!t.shared.contains(m.listing.id)) m];
    if (fresh.isEmpty) continue;
    listed.add(t.id);
    out.add(
      Tk2Task(
        kind: 'share',
        id: t.id,
        tag: 'Tenant',
        name: t.name,
        reason: fresh.length == 1 ? '1 of your homes suits. Share it' : '${fresh.length} of your homes suit. Share them',
        phone: t.phone,
      ),
    );
  }

  // 6. Properties saved without rent (cannot be shared yet).
  for (final l in store.listings) {
    if (l.sample || l.hasRent) continue;
    out.add(Tk2Task(kind: 'rent', id: l.id, tag: 'Property', name: l.name, reason: 'Add rent and photos to share it'));
  }

  // 7. Homes switched off a while ago: free again?
  for (final l in store.remindersDue(now)) {
    out.add(Tk2Task(kind: 'free', id: l.id, tag: 'Property', name: l.publicTitle, reason: 'Is it free again? Check with the owner', phone: l.ownerPhone));
  }

  // 8. New tenants with details missing.
  for (final t in tenants) {
    if (listed.contains(t.id) || !t.looking || t.complete) continue;
    out.add(Tk2Task(kind: 'details', id: t.id, tag: 'Tenant', name: t.name, reason: 'Ask the missing details', phone: t.phone));
  }
  return out;
}

/// One line of a day on Home: "4:00 PM  Ravi · 2 BHK in Tower 9".
class Tk2DayLine {
  const Tk2DayLine({required this.kind, required this.text, this.at, this.phone = '', this.task, this.item});

  /// visit · task · rent · tenant · house … (picks the color)
  final String kind;
  final String text;
  final DateTime? at;
  final String phone;

  /// What opens on tap: a task of today, or an item of a coming day.
  final Tk2Task? task;
  final Tk2PlanItem? item;
}

/// The lines of [day] on Home: those with a time first, in order, then the
/// rest. Today is the Today's work list; a coming day comes from the Plan
/// calendar plus the tenants to call back that day.
List<Tk2DayLine> tk2DayLines(Tk2Store store, List<PropertyOnboarding> onboarding, DateTime day, DateTime now) {
  String join(String a, String b) => [a, b].where((x) => x.trim().isNotEmpty).join(' · ');
  final lines = <Tk2DayLine>[];
  if (tk2IsoDay(day) == tk2IsoDay(now)) {
    for (final t in tk2TodayTasks(store, onboarding, now)) {
      final visit = t.kind == 'visit' ? store.visits.where((v) => v.id == t.id).firstOrNull : null;
      final passed = visit != null && t.at!.isBefore(now);
      lines.add(
        Tk2DayLine(
          kind: t.kind,
          text: join(t.name, visit == null ? (t.kind == 'plan' ? t.reason.replaceFirst(RegExp(r'^Today[^·]*(· )?'), '') : t.reason) : (passed ? 'Type the visit code' : store.listing(visit.listingId)?.publicTitle ?? '')),
          at: t.at,
          phone: t.phone,
          task: t,
        ),
      );
    }
  } else {
    for (final i in tk2PlanItems(store, day, day, now: now)) {
      if (i.done) continue;
      final visit = store.visits.where((v) => v.id == i.visitId).firstOrNull;
      lines.add(
        Tk2DayLine(
          kind: i.kind,
          text: join(visit == null ? i.title : (visit.customerName.isEmpty ? visit.customerPhone : visit.customerName), i.detail),
          at: i.time,
          phone: visit?.customerPhone ?? '',
          item: i,
        ),
      );
    }
    for (final t in store.tenants) {
      final on = DateTime.tryParse(t.followUp);
      if (on == null || t.linkWaiting || tk2IsoDay(on) != tk2IsoDay(day)) continue;
      final why = t.followUpWhy.isEmpty ? 'Call back' : t.followUpWhy;
      lines.add(
        Tk2DayLine(
          kind: 'followup',
          text: join(t.name, why),
          phone: t.phone,
          task: Tk2Task(kind: 'followup', id: t.id, tag: 'Tenant', name: t.name, reason: why, phone: t.phone),
        ),
      );
    }
  }
  final timed = [for (final l in lines) if (l.at != null) l]..sort((a, b) => a.at!.compareTo(b.at!));
  return [...timed, for (final l in lines) if (l.at == null) l];
}

/// Home's main block: Today's work, open when there are tasks, collapsed when
/// there are none; tapping the heading opens or closes it. It reads
/// like a phone calendar: the date on the left, one line per visit or task.
/// The arrow at the bottom moves to the next days; Plan has the full calendar.
class Tk2TodayWork extends StatefulWidget {
  const Tk2TodayWork({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2TodayWork> createState() => _Tk2TodayWorkState();
}

class _Tk2TodayWorkState extends State<Tk2TodayWork> {
  static const _first = 6;
  bool all = false;

  /// What the broker chose by tapping the heading; null = by itself (open with
  /// tasks, collapsed with none). Forgotten when tasks appear or run out.
  bool? _chosen;
  bool? _hadTasks;

  /// Days ahead of today (0 = today).
  int ahead = 0;

  @override
  void initState() {
    super.initState();
    PropertyOnboardingStore.instance.load();
  }

  void _open(BuildContext context, Tk2DayLine line) {
    final store = widget.store;
    final item = line.item;
    if (item != null) {
      Tk2PlanRow(store: store, item: item).open(context);
      return;
    }
    final t = line.task!;
    switch (t.kind) {
      case 'visit':
        final v = store.visits.where((v) => v.id == t.id).firstOrNull;
        if (v != null) showTk2Visit(context, store, v);
      case 'deal':
        Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => Tk2DealPage(store: store, dealId: t.id, role: DealRole.broker)));
      case 'followup' || 'share' || 'details':
        openTk2Tenant(context, store, t.id);
      case 'onboarding':
        context.push('/broker/onboarding/${t.id}');
      case 'rent':
        context.push('/listing/${t.id}');
      case 'free':
        context.push('/p/${t.id}?d=b');
      case 'plan':
        final task = store.planTasks.where((p) => p.id == t.id).firstOrNull;
        if (task != null) showTk2PlanTask(context, store, task: task);
      case 'managed':
        final parts = t.id.split('/');
        openTk2Managed(context, store, parts.first, repairId: parts.length > 1 ? parts[1] : '');
    }
  }

  void _go(int step) => setState(() {
    ahead += step;
    all = false;
  });

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: PropertyOnboardingStore.instance,
    builder: (context, _) {
      final now = DateTime.now();
      final onboarding = PropertyOnboardingStore.instance.open;
      final count = tk2TodayTasks(widget.store, onboarding, now).length;
      if (_hadTasks != count > 0) {
        _hadTasks = count > 0;
        _chosen = null;
        ahead = 0;
      }
      final open = _chosen ?? count > 0;
      return Container(
        decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(18)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            InkWell(
              key: const ValueKey('today-toggle'),
              borderRadius: BorderRadius.circular(18),
              onTap: () => setState(() => _chosen = !open),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                child: Row(
                  children: [
                    const Icon(Icons.checklist_rounded, size: 22, color: AppColors.primaryDark),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text.rich(
                        TextSpan(
                          children: [
                            const TextSpan(text: "Today's work", style: TextStyle(fontWeight: FontWeight.w700, color: AppColors.heading)),
                            TextSpan(
                              text: count == 0 ? ' · 0 tasks' : ' · $count',
                              style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.primaryDark),
                            ),
                          ],
                        ),
                        style: const TextStyle(fontSize: 17),
                      ),
                    ),
                    Icon(open ? Icons.expand_less : Icons.expand_more, color: AppColors.primaryDark),
                  ],
                ),
              ),
            ),
            if (open) ..._day(context, onboarding, now),
          ],
        ),
      );
    },
  );

  List<Widget> _day(BuildContext context, List<PropertyOnboarding> onboarding, DateTime now) {
    DateTime plus(int days) => DateTime(now.year, now.month, now.day + days);
    String name(int days) => days == 0 ? 'Today' : tk2DayLabel(plus(days));
    final day = plus(ahead);
    final lines = tk2DayLines(widget.store, onboarding, day, now);
    final shown = all ? lines : lines.take(_first).toList();
    return [
      Padding(
        padding: const EdgeInsets.fromLTRB(12, 0, 12, 4),
        child: Row(
          children: [
            SizedBox(width: 44, child: _date(day, today: ahead == 0)),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                spacing: 6,
                children: [
                  if (lines.isEmpty)
                    Text(
                      ahead == 0 ? 'No visits or tasks today' : 'Nothing planned',
                      style: const TextStyle(fontSize: 15, color: AppColors.muted),
                    ),
                  for (final l in shown) _line(context, l),
                  if (lines.length > _first)
                    TextButton(
                      onPressed: () => setState(() => all = !all),
                      child: Text(all ? 'Show less' : 'Show all ${lines.length}'),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
      Padding(
        padding: const EdgeInsets.fromLTRB(4, 0, 4, 4),
        child: Row(
          children: [
            if (ahead > 0)
              TextButton.icon(
                key: const ValueKey('today-back'),
                onPressed: () => _go(-1),
                icon: const Icon(Icons.chevron_left, size: 22),
                label: Text(name(ahead - 1)),
              ),
            const Spacer(),
            TextButton.icon(
              key: const ValueKey('today-next'),
              onPressed: () => _go(1),
              iconAlignment: IconAlignment.end,
              icon: const Icon(Icons.chevron_right, size: 22),
              label: Text(name(ahead + 1)),
            ),
          ],
        ),
      ),
    ];
  }

  /// Calendar date: weekday, day number, month. The weekday and month are the
  /// same height, so the number sits level with the middle of the lines.
  Widget _date(DateTime day, {required bool today}) {
    final label = tk2DayLabel(day).toUpperCase(); // "SUN 20 DEC"
    Widget small(String text) => Text(
      text,
      style: TextStyle(fontSize: 12, height: 16 / 12, fontWeight: FontWeight.w600, color: today ? AppColors.primaryDark : AppColors.muted),
    );
    return Column(
      spacing: 2,
      children: [
        small(label.split(' ').first),
        Container(
          key: const ValueKey('today-date'),
          width: 36,
          height: 36,
          alignment: Alignment.center,
          decoration: BoxDecoration(shape: BoxShape.circle, color: today ? AppColors.primaryDark : Colors.white),
          child: Text(
            '${day.day}',
            style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: today ? Colors.white : AppColors.heading),
          ),
        ),
        small(label.split(' ').last),
      ],
    );
  }

  Widget _line(BuildContext context, Tk2DayLine l) => Material(
    color: Colors.white,
    borderRadius: BorderRadius.circular(12),
    clipBehavior: Clip.antiAlias,
    child: InkWell(
      onTap: () => _open(context, l),
      child: SizedBox(
        height: 44,
        child: Row(
          children: [
            Container(width: 4, color: _color(l.kind)),
            const SizedBox(width: 10),
            Expanded(
              child: Text.rich(
                TextSpan(
                  children: [
                    if (l.at != null)
                      TextSpan(
                        text: '${tk2Time(l.at!)}  ',
                        style: const TextStyle(fontWeight: FontWeight.w700, color: AppColors.heading),
                      ),
                    TextSpan(text: l.text),
                  ],
                ),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 15, color: AppColors.body),
              ),
            ),
            if (l.phone.isNotEmpty)
              IconButton(
                tooltip: 'Call',
                onPressed: () => tk2Call(l.phone),
                icon: const Icon(Icons.call_outlined, size: 19, color: AppColors.primaryDark),
              )
            else
              const SizedBox(width: 10),
          ],
        ),
      ),
    ),
  );

  static Color _color(String kind) => switch (kind) {
    'visit' => AppColors.warning,
    'deal' || 'rent' || 'fee' => AppColors.success,
    _ => AppColors.primary,
  };
}
