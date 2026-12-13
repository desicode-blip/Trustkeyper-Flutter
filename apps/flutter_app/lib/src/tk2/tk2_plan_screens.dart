import 'package:file_picker/file_picker.dart';
import 'package:firebase_storage/firebase_storage.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import 'tk2_cloud.dart';
import 'tk2_manage.dart';
import 'tk2_manage_screens.dart';
import 'tk2_plan.dart';
import 'tk2_store.dart';
import 'tk2_tenants.dart' show tk2Call;
import 'tk2_visits.dart';
import 'tk2_widgets.dart';

// Plan tab, Profile → Notifications, the money cards (moved from Visits to
// Profile), and for managed houses: their reminders, papers and tenant history.

const _weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const _months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

DateTime _d(DateTime d) => DateTime(d.year, d.month, d.day);
bool _same(DateTime a, DateTime b) => a.year == b.year && a.month == b.month && a.day == b.day;

/// "Sun 13 Dec".
String tk2DayLabel(DateTime d) => '${_weekdays[d.weekday - 1]} ${d.day} ${_months[d.month - 1].substring(0, 3)}';

String _time(DateTime t) {
  final h = t.hour % 12 == 0 ? 12 : t.hour % 12;
  return '$h:${t.minute.toString().padLeft(2, '0')} ${t.hour < 12 ? 'AM' : 'PM'}';
}

void _push(BuildContext context, Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));

Future<T?> _sheet<T>(BuildContext context, Widget Function(BuildContext) builder) =>
    showModalBottomSheet<T>(context: context, isScrollControlled: true, showDragHandle: true, backgroundColor: Colors.white, builder: builder);

Widget _sheetBody(BuildContext context, String title, List<Widget> children) => Padding(
  padding: EdgeInsets.fromLTRB(20, 0, 20, 20 + MediaQuery.viewInsetsOf(context).bottom),
  child: SingleChildScrollView(
    child: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          title,
          style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.heading),
        ),
        const SizedBox(height: 16),
        ...children,
      ],
    ),
  ),
);

const _muted = TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted);
const _h2 = TextStyle(fontSize: 18, height: 24 / 18, fontWeight: FontWeight.w600, color: AppColors.heading);

// ------------------------------------------------------------------- Plan tab

