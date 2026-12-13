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
  const Tk2Task({required this.kind, required this.id, required this.tag, required this.name, required this.reason, this.phone = ''});

  /// visit · deal · managed · followup · onboarding · share · rent · free · details
  final String kind;
  final String id;

  /// Visit · Deal step · Tenant · Property
  final String tag;
  final String name;
  final String reason;
  final String phone;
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
    out.add(Tk2Task(kind: 'plan', id: t.id, tag: 'My task', name: t.title, reason: t.note.isEmpty ? when : '$when · ${t.note}'));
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
    if (house == null) continue;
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

/// Home's main block: numbered rows with a tag, a name, one line of why,
/// and Call / Open. Empty: "Nothing to do" with a nudge to share a property.
class Tk2TodayWork extends StatefulWidget {
  const Tk2TodayWork({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2TodayWork> createState() => _Tk2TodayWorkState();
}

class _Tk2TodayWorkState extends State<Tk2TodayWork> {
  bool all = false;
  static const _first = 5;

  @override
  void initState() {
    super.initState();
    PropertyOnboardingStore.instance.load();
  }

  void _open(BuildContext context, Tk2Task t) {
    final store = widget.store;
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

  /// Collapsed by default: one line "Today's work · N". Tap opens the list.
  bool open = false;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: PropertyOnboardingStore.instance,
    builder: (context, _) {
      final tasks = tk2TodayTasks(widget.store, PropertyOnboardingStore.instance.open, DateTime.now());
      final shown = all ? tasks : tasks.take(_first).toList();
      final expanded = open && tasks.isNotEmpty;
      return Container(
        decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(18)),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            InkWell(
              key: const ValueKey('today-toggle'),
              borderRadius: BorderRadius.circular(18),
              onTap: tasks.isEmpty ? null : () => setState(() => open = !open),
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
                              text: tasks.isEmpty ? ' · 0 tasks' : ' · ${tasks.length}',
                              style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.primaryDark),
                            ),
                          ],
                        ),
                        style: const TextStyle(fontSize: 17),
                      ),
                    ),
                    if (tasks.isNotEmpty) Icon(expanded ? Icons.expand_less : Icons.expand_more, color: AppColors.primaryDark),
                  ],
                ),
              ),
            ),
            if (expanded)
              Padding(
                padding: const EdgeInsets.fromLTRB(12, 0, 12, 4),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (var i = 0; i < shown.length; i++) _row(context, i + 1, shown[i]),
                    if (tasks.length > _first)
                      TextButton(
                        onPressed: () => setState(() => all = !all),
                        child: Text(all ? 'Show less' : 'Show all ${tasks.length}'),
                      )
                    else
                      const SizedBox(height: 4),
                  ],
                ),
              ),
          ],
        ),
      );
    },
  );

  Widget _row(BuildContext context, int n, Tk2Task t) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(18),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: () => _open(context, t),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  CircleAvatar(
                    radius: 14,
                    backgroundColor: AppColors.primaryDark,
                    child: Text('$n', style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700, color: Colors.white)),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Tk2Pill(t.tag, kind: _kind(t.tag)),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                t.name,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w700, color: AppColors.heading),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 6),
                        Text(t.reason, style: const TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.body)),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  const SizedBox(width: 38),
                  if (t.phone.isNotEmpty) ...[
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () => tk2Call(t.phone),
                        icon: const Icon(Icons.call_outlined, size: 18),
                        label: const Text('Call'),
                      ),
                    ),
                    const SizedBox(width: 8),
                  ],
                  Expanded(
                    child: FilledButton(onPressed: () => _open(context, t), child: const Text('Open')),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    ),
  );

  static String _kind(String tag) => switch (tag) {
    'Visit' => 'wait',
    'Deal step' => 'ok',
    'Tenant' => 'info',
    'Rent' || 'Repair' => 'need',
    'Owner payment' || 'Renewal' || 'TDS' => 'wait',
    'Inspection' || 'My task' => 'info',
    _ => 'mute',
  };
}