/// The Plan tab: a simple calendar. Today first (what to do now), a week or
/// month to look ahead, and search through past and future.
class Tk2PlanTab extends StatefulWidget {
  const Tk2PlanTab({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2PlanTab> createState() => _Tk2PlanTabState();
}

class _Tk2PlanTabState extends State<Tk2PlanTab> {
  DateTime day = _d(DateTime.now());
  bool month = false;

  Tk2Store get store => widget.store;

  void _move(int step) => setState(() {
    day = month ? DateTime(day.year, day.month + step, 1) : day.add(Duration(days: 7 * step));
  });

  @override
  Widget build(BuildContext context) {
    final today = _d(DateTime.now());
    final monday = day.subtract(Duration(days: day.weekday - 1));
    final gridStart = month ? DateTime(day.year, day.month, 1).subtract(Duration(days: DateTime(day.year, day.month, 1).weekday - 1)) : monday;
    final gridDays = month ? 42 : 7;
    final gridEnd = gridStart.add(Duration(days: gridDays - 1));
    final items = tk2PlanItems(store, gridStart, gridEnd);
    final busy = <DateTime>{
      for (final i in items)
        if (!i.done) i.day,
    };
    final dayItems = [
      for (final i in items)
        if (_same(i.day, day)) i,
    ];
    // Own tasks left from earlier days show on today.
    final late = _same(day, today)
        ? [
            for (final t in tk2PlanTasksDue(store, DateTime.now()))
              if (t.date.isBefore(today))
                Tk2PlanItem(day: today, kind: 'task', title: t.title, detail: 'From ${tk2DayLabel(t.date)}', taskId: t.id, managedId: t.managedId),
          ]
        : const <Tk2PlanItem>[];

    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
      children: [
        Row(
          children: [
            const Expanded(child: Tk2Title('Plan')),
            IconButton(
              key: const ValueKey('plan-search'),
              tooltip: 'Search',
              onPressed: () => _push(context, Tk2PlanSearch(store: store)),
              icon: const Icon(Icons.search, color: AppColors.heading),
            ),
            IconButton(
              key: const ValueKey('plan-settings'),
              tooltip: 'What to remind me',
              onPressed: () => _push(context, Tk2RemindersScreen(store: store)),
              icon: const Icon(Icons.tune, color: AppColors.heading),
            ),
          ],
        ),
        const Text('Your work day by day. Visits, rent days, inspections and renewals are added for you.', style: _muted),
        const SizedBox(height: 16),
        Row(
          children: [
            IconButton(onPressed: () => _move(-1), icon: const Icon(Icons.chevron_left)),
            Expanded(
              child: Text(
                '${_months[(month ? day : monday.add(const Duration(days: 3))).month - 1]} ${(month ? day : monday.add(const Duration(days: 3))).year}',
                textAlign: TextAlign.center,
                style: _h2,
              ),
            ),
            IconButton(onPressed: () => _move(1), icon: const Icon(Icons.chevron_right)),
          ],
        ),
        const SizedBox(height: 4),
        Row(
          children: [
            Expanded(
              child: SegmentedButton<bool>(
                key: const ValueKey('plan-view'),
                showSelectedIcon: false,
                segments: const [
                  ButtonSegment(value: false, label: Text('Week')),
                  ButtonSegment(value: true, label: Text('Month')),
                ],
                selected: {month},
                onSelectionChanged: (v) => setState(() => month = v.first),
              ),
            ),
            const SizedBox(width: 10),
            OutlinedButton(
              key: const ValueKey('plan-today'),
              onPressed: _same(day, today) ? null : () => setState(() => day = today),
              child: const Text('Today'),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            for (final w in _weekdays)
              Expanded(
                child: Text(
                  w.substring(0, 1),
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 13, color: AppColors.muted),
                ),
              ),
          ],
        ),
        const SizedBox(height: 4),
        for (var row = 0; row < gridDays ~/ 7; row++)
          Row(
            children: [for (var c = 0; c < 7; c++) Expanded(child: _cell(gridStart.add(Duration(days: row * 7 + c)), today, busy))],
          ),
        const SizedBox(height: 18),
        Row(
          children: [
            Expanded(child: Text(_same(day, today) ? 'Today · ${tk2DayLabel(day)}' : tk2DayLabel(day), style: _h2)),
            TextButton.icon(
              key: const ValueKey('plan-add'),
              onPressed: () => showTk2PlanTask(context, store, day: day),
              icon: const Icon(Icons.add, size: 20),
              label: const Text('Add task'),
            ),
          ],
        ),
        const SizedBox(height: 6),
        if (dayItems.isEmpty && late.isEmpty)
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: AppColors.border),
            ),
            child: Text(
              day.isBefore(today) ? 'Nothing was planned this day.' : 'Nothing planned. Tap Add task to plan something.',
              textAlign: TextAlign.center,
              style: _muted,
            ),
          ),
        for (final i in [...late, ...dayItems]) Tk2PlanRow(store: store, item: i),
        if (_same(day, today)) ...[
          const SizedBox(height: 18),
          const Text('Coming up · next 2 weeks', style: _h2),
          const SizedBox(height: 8),
          ...switch ([
            for (final i in tk2PlanItems(store, today.add(const Duration(days: 1)), today.add(const Duration(days: 14))))
              if (!i.done) i,
          ]) {
            final soon when soon.isEmpty => [const Text('Nothing planned yet.', style: _muted)],
            final soon => [for (final i in soon.take(12)) Tk2PlanRow(store: store, item: i, showDay: true)],
          },
        ],
      ],
    );
  }

  Widget _cell(DateTime d, DateTime today, Set<DateTime> busy) {
    final selected = _same(d, day);
    final isToday = _same(d, today);
    final faded = month && d.month != day.month;
    return InkWell(
      key: ValueKey('plan-day-${tk2IsoDay(d)}'),
      borderRadius: BorderRadius.circular(14),
      onTap: () => setState(() => day = d),
      child: Container(
        height: month ? 46 : 54,
        margin: const EdgeInsets.all(2),
        decoration: BoxDecoration(
          color: selected ? AppColors.primaryDark : (isToday ? AppColors.primarySoft : Colors.transparent),
          borderRadius: BorderRadius.circular(14),
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              '${d.day}',
              style: TextStyle(
                fontSize: 16,
                fontWeight: isToday || selected ? FontWeight.w700 : FontWeight.w500,
                color: selected ? Colors.white : (faded ? AppColors.disabled : AppColors.heading),
              ),
            ),
            const SizedBox(height: 3),
            Container(
              width: 6,
              height: 6,
              decoration: BoxDecoration(shape: BoxShape.circle, color: busy.contains(d) ? (selected ? Colors.white : AppColors.primary) : Colors.transparent),
            ),
          ],
        ),
      ),
    );
  }
}

(IconData, Color, Color) _look(String kind) => switch (kind) {
  'visit' => (Icons.directions_walk, AppColors.warningSoft, AppColors.warning),
  'task' => (Icons.check_circle_outline, AppColors.primarySoft, AppColors.primaryDark),
  'rent' || 'fee' => (Icons.currency_rupee, AppColors.successSoft, AppColors.success),
  'inspection' => (Icons.fact_check_outlined, AppColors.primarySoft, AppColors.primaryDark),
  'renewal' || 'agreementEnd' => (Icons.autorenew, AppColors.warningSoft, AppColors.warning),
  'tds' => (Icons.receipt_long_outlined, AppColors.surfaceMuted, AppColors.heading),
  _ => (Icons.event_note_outlined, AppColors.surfaceMuted, AppColors.heading),
};

/// One row of the calendar. Own tasks tick off in place; the rest open
/// where the work is done (visit, house, mark paid).
class Tk2PlanRow extends StatelessWidget {
  const Tk2PlanRow({required this.store, required this.item, this.showDay = false, super.key});
  final Tk2Store store;
  final Tk2PlanItem item;
  final bool showDay;

  Future<void> _open(BuildContext context) async {
    final i = item;
    switch (i.kind) {
      case 'visit':
        final v = store.visits.where((v) => v.id == i.visitId).firstOrNull;
        if (v != null) await showTk2Visit(context, store, v);
      case 'task':
        final t = store.planTasks.where((t) => t.id == i.taskId).firstOrNull;
        if (t != null) await showTk2PlanTask(context, store, task: t);
      case 'rent':
        await showTk2MarkPaid(context, store, i.managedId, tk2MonthKey(i.day), Tk2Paid.rent);
      case 'fee':
        await showTk2MarkPaid(context, store, i.managedId, tk2MonthKey(i.day), Tk2Paid.fee);
      case 'inspection' || 'tds' when !i.done:
        await _markDone(context);
      default:
        if (i.managedId.isNotEmpty) openTk2Managed(context, store, i.managedId);
    }
  }

  /// Inspection or TDS: mark it done here (it goes to the house's work log).
  Future<void> _markDone(BuildContext context) {
    final inspection = item.kind == 'inspection';
    final note = TextEditingController();
    final m = store.managedHouse(item.managedId);
    return _sheet<void>(
      context,
      (sheet) => _sheetBody(sheet, inspection ? 'Inspection' : 'TDS certificate', [
        Text(item.detail, style: _muted),
        const SizedBox(height: 14),
        TextField(
          controller: note,
          minLines: 2,
          maxLines: 4,
          textCapitalization: TextCapitalization.sentences,
          decoration: InputDecoration(labelText: inspection ? 'How is the house? (goes in the report)' : 'Note (optional)'),
        ),
        const SizedBox(height: 16),
        FilledButton.icon(
          key: const ValueKey('plan-mark-done'),
          onPressed: () async {
            final house = store.managedHouse(item.managedId);
            if (house != null) {
              final text = note.text.trim().isEmpty ? (inspection ? 'House inspected.' : 'TDS certificate received.') : note.text.trim();
              await store.saveManaged(house.addWork(Tk2Work(at: DateTime.now().millisecondsSinceEpoch, kind: inspection ? 'checkup' : 'tds', text: text)));
            }
            if (sheet.mounted) Navigator.of(sheet).pop();
          },
          icon: const Icon(Icons.check),
          label: Text(inspection ? 'Mark inspection done' : 'Mark certificate received'),
        ),
        if (inspection && m != null && m.reportToOwner && m.ownerPhone.isNotEmpty) ...[
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: () => launchUrl(
              Uri.parse(
                'https://wa.me/${m.ownerPhone.replaceAll(RegExp(r'\D'), '')}?text=${Uri.encodeComponent('Inspection report for ${m.title}: ${note.text.trim().isEmpty ? 'All good.' : note.text.trim()}')}',
              ),
              mode: LaunchMode.externalApplication,
            ),
            icon: const Icon(Icons.send_outlined),
            label: const Text('Send report to owner on WhatsApp'),
          ),
        ],
        if (!inspection && m != null && m.tenantPhone.isNotEmpty) ...[
          const SizedBox(height: 8),
          OutlinedButton.icon(onPressed: () => tk2Call(m.tenantPhone), icon: const Icon(Icons.call_outlined), label: const Text('Call tenant')),
        ],
        const SizedBox(height: 8),
        TextButton(
          onPressed: () {
            Navigator.of(sheet).pop();
            openTk2Managed(context, store, item.managedId);
          },
          child: const Text('Open the house'),
        ),
      ]),
    );
  }

  @override
  Widget build(BuildContext context) {
    final i = item;
    final (icon, bg, fg) = _look(i.kind);
    final task = i.kind == 'task';
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: () => _open(context),
          child: Container(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 12),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: AppColors.border),
            ),
            child: Row(
              children: [
                if (task)
                  Checkbox(
                    value: i.done,
                    onChanged: (v) {
                      final t = store.planTasks.where((t) => t.id == i.taskId).firstOrNull;
                      if (t != null) store.savePlanTask(t.copyWith(done: v ?? false));
                    },
                  )
                else
                  CircleAvatar(
                    radius: 20,
                    backgroundColor: bg,
                    child: Icon(icon, color: fg, size: 20),
                  ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        i.title,
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w600,
                          color: i.done ? AppColors.muted : AppColors.heading,
                          decoration: i.done ? TextDecoration.lineThrough : null,
                        ),
                      ),
                      if (i.detail.isNotEmpty || showDay)
                        Text(
                          [if (showDay) tk2DayLabel(i.day), if (i.detail.isNotEmpty) i.detail].join(' · '),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 14, height: 19 / 14, color: AppColors.muted),
                        ),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                if (i.time != null)
                  Text(
                    _time(i.time!),
                    style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: AppColors.body),
                  )
                else if (i.done && !task)
                  const Icon(Icons.check_circle, color: AppColors.success, size: 20),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Search everything on the calendar, a year back and a year ahead.
class Tk2PlanSearch extends StatefulWidget {
  const Tk2PlanSearch({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2PlanSearch> createState() => _Tk2PlanSearchState();
}

class _Tk2PlanSearchState extends State<Tk2PlanSearch> {
  String q = '';

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: widget.store,
    builder: (context, _) {
      final found = tk2PlanSearch(widget.store, q);
      final today = _d(DateTime.now());
      final ahead = [
        for (final i in found)
          if (!i.day.isBefore(today)) i,
      ];
      final before = [
        for (final i in found)
          if (i.day.isBefore(today)) i,
      ].reversed.toList();
      return Scaffold(
        backgroundColor: Colors.white,
        appBar: AppBar(
          backgroundColor: Colors.white,
          surfaceTintColor: Colors.white,
          title: TextField(
            key: const ValueKey('plan-search-field'),
            autofocus: true,
            onChanged: (v) => setState(() => q = v),
            decoration: const InputDecoration(hintText: 'Search name, house, rent, visit…', border: InputBorder.none),
          ),
        ),
        body: ListView(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 32),
          children: [
            if (q.trim().isEmpty)
              const Text('Type a tenant, owner or house name, or words like rent, visit, inspection.', style: _muted)
            else if (found.isEmpty)
              const Text('Nothing found a year back or a year ahead.', style: _muted),
            if (ahead.isNotEmpty) ...[
              const Text('Coming up', style: _h2),
              const SizedBox(height: 8),
              for (final i in ahead) Tk2PlanRow(store: widget.store, item: i, showDay: true),
            ],
            if (before.isNotEmpty) ...[
              const SizedBox(height: 10),
              const Text('Earlier', style: _h2),
              const SizedBox(height: 8),
              for (final i in before) Tk2PlanRow(store: widget.store, item: i, showDay: true),
            ],
          ],
        ),
      );
    },
  );
}

/// Add or edit one of the broker's own tasks.
Future<void> showTk2PlanTask(BuildContext context, Tk2Store store, {Tk2PlanTask? task, DateTime? day}) {
  final title = TextEditingController(text: task?.title ?? '');
  final note = TextEditingController(text: task?.note ?? '');
  var date = task?.date ?? day ?? _d(DateTime.now());
  var time = task == null || task.time.isEmpty ? null : TimeOfDay.fromDateTime(task.at);
  var house = task?.managedId ?? '';
  String? error;
  return _sheet<void>(
    context,
    (sheet) => StatefulBuilder(
      builder: (sheet, setSheet) => _sheetBody(sheet, task == null ? 'Add a task' : 'Task', [
        TextField(
          key: const ValueKey('plan-task-title'),
          controller: title,
          autofocus: task == null,
          textCapitalization: TextCapitalization.sentences,
          decoration: InputDecoration(labelText: 'What to do', errorText: error),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: () async {
                  final now = DateTime.now();
                  final picked = await showDatePicker(context: sheet, initialDate: date, firstDate: DateTime(now.year - 1), lastDate: DateTime(now.year + 3));
                  if (picked != null) setSheet(() => date = picked);
                },
                icon: const Icon(Icons.event_outlined, size: 18),
                label: Text(tk2DayLabel(date)),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: OutlinedButton.icon(
                onPressed: () async {
                  final picked = await showTimePicker(context: sheet, initialTime: time ?? const TimeOfDay(hour: 10, minute: 0));
                  setSheet(() => time = picked);
                },
                icon: const Icon(Icons.schedule, size: 18),
                label: Text(time == null ? 'Any time' : time!.format(sheet)),
              ),
            ),
          ],
        ),
        if (store.managed.isNotEmpty) ...[
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: house,
            decoration: const InputDecoration(labelText: 'About a managed house (optional)'),
            items: [
              const DropdownMenuItem(value: '', child: Text('None')),
              for (final m in store.managed) DropdownMenuItem(value: m.id, child: Text(m.title.isEmpty ? 'Managed house' : m.title)),
            ],
            onChanged: (v) => setSheet(() => house = v ?? ''),
          ),
        ],
        const SizedBox(height: 12),
        TextField(
          controller: note,
          textCapitalization: TextCapitalization.sentences,
          decoration: const InputDecoration(labelText: 'Note (optional)'),
        ),
        const SizedBox(height: 18),
        FilledButton(
          key: const ValueKey('plan-task-save'),
          onPressed: () async {
            if (title.text.trim().isEmpty) return setSheet(() => error = 'Write what to do');
            final hhmm = time == null ? '' : '${time!.hour.toString().padLeft(2, '0')}:${time!.minute.toString().padLeft(2, '0')}';
            final base = task ?? const Tk2PlanTask(id: '', title: '', day: '');
            await store.savePlanTask(base.copyWith(title: title.text.trim(), day: tk2IsoDay(date), time: hhmm, note: note.text.trim(), managedId: house));
            if (sheet.mounted) Navigator.of(sheet).pop();
          },
          child: const Text('Save'),
        ),
        if (task != null) ...[
          const SizedBox(height: 8),
          TextButton(
            onPressed: () async {
              await store.removePlanTask(task.id);
              if (sheet.mounted) Navigator.of(sheet).pop();
            },
            style: TextButton.styleFrom(foregroundColor: AppColors.error),
            child: const Text('Delete task'),
          ),
        ],
      ]),
    ),
  );
}

// -------------------------------------------------------------------- Profile

/// "Held for you" and "Yours": visit money, now on the Profile page.
class Tk2MoneyCards extends StatelessWidget {
  const Tk2MoneyCards({required this.store, super.key});
  final Tk2Store store;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 18, bottom: 6),
    child: Row(
      children: [
        _money(Tk2Store.money(store.heldTotal), 'Held for you', 'Yours after the visit', AppColors.warningSoft, AppColors.warning, Icons.lock_clock_outlined),
        const SizedBox(width: 10),
        _money(
          Tk2Store.money(store.releasedTotal),
          'Yours',
          'From visits done',
          AppColors.successSoft,
          AppColors.success,
          Icons.account_balance_wallet_outlined,
        ),
      ],
    ),
  );

  Widget _money(String value, String label, String note, Color bg, Color fg, IconData icon) => Expanded(
    child: Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(20)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: fg),
          const SizedBox(height: 10),
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: fg),
          ),
          Text(
            label,
            style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w600, color: fg),
          ),
          Text(
            note,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(fontSize: 12.5, color: fg.withValues(alpha: 0.8)),
          ),
        ],
      ),
    ),
  );
}

/// Profile → Notifications: what pings the phone.
class Tk2NotifyScreen extends StatelessWidget {
  const Tk2NotifyScreen({required this.store, super.key});
  final Tk2Store store;

  static String summary(Tk2Notify n) {
    final on = Tk2Notify.kinds.where((k) => n.isOn(k.$1)).length;
    if (on == Tk2Notify.kinds.length) return 'All on · morning ping at ${n.hour} AM';
    if (on == 0) return 'All off';
    return '$on of ${Tk2Notify.kinds.length} on';
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final n = store.notify;
      return Scaffold(
        backgroundColor: Colors.white,
        appBar: AppBar(backgroundColor: Colors.white, surfaceTintColor: Colors.white),
        body: ListView(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 32),
          children: [
            const Tk2Title('Notifications'),
            const SizedBox(height: 6),
            const Text('Choose what pings your phone. What to put in your plan is in Reminders.', style: _muted),
            const SizedBox(height: 12),
            for (final k in Tk2Notify.kinds)
              SwitchListTile(
                key: ValueKey('notify-${k.$1}'),
                contentPadding: EdgeInsets.zero,
                value: n.isOn(k.$1),
                onChanged: (v) => store.saveNotify(n.turn(k.$1, v)),
                title: Text(
                  k.$2,
                  style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                ),
                subtitle: Text(k.$3, style: const TextStyle(fontSize: 14, color: AppColors.muted)),
              ),
            if (n.isOn(Tk2Notify.today)) ...[
              const SizedBox(height: 12),
              const Text('Morning ping at', style: _h2),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                children: [
                  for (final h in Tk2Notify.hours) ChoiceChip(label: Text('$h AM'), selected: n.hour == h, onSelected: (_) => store.saveNotify(n.withHour(h))),
                ],
              ),
            ],
          ],
        ),
      );
    },
  );
}

// ------------------------------------------------------- managed: reminders

/// Which reminders this managed house gets: how often to inspect, report to
/// the owner, TDS certificates. Shown on the house page and asked right
/// after a house is added.
class Tk2HouseReminders extends StatelessWidget {
  const Tk2HouseReminders({required this.store, required this.managedId, super.key});
  final Tk2Store store;
  final String managedId;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final m = store.managedHouse(managedId);
      if (m == null) return const SizedBox.shrink();
      final r = store.reminders;
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Inspect the house',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final e in Tk2Inspect.all)
                ChoiceChip(
                  key: ValueKey('inspect-${e.$1}'),
                  label: Text(e.$2),
                  selected: m.inspectEvery == e.$1,
                  onSelected: (_) => store.saveManaged(m.copyWith(inspectEvery: e.$1)),
                ),
            ],
          ),
          if (m.inspectEvery != Tk2Inspect.none)
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: m.reportToOwner,
              onChanged: (v) => store.saveManaged(m.copyWith(reportToOwner: v)),
              title: const Text(
                'Send the report to the owner',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
              ),
              subtitle: const Text('After each inspection, on WhatsApp', style: TextStyle(fontSize: 14, color: AppColors.muted)),
            ),
          SwitchListTile(
            key: const ValueKey('house-tds'),
            contentPadding: EdgeInsets.zero,
            value: m.tds,
            onChanged: (v) => store.saveManaged(m.copyWith(tds: v)),
            title: const Text(
              'Tenant cuts TDS from rent',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
            ),
            subtitle: const Text('Remind me each quarter to collect the TDS certificate', style: TextStyle(fontSize: 14, color: AppColors.muted)),
          ),
          const SizedBox(height: 4),
          Text(
            [
              if (r.isOn(Tk2Reminders.rent)) 'Rent reminder after the ${tk2Ordinal(r.lateDay)}',
              if (r.isOn(Tk2Reminders.renewal)) 'renewal ${r.renewDays} days before the agreement ends',
              if (r.isOn(Tk2Reminders.repairs)) 'repairs until closed',
            ].join(', ').replaceFirstMapped(RegExp(r'^\w'), (x) => x[0]!.toUpperCase()),
            style: _muted,
          ),
        ],
      );
    },
  );
}

/// Right after a house is added to My Properties: which reminders it wants.
Future<void> showTk2HouseRemindersSheet(BuildContext context, Tk2Store store, String managedId) =>
    _sheet<void>(
      context,
      (sheet) => _sheetBody(sheet, 'What should I remind you for this house?', [
        const Text('These go into your Plan and Today\'s work by themselves.', style: _muted),
        const SizedBox(height: 14),
        Tk2HouseReminders(store: store, managedId: managedId),
        const SizedBox(height: 16),
        FilledButton(key: const ValueKey('house-reminders-done'), onPressed: () => Navigator.of(sheet).pop(), child: const Text('Done')),
      ]),
    ).whenComplete(() {
      final m = store.managedHouse(managedId);
      if (m != null && !m.remindersAsked) store.saveManaged(m.copyWith(remindersAsked: true));
    });

/// House page card: reminders for this house, then papers and tenant history.
class Tk2HousePlanCards extends StatelessWidget {
  const Tk2HousePlanCards({required this.store, required this.house, super.key});
  final Tk2Store store;
  final Tk2Managed house;

  @override
  Widget build(BuildContext context) {
    final m = house;
    final papers = m.docs.length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text('Reminders for this house', style: _h2),
        const SizedBox(height: 10),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(20),
            border: Border.all(color: AppColors.border),
          ),
          child: Tk2HouseReminders(store: store, managedId: m.id),
        ),
        const SizedBox(height: 24),
        const Text('Papers and tenants', style: _h2),
        const SizedBox(height: 10),
        Material(
          color: Colors.white,
          borderRadius: BorderRadius.circular(20),
          child: InkWell(
            key: const ValueKey('house-docs'),
            borderRadius: BorderRadius.circular(20),
            onTap: () => _push(context, Tk2HouseDocsScreen(store: store, managedId: m.id)),
            child: Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(20),
                border: Border.all(color: AppColors.border),
              ),
              child: Row(
                children: [
                  const CircleAvatar(
                    radius: 22,
                    backgroundColor: AppColors.primarySoft,
                    child: Icon(Icons.folder_outlined, color: AppColors.primaryDark),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Documents',
                          style: TextStyle(fontSize: 16.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                        ),
                        Text(
                          '${papers == 0
                              ? 'Nothing added yet'
                              : papers == 1
                              ? '1 file'
                              : '$papers files'} · '
                          '${m.pastTenants.isEmpty
                              ? 'no past tenants'
                              : m.pastTenants.length == 1
                              ? '1 past tenant'
                              : '${m.pastTenants.length} past tenants'}',
                          style: _muted,
                        ),
                      ],
                    ),
                  ),
                  const Icon(Icons.chevron_right, color: AppColors.muted),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}

// ------------------------------------------------------- managed: documents

/// Every paper of a managed house: the owner's (asked when management
/// starts), this tenant's (agreement, move-in/out photos, Aadhaar, PAN), and
/// the tenant history with each past tenant's papers.
class Tk2HouseDocsScreen extends StatelessWidget {
  const Tk2HouseDocsScreen({required this.store, required this.managedId, super.key});
  final Tk2Store store;
  final String managedId;

  Future<void> _ownerEmail(BuildContext context, Tk2Managed m) async {
    final c = TextEditingController(text: m.ownerEmail);
    final v = await showDialog<String>(
      context: context,
      builder: (d) => AlertDialog(
        title: const Text('Owner email'),
        content: TextField(controller: c, autofocus: true, keyboardType: TextInputType.emailAddress),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d), child: const Text('Cancel')),
          TextButton(onPressed: () => Navigator.pop(d, c.text.trim()), child: const Text('Save')),
        ],
      ),
    );
    if (v != null) await store.saveManaged(m.copyWith(ownerEmail: v));
  }

  Future<void> _moveOut(BuildContext context, Tk2Managed m) async {
    final now = DateTime.now();
    final day = await showDatePicker(
      context: context,
      helpText: 'Move-out day',
      initialDate: now,
      firstDate: DateTime(now.year - 3),
      lastDate: DateTime(now.year + 1),
    );
    if (day == null || !context.mounted) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: Text('${m.tenantLabel} moved out on ${tk2LongDay(day)}?'),
        content: const Text('They go to the tenant history with their papers. The house shows as empty until a new tenant is added.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Cancel')),
          TextButton(onPressed: () => Navigator.pop(d, true), child: const Text('Yes, moved out')),
        ],
      ),
    );
    if (ok == true) await store.saveManaged(m.moveOut(day, DateTime.now()));
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final m = store.managedHouse(managedId);
      if (m == null) {
        return Scaffold(
          appBar: AppBar(),
          body: const Center(child: Text('This house is not in My Properties any more.')),
        );
      }
      return Scaffold(
        backgroundColor: AppColors.surfaceMuted,
        appBar: AppBar(backgroundColor: AppColors.surfaceMuted, surfaceTintColor: Colors.transparent),
        body: ListView(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 32),
          children: [
            Tk2Title('Documents', subtitle: m.title.isEmpty ? null : m.title),
            const SizedBox(height: 18),
            const Text('Owner', style: _h2),
            const SizedBox(height: 10),
            Tk2ConfidentialPanel(
              others: 'tenants',
              children: [
                _line(Icons.person_outline, 'Name', m.ownerName.isEmpty ? 'Not added' : m.ownerName),
                _line(Icons.call_outlined, 'Phone', m.ownerPhone.isEmpty ? 'Not added' : m.ownerPhone),
                InkWell(onTap: () => _ownerEmail(context, m), child: _line(Icons.mail_outline, 'Email', m.ownerEmail.isEmpty ? 'Tap to add' : m.ownerEmail)),
                _line(Icons.home_outlined, 'Address', m.address.isEmpty ? 'Not added' : m.address),
                const SizedBox(height: 6),
                for (final k in Tk2HouseDoc.owner) Tk2DocSlot(store: store, managedId: m.id, kind: k.$1, title: k.$2, hint: k.$3, many: k.$4),
              ],
            ),
            const SizedBox(height: 24),
            Text(m.hasTenant ? 'Tenant now · ${m.tenantLabel}' : 'Tenant now', style: _h2),
            const SizedBox(height: 10),
            if (!m.hasTenant)
              const Padding(
                padding: EdgeInsets.only(bottom: 10),
                child: Text('Empty. Add the new tenant with Edit details on the house page.', style: _muted),
              )
            else
              Container(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: AppColors.border),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (final k in Tk2HouseDoc.tenancy) Tk2DocSlot(store: store, managedId: m.id, kind: k.$1, title: k.$2, hint: k.$3, many: k.$4),
                    const SizedBox(height: 6),
                    OutlinedButton.icon(
                      key: const ValueKey('house-move-out'),
                      onPressed: () => _moveOut(context, m),
                      icon: const Icon(Icons.logout),
                      label: const Text('Tenant moved out'),
                    ),
                    const SizedBox(height: 8),
                  ],
                ),
              ),
            const SizedBox(height: 24),
            Row(
              children: [
                const Expanded(child: Text('Tenant history', style: _h2)),
                TextButton.icon(onPressed: () => showTk2PastTenant(context, store, m.id), icon: const Icon(Icons.add, size: 20), label: const Text('Add')),
              ],
            ),
            if (m.pastTenants.isEmpty) const Text('Tenants who lived here before show here, with their stay, rent and papers.', style: _muted),
            for (final t in m.pastTenants)
              Container(
                margin: const EdgeInsets.only(bottom: 10),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: AppColors.border),
                ),
                child: ExpansionTile(
                  shape: const Border(),
                  collapsedShape: const Border(),
                  title: Text(
                    t.label,
                    style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                  ),
                  subtitle: Text(
                    [t.stay, if (t.rent > 0) '${Tk2Store.money(t.rent)} a month', if (t.rentPaid > 0) '${Tk2Store.money(t.rentPaid)} paid in all'].join(' · '),
                    style: const TextStyle(fontSize: 14, color: AppColors.muted),
                  ),
                  childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 10),
                  children: [
                    if (t.phone.isNotEmpty) _line(Icons.call_outlined, 'Phone', t.phone),
                    for (final k in Tk2HouseDoc.tenancy)
                      Tk2DocSlot(store: store, managedId: m.id, kind: k.$1, title: k.$2, hint: '', many: k.$4, tenantId: t.id),
                  ],
                ),
              ),
          ],
        ),
      );
    },
  );

  Widget _line(IconData icon, String label, String value) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 20, color: AppColors.success),
        const SizedBox(width: 10),
        SizedBox(
          width: 70,
          child: Text(label, style: const TextStyle(fontSize: 14.5, color: AppColors.muted)),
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
}

/// Add a tenant who lived in the house before the app.
Future<void> showTk2PastTenant(BuildContext context, Tk2Store store, String managedId) {
  final name = TextEditingController();
  final phone = TextEditingController();
  final rent = TextEditingController();
  DateTime? from, to;
  return _sheet<void>(
    context,
    (sheet) => StatefulBuilder(
      builder: (sheet, setSheet) {
        Future<void> pick(bool start) async {
          final now = DateTime.now();
          final d = await showDatePicker(context: sheet, initialDate: (start ? from : to) ?? now, firstDate: DateTime(now.year - 15), lastDate: now);
          if (d != null) setSheet(() => start ? from = d : to = d);
        }

        return _sheetBody(sheet, 'Past tenant', [
          TextField(
            controller: name,
            autofocus: true,
            textCapitalization: TextCapitalization.words,
            decoration: const InputDecoration(labelText: 'Name'),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: phone,
            keyboardType: TextInputType.phone,
            decoration: const InputDecoration(labelText: 'Phone'),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: rent,
            keyboardType: TextInputType.number,
            decoration: const InputDecoration(labelText: 'Monthly rent (₹)'),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(onPressed: () => pick(true), child: Text(from == null ? 'Moved in' : tk2LongDay(from!))),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton(onPressed: () => pick(false), child: Text(to == null ? 'Moved out' : tk2LongDay(to!))),
              ),
            ],
          ),
          const SizedBox(height: 18),
          FilledButton(
            onPressed: () async {
              final m = store.managedHouse(managedId);
              if (m != null && (name.text.trim().isNotEmpty || phone.text.trim().isNotEmpty)) {
                final t = Tk2PastTenant(
                  id: 'pt${DateTime.now().microsecondsSinceEpoch}',
                  name: name.text.trim(),
                  phone: phone.text.trim(),
                  rent: int.tryParse(rent.text.replaceAll(RegExp(r'\D'), '')) ?? 0,
                  from: from == null ? '' : tk2IsoDay(from!),
                  to: to == null ? '' : tk2IsoDay(to!),
                );
                await store.saveManaged(m.copyWith(pastTenants: [...m.pastTenants, t]..sort((a, b) => b.to.compareTo(a.to))));
              }
              if (sheet.mounted) Navigator.of(sheet).pop();
            },
            child: const Text('Save'),
          ),
        ]);
      },
    ),
  );
}

/// One kind of paper: its files as small tiles, and "+ Add" (camera,
/// gallery or PDF). Files go to the broker's private cloud folder when the
/// server is on.
class Tk2DocSlot extends StatefulWidget {
  const Tk2DocSlot({
    required this.store,
    required this.managedId,
    required this.kind,
    required this.title,
    this.hint = '',
    this.many = false,
    this.tenantId = '',
    super.key,
  });
  final Tk2Store store;
  final String managedId;
  final String kind;
  final String title;
  final String hint;
  final bool many;
  final String tenantId;

  @override
  State<Tk2DocSlot> createState() => _Tk2DocSlotState();
}

class _Tk2DocSlotState extends State<Tk2DocSlot> {
  bool busy = false;

  Future<void> _add() async {
    final how = await _sheet<String>(
      context,
      (sheet) => _sheetBody(sheet, widget.title, [
        ListTile(leading: const Icon(Icons.photo_camera_outlined), title: const Text('Take a photo'), onTap: () => Navigator.pop(sheet, 'camera')),
        ListTile(leading: const Icon(Icons.photo_library_outlined), title: const Text('Choose photos'), onTap: () => Navigator.pop(sheet, 'gallery')),
        ListTile(leading: const Icon(Icons.picture_as_pdf_outlined), title: const Text('Choose a PDF'), onTap: () => Navigator.pop(sheet, 'pdf')),
      ]),
    );
    if (how == null) return;
    final files = <XFile>[];
    try {
      if (how == 'camera') {
        final f = await ImagePicker().pickImage(source: ImageSource.camera, imageQuality: 80);
        if (f != null) files.add(f);
      } else if (how == 'gallery') {
        files.addAll(
          widget.many ? await ImagePicker().pickMultiImage(imageQuality: 80) : [?await ImagePicker().pickImage(source: ImageSource.gallery, imageQuality: 80)],
        );
      } else {
        final picked = await FilePicker.pickFiles(type: FileType.custom, allowedExtensions: ['pdf']);
        files.addAll(picked.map((p) => p.xFile));
      }
    } catch (_) {
      _say('Could not open that. Allow photo access in Settings and try again.');
      return;
    }
    if (files.isEmpty) return;
    setState(() => busy = true);
    try {
      for (final f in files) {
        final path = await tk2SaveHouseFile(widget.managedId, f);
        final m = widget.store.managedHouse(widget.managedId);
        if (m == null) break;
        await widget.store.saveManaged(
          m.addDoc(
            Tk2HouseDoc(
              id: 'd${DateTime.now().microsecondsSinceEpoch}',
              kind: widget.kind,
              path: path,
              name: f.name,
              addedAt: DateTime.now().millisecondsSinceEpoch,
              tenantId: widget.tenantId,
            ),
          ),
        );
      }
    } catch (_) {
      _say('Could not save the file. Check the internet and try again.');
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  void _say(String text) {
    if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }

  @override
  Widget build(BuildContext context) {
    final m = widget.store.managedHouse(widget.managedId);
    final docs = m?.docsOf(widget.kind, tenantId: widget.tenantId) ?? const <Tk2HouseDoc>[];
    final canAdd = widget.many || docs.isEmpty;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(docs.isEmpty ? Icons.radio_button_unchecked : Icons.check_circle, size: 20, color: docs.isEmpty ? AppColors.muted : AppColors.success),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      widget.title,
                      style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                    ),
                    if (widget.hint.isNotEmpty) Text(widget.hint, style: const TextStyle(fontSize: 13, color: AppColors.muted)),
                  ],
                ),
              ),
              if (busy)
                const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2))
              else if (canAdd)
                TextButton.icon(
                  key: ValueKey('doc-add-${widget.kind}-${widget.tenantId}'),
                  onPressed: _add,
                  icon: const Icon(Icons.add, size: 18),
                  label: const Text('Add'),
                ),
            ],
          ),
          if (docs.isNotEmpty) ...[
            const SizedBox(height: 8),
            Padding(
              padding: const EdgeInsets.only(left: 30),
              child: Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [for (final d in docs) _DocTile(store: widget.store, managedId: widget.managedId, doc: d)],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

/// Saves a picked file for a managed house and returns where it is.
Future<String> tk2SaveHouseFile(String managedId, XFile f) async {
  final uid = Tk2Cloud.uid;
  if (uid == null) return f.path;
  final bytes = await f.readAsBytes();
  final pdf = bytes.length > 4 && bytes[0] == 0x25 && bytes[1] == 0x50 && bytes[2] == 0x44 && bytes[3] == 0x46;
  final png = bytes.length > 4 && bytes[0] == 0x89 && bytes[1] == 0x50;
  final (type, ext) = pdf ? ('application/pdf', 'pdf') : (png ? ('image/png', 'png') : ('image/jpeg', 'jpg'));
  // Owner and tenant papers: private to the broker (storage rule tk2/people/{uid}).
  final path = 'tk2/people/$uid/managed/$managedId/${DateTime.now().millisecondsSinceEpoch}.$ext';
  await FirebaseStorage.instance.ref(path).putData(bytes, SettableMetadata(contentType: type, cacheControl: 'private, no-store'));
  return 'cloud:$path';
}

final _urls = <String, Future<String>>{};

/// A web address for a saved file ('' for a file on this phone).
Future<String> _url(String path) {
  if (!path.startsWith('cloud:')) return Future.value('');
  return _urls.putIfAbsent(path, () => FirebaseStorage.instance.ref(path.substring(6)).getDownloadURL());
}

class _DocTile extends StatelessWidget {
  const _DocTile({required this.store, required this.managedId, required this.doc});
  final Tk2Store store;
  final String managedId;
  final Tk2HouseDoc doc;

  Future<void> _open(BuildContext context) async {
    final url = await _url(doc.path).catchError((_) => '');
    if (!context.mounted) return;
    if (doc.isPdf && url.isNotEmpty) {
      await launchUrl(Uri.parse(url), mode: LaunchMode.externalApplication);
      return;
    }
    await showDialog<void>(
      context: context,
      builder: (d) => Dialog(
        clipBehavior: Clip.antiAlias,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (url.isNotEmpty && !doc.isPdf)
              InteractiveViewer(child: Image.network(url, fit: BoxFit.contain))
            else
              Padding(padding: const EdgeInsets.all(24), child: Text(doc.name.isEmpty ? 'Saved on this phone' : doc.name)),
            Text('Added ${tk2LongDay(DateTime.fromMillisecondsSinceEpoch(doc.addedAt))}', style: _muted),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  onPressed: () async {
                    final m = store.managedHouse(managedId);
                    if (m != null) await store.saveManaged(m.removeDoc(doc.id));
                    if (d.mounted) Navigator.pop(d);
                  },
                  style: TextButton.styleFrom(foregroundColor: AppColors.error),
                  child: const Text('Remove'),
                ),
                TextButton(onPressed: () => Navigator.pop(d), child: const Text('Close')),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => InkWell(
    onTap: () => _open(context),
    borderRadius: BorderRadius.circular(12),
    child: Container(
      width: 64,
      height: 64,
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: AppColors.surfaceMuted,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppColors.border),
      ),
      child: doc.isPdf
          ? const Icon(Icons.picture_as_pdf_outlined, color: AppColors.error)
          : FutureBuilder<String>(
              future: _url(doc.path).catchError((_) => ''),
              builder: (context, snap) {
                final url = snap.data ?? '';
                if (url.isEmpty) return const Icon(Icons.image_outlined, color: AppColors.muted);
                return Image.network(
                  url,
                  fit: BoxFit.cover,
                  errorBuilder: (_, _, _) => const Icon(Icons.image_outlined, color: AppColors.muted),
                );
              },
            ),
    ),
  );
}
