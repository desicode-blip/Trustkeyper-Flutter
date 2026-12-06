import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import 'tk2_send.dart';
import 'tk2_store.dart';
import 'tk2_tenant.dart';
import 'tk2_widgets.dart';

// Tenants: the agent's own people looking for a home. List → Add / Edit
// (Rental Desk fields, TK2 look) → tenant page (call, WhatsApp, follow-up,
// notes, matching homes with Share).

/// Phone app with the number ready.
Future<void> tk2Call(String phone) => launchUrl(Uri.parse('tel:${phone.replaceAll(RegExp(r'[^\d+]'), '')}'));

/// WhatsApp chat with the number (India when no country code).
Future<void> tk2WhatsApp(String phone) async {
  final digits = phone.replaceAll(RegExp(r'\D'), '');
  final full = !phone.trim().startsWith('+') && digits.length == 10 ? '91$digits' : digits;
  final app = Uri.parse('whatsapp://send?phone=$full');
  final ok = await canLaunchUrl(app) && await launchUrl(app, mode: LaunchMode.externalApplication);
  if (!ok) await launchUrl(Uri.parse('https://wa.me/$full'), mode: LaunchMode.externalApplication);
}

void _open(BuildContext context, Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));

void openTk2Tenant(BuildContext context, Tk2Store store, String id) => _open(context, Tk2TenantPage(store: store, id: id));
void openTk2TenantForm(BuildContext context, Tk2Store store, {String? id}) => _open(context, Tk2TenantForm(store: store, id: id));

/// Bottom bar tab: search, Add tenant, newest first.
class Tk2TenantsTab extends StatefulWidget {
  const Tk2TenantsTab({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2TenantsTab> createState() => _Tk2TenantsTabState();
}

class _Tk2TenantsTabState extends State<Tk2TenantsTab> {
  final search = TextEditingController();

  @override
  void dispose() {
    search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final store = widget.store;
    final q = search.text.trim().toLowerCase();
    final digits = q.replaceAll(RegExp(r'\D'), '');
    final all = store.tenants;
    final list = q.isEmpty
        ? all
        : [
            for (final t in all)
              if ('${t.name} ${t.phone} ${t.areas} ${t.rooms}'.toLowerCase().contains(q) || (digits.isNotEmpty && t.phone.replaceAll(RegExp(r'\D'), '').contains(digits)))
                t,
          ];
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
      children: [
        Row(
          children: [
            const Expanded(child: Tk2Title('Tenants')),
            FilledButton.icon(
              onPressed: () => openTk2TenantForm(context, store),
              icon: const Icon(Icons.add),
              label: const Text('Add tenant'),
            ),
          ],
        ),
        const SizedBox(height: 16),
        if (all.isNotEmpty) ...[
          TextField(
            controller: search,
            onChanged: (_) => setState(() {}),
            decoration: const InputDecoration(labelText: 'Search name, number or area', prefixIcon: Icon(Icons.search)),
          ),
          const SizedBox(height: 16),
        ],
        if (all.isEmpty)
          _Empty(
            icon: Icons.people_outline,
            title: 'No tenants yet',
            text: 'Add the people looking for a home. We show which of your homes suit them.',
            button: 'Add tenant',
            onPressed: () => openTk2TenantForm(context, store),
          )
        else if (list.isEmpty)
          const Padding(
            padding: EdgeInsets.only(top: 24),
            child: Text('No tenant matches this search.', textAlign: TextAlign.center, style: TextStyle(fontSize: 15.5, color: AppColors.muted)),
          )
        else
          for (final t in list) Tk2TenantCard(store: store, tenant: t),
      ],
    );
  }
}

/// One tenant in the list: name, what they need, status and homes that suit.
class Tk2TenantCard extends StatelessWidget {
  const Tk2TenantCard({required this.store, required this.tenant, super.key});
  final Tk2Store store;
  final Tk2Tenant tenant;

  @override
  Widget build(BuildContext context) {
    final t = tenant;
    final homes = t.looking ? tk2MatchHomes(t, store) : const <Tk2Match>[];
    final due = t.followUpDue(DateTime.now());
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Material(
        color: Colors.white,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: const BorderSide(color: AppColors.border),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(20),
          onTap: () => openTk2Tenant(context, store, t.id),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 14, 8, 14),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 22,
                  backgroundColor: AppColors.primarySoft,
                  child: Text(tk2Initials(t.name), style: const TextStyle(fontWeight: FontWeight.w700, color: AppColors.primaryDark)),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        t.name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: AppColors.heading),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        t.summary.isEmpty ? t.phone : t.summary,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 14.5, color: AppColors.muted),
                      ),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        children: [
                          if (!t.looking) Tk2Pill(t.status == 'found' ? 'Found a home' : 'Not interested'),
                          if (t.looking && !t.complete) const Tk2Pill('Details missing', kind: 'need'),
                          if (due) const Tk2Pill('Call today', kind: 'wait', icon: Icons.call_outlined),
                          if (homes.isNotEmpty) Tk2Pill('${homes.length} ${homes.length == 1 ? 'home suits' : 'homes suit'}', kind: 'ok', icon: Icons.home_outlined),
                        ],
                      ),
                    ],
                  ),
                ),
                IconButton(
                  tooltip: 'Call',
                  onPressed: () => tk2Call(t.phone),
                  icon: const Icon(Icons.call_outlined, color: AppColors.primaryDark),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _Empty extends StatelessWidget {
  const _Empty({required this.icon, required this.title, required this.text, this.button, this.onPressed});
  final IconData icon;
  final String title;
  final String text;
  final String? button;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(24),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(22),
      border: Border.all(color: AppColors.border),
    ),
    child: Column(
      children: [
        Icon(icon, size: 44, color: AppColors.primaryDark),
        const SizedBox(height: 12),
        Text(title, style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: AppColors.heading)),
        const SizedBox(height: 6),
        Text(text, textAlign: TextAlign.center, style: const TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.muted)),
        if (button != null) ...[
          const SizedBox(height: 16),
          PrimaryButton(label: button!, icon: Icons.add, onPressed: onPressed),
        ],
      ],
    ),
  );
}

// ------------------------------------------------------------------- form

/// Add or edit a tenant. Same fields and order as the Rental Desk; the
/// TK2 look: floating labels, chips, everything missing turns red at once,
/// the button sits after the last field and scrolls with the page.
class Tk2TenantForm extends StatefulWidget {
  const Tk2TenantForm({required this.store, this.id, super.key});
  final Tk2Store store;
  final String? id;

  @override
  State<Tk2TenantForm> createState() => _Tk2TenantFormState();
}

class _Tk2TenantFormState extends State<Tk2TenantForm> {
  late final Tk2Tenant start = (widget.id == null ? null : widget.store.tenant(widget.id!)) ?? const Tk2Tenant(id: '', name: '', phone: '');
  late final name = TextEditingController(text: start.name);
  late final phone = TextEditingController(text: start.phone);
  late final budget = TextEditingController(text: start.budget > 0 ? '${start.budget}' : '');
  late final flexOther = TextEditingController(text: start.budgetFlex > 0 && !_flexSteps.contains(start.budgetFlex) ? '${start.budgetFlex}' : '');
  late final areas = TextEditingController(text: start.areas);
  late final email = TextEditingController(text: start.email);
  late final linkedin = TextEditingController(text: start.linkedin);
  late final otherAmount = TextEditingController(text: start.brokerageAmount > 0 ? '${start.brokerageAmount}' : '');
  late bool flexible = start.budgetFlex > 0;
  late int flex = start.budgetFlex;
  late bool flexTyped = start.budgetFlex > 0 && !_flexSteps.contains(start.budgetFlex);
  late String space = start.space;
  late String rooms = start.rooms;
  late String furnished = start.furnished;
  late String type = start.tenantType;
  late String moveIn = start.moveIn;
  late int people = start.people;
  late String work = start.work;
  late String food = start.food;
  late String pets = start.pets;
  late String brokerage = start.brokerage;
  final Set<String> missing = {};
  bool saving = false;

  static const _flexSteps = [2000, 5000, 10000, 15000, 20000];

  @override
  void dispose() {
    for (final c in [name, phone, budget, flexOther, areas, email, linkedin, otherAmount]) {
      c.dispose();
    }
    super.dispose();
  }

  int _num(TextEditingController c) => int.tryParse(c.text.replaceAll(RegExp(r'\D'), '')) ?? 0;

  Tk2Tenant _build() => start.copyWith(
    name: name.text.trim(),
    phone: phone.text.trim(),
    budget: _num(budget),
    budgetFlex: !flexible ? 0 : (flexTyped ? _num(flexOther) : flex),
    areas: areas.text.trim(),
    space: space,
    rooms: space == 'Entire home' ? rooms : '',
    furnished: furnished,
    tenantType: type,
    moveIn: moveIn,
    people: people,
    work: work,
    food: food,
    pets: pets,
    brokerage: brokerage,
    brokerageAmount: brokerage == 'other' ? _num(otherAmount) : 0,
    email: email.text.trim(),
    linkedin: linkedin.text.trim(),
  );

  Future<void> _save() async {
    FocusScope.of(context).unfocus();
    final t = _build();
    final dup = widget.store.tenants.where(
      (x) => x.id != t.id && x.phone.replaceAll(RegExp(r'\D'), '').endsWith(t.phone.replaceAll(RegExp(r'\D'), '')) && t.phone.replaceAll(RegExp(r'\D'), '').length >= 10,
    );
    setState(() {
      missing
        ..clear()
        ..addAll(t.missing);
      if (dup.isNotEmpty) missing.add('dup');
      if (brokerage == 'other' && _num(otherAmount) <= 0) missing.add('brokerage');
    });
    if (missing.isNotEmpty) return;
    setState(() => saving = true);
    final saved = await widget.store.saveTenant(t);
    if (!mounted) return;
    if (widget.id == null) {
      Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => Tk2TenantPage(store: widget.store, id: saved.id)));
    } else {
      Navigator.of(context).pop();
    }
  }

  Future<void> _pickMoveIn() async {
    final now = DateTime.now();
    final d = await showDatePicker(
      context: context,
      initialDate: DateTime.tryParse(moveIn) ?? now,
      firstDate: DateTime(now.year - 1),
      lastDate: DateTime(now.year + 2),
    );
    if (d == null) return;
    setState(() {
      moveIn = '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
      missing.remove('moveIn');
    });
  }

  @override
  Widget build(BuildContext context) => GestureDetector(
    onTap: () => FocusScope.of(context).unfocus(),
    child: Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            OnbHeader(title: widget.id == null ? 'Add tenant' : 'Edit tenant', onBack: () => Navigator.of(context).maybePop()),
            Expanded(
              child: OnbShadowBody(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(24, 24, 24, 32),
                  children: [
                    _section('Must fill'),
                    _text(name, 'Tenant name', Icons.person_outline, key: 'name', words: true),
                    if (missing.contains('name')) _needed('Type the name'),
                    const SizedBox(height: 12),
                    _text(phone, 'Contact number', Icons.call_outlined, key: 'phone', phone: true),
                    if (missing.contains('phone')) _needed('Type a 10-digit number'),
                    if (missing.contains('dup')) _needed('This number is already in your tenants'),
                    const SizedBox(height: 12),
                    _money(budget, 'Budget / month', key: 'budget'),
                    if (missing.contains('budget')) _needed('Type the budget'),
                    CheckboxListTile(
                      value: flexible,
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      controlAffinity: ListTileControlAffinity.leading,
                      title: const Text('Budget is adjustable', style: TextStyle(fontSize: 16, color: AppColors.heading)),
                      onChanged: (v) => setState(() {
                        flexible = v ?? false;
                        if (flexible && flex == 0 && !flexTyped) flex = 5000;
                      }),
                    ),
                    if (flexible) ...[
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final s in _flexSteps)
                            ChoiceChip(
                              label: Text('+ ${Tk2Store.money(s)}'),
                              selected: !flexTyped && flex == s,
                              onSelected: (_) => setState(() {
                                flex = s;
                                flexTyped = false;
                              }),
                            ),
                          ChoiceChip(label: const Text('Other'), selected: flexTyped, onSelected: (_) => setState(() => flexTyped = true)),
                        ],
                      ),
                      if (flexTyped) ...[const SizedBox(height: 12), _money(flexOther, 'Can go up by', key: 'flex')],
                    ],
                    const SizedBox(height: 12),
                    _text(areas, 'Preferred societies or areas', Icons.location_on_outlined, key: 'areas', words: true),
                    if (missing.contains('areas')) _needed('Type at least one area')
                    else _hint('Separate with commas, e.g. Gachibowli, My Home Avatar'),
                    const SizedBox(height: 20),
                    _chips('Home or room', Tk2Tenant.spaces, space, (v) => space = v, key: 'space'),
                    if (space == 'Entire home') ...[
                      const SizedBox(height: 20),
                      _chips('Rooms', Tk2Tenant.roomChoices, rooms, (v) => rooms = v, key: 'rooms'),
                    ],
                    const SizedBox(height: 20),
                    _chips('Furnished', Tk2Tenant.furnishedChoices, furnished, (v) => furnished = v, key: 'furnished'),
                    const SizedBox(height: 20),
                    _chips('Tenant type', Tk2Tenant.types, type, (v) => type = v, key: 'type'),
                    const SizedBox(height: 20),
                    _dateRow(),
                    if (missing.contains('moveIn')) _needed('Pick the move-in date'),
                    const SizedBox(height: 32),
                    _section('Who will live'),
                    _chips('People', [for (final p in Tk2Tenant.peopleChoices) p == 5 ? '5 or more' : '$p'], people == 0 ? '' : (people == 5 ? '5 or more' : '$people'), (v) => people = v == '5 or more' ? 5 : int.parse(v), optional: true),
                    const SizedBox(height: 20),
                    _chips('Work', Tk2Tenant.works, work, (v) => work = v, optional: true),
                    const SizedBox(height: 20),
                    _chips('Food', Tk2Tenant.foods, food, (v) => food = v, optional: true),
                    const SizedBox(height: 20),
                    _chips('Pets', const ['Has pets', 'No pets'], pets == 'yes' ? 'Has pets' : (pets == 'no' ? 'No pets' : ''), (v) => pets = v == 'Has pets' ? 'yes' : 'no', optional: true),
                    const SizedBox(height: 32),
                    _section('Only for you'),
                    _chips('Brokerage from tenant', Tk2Tenant.brokerages.values.toList(), Tk2Tenant.brokerages[brokerage] ?? '', (v) {
                      brokerage = Tk2Tenant.brokerages.entries.firstWhere((e) => e.value == v).key;
                    }, optional: true),
                    if (brokerage == 'other') ...[const SizedBox(height: 12), _money(otherAmount, 'Brokerage amount', key: 'brokerage')],
                    if (missing.contains('brokerage')) _needed('Type the amount'),
                    const SizedBox(height: 20),
                    TextField(
                      controller: email,
                      keyboardType: TextInputType.emailAddress,
                      decoration: const InputDecoration(labelText: 'Email (optional)', prefixIcon: Icon(Icons.mail_outline)),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: linkedin,
                      keyboardType: TextInputType.url,
                      decoration: const InputDecoration(labelText: 'LinkedIn profile (optional)', prefixIcon: Icon(Icons.link)),
                    ),
                    if (missing.isNotEmpty) ...[
                      const SizedBox(height: 16),
                      const Text('Fill the boxes in red', style: TextStyle(color: AppColors.error, fontSize: 14.5)),
                    ],
                    const SizedBox(height: 24),
                    PrimaryButton(label: widget.id == null ? 'Save tenant' : 'Save', icon: Icons.check, loading: saving, onPressed: saving ? null : _save),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    ),
  );

  Widget _section(String label) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: Text(
      label.toUpperCase(),
      style: const TextStyle(fontSize: 13, letterSpacing: 0.8, fontWeight: FontWeight.w700, color: AppColors.muted),
    ),
  );

  static final _redBorder = OutlineInputBorder(
    borderRadius: BorderRadius.circular(16),
    borderSide: const BorderSide(color: AppColors.error, width: 1.6),
  );

  Widget _needed(String text) => Padding(
    padding: const EdgeInsets.only(top: 6, left: 4),
    child: Text(text, style: const TextStyle(color: AppColors.error, fontSize: 14)),
  );

  Widget _hint(String text) => Padding(
    padding: const EdgeInsets.only(top: 6, left: 4),
    child: Text(text, style: const TextStyle(color: AppColors.muted, fontSize: 13.5)),
  );

  Widget _text(TextEditingController c, String label, IconData icon, {required String key, bool phone = false, bool words = false}) {
    final bad = missing.contains(key) || (key == 'phone' && missing.contains('dup'));
    return TextField(
      controller: c,
      keyboardType: phone ? TextInputType.phone : TextInputType.text,
      textCapitalization: words ? TextCapitalization.words : TextCapitalization.none,
      inputFormatters: phone ? [FilteringTextInputFormatter.allow(RegExp(r'[\d+ ]')), LengthLimitingTextInputFormatter(16)] : null,
      onChanged: (_) {
        if (bad) setState(() => missing.removeAll({key, if (key == 'phone') 'dup'}));
      },
      decoration: InputDecoration(labelText: label, prefixIcon: Icon(icon), enabledBorder: bad ? _redBorder : null, focusedBorder: bad ? _redBorder : null),
    );
  }

  Widget _money(TextEditingController c, String label, {required String key}) {
    final bad = missing.contains(key);
    return TextField(
      controller: c,
      keyboardType: TextInputType.number,
      inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(8)],
      onChanged: (_) {
        if (bad) setState(() => missing.remove(key));
      },
      decoration: InputDecoration(labelText: label, prefixText: '₹ ', enabledBorder: bad ? _redBorder : null, focusedBorder: bad ? _redBorder : null),
    );
  }

  /// A label and one-pick chips. Tapping the picked chip again clears an optional one.
  Widget _chips(String label, List<String> options, String value, void Function(String) onPick, {String? key, bool optional = false}) {
    final bad = key != null && missing.contains(key);
    return Container(
      padding: bad ? const EdgeInsets.all(12) : EdgeInsets.zero,
      decoration: bad ? BoxDecoration(borderRadius: BorderRadius.circular(16), border: Border.all(color: AppColors.error, width: 1.6)) : null,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading)),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final o in options)
                ChoiceChip(
                  label: Text(o),
                  selected: value == o,
                  onSelected: (_) => setState(() {
                    if (optional && value == o) {
                      _clear(label);
                    } else {
                      onPick(o);
                    }
                    if (key != null) missing.remove(key);
                  }),
                ),
            ],
          ),
          if (bad) const Padding(padding: EdgeInsets.only(top: 8), child: Text('Pick one', style: TextStyle(color: AppColors.error, fontSize: 14))),
        ],
      ),
    );
  }

  void _clear(String label) {
    switch (label) {
      case 'People':
        people = 0;
      case 'Work':
        work = '';
      case 'Food':
        food = '';
      case 'Pets':
        pets = '';
      case 'Brokerage from tenant':
        brokerage = '';
    }
  }

  Widget _dateRow() {
    final bad = missing.contains('moveIn');
    return Material(
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: bad ? AppColors.error : AppColors.border, width: bad ? 1.6 : 1),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: _pickMoveIn,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              const Icon(Icons.event_outlined, color: AppColors.primaryDark),
              const SizedBox(width: 12),
              const Expanded(child: Text('Move-in date', style: TextStyle(fontSize: 16, color: AppColors.heading))),
              Text(
                moveIn.isEmpty ? 'Pick' : tk2Date(moveIn),
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.primaryDark),
              ),
              const SizedBox(width: 4),
              const Icon(Icons.chevron_right, color: AppColors.muted),
            ],
          ),
        ),
      ),
    );
  }
}

// ------------------------------------------------------------ tenant page

/// One tenant: call, WhatsApp, status, next call, homes that suit (Share),
/// call notes and every detail.
class Tk2TenantPage extends StatefulWidget {
  const Tk2TenantPage({required this.store, required this.id, super.key});
  final Tk2Store store;
  final String id;

  @override
  State<Tk2TenantPage> createState() => _Tk2TenantPageState();
}

class _Tk2TenantPageState extends State<Tk2TenantPage> {
  final note = TextEditingController();

  @override
  void dispose() {
    note.dispose();
    super.dispose();
  }

  Tk2Store get store => widget.store;

  Future<void> _save(Tk2Tenant t) => store.saveTenant(t);

  Future<void> _followUp(Tk2Tenant t) async {
    final now = DateTime.now();
    final why = TextEditingController(text: t.followUpWhy);
    var day = DateTime.tryParse(t.followUp) ?? now.add(const Duration(days: 1));
    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      backgroundColor: Colors.white,
      builder: (sheet) => StatefulBuilder(
        builder: (sheet, setSheet) => Padding(
          padding: EdgeInsets.fromLTRB(24, 0, 24, 24 + MediaQuery.of(sheet).viewInsets.bottom),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              tk2SheetTitle('Next call', t.name),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final (label, days) in const [('Today', 0), ('Tomorrow', 1), ('In 3 days', 3), ('Next week', 7)])
                    ChoiceChip(
                      label: Text(label),
                      selected: DateUtils.isSameDay(day, now.add(Duration(days: days))),
                      onSelected: (_) => setSheet(() => day = now.add(Duration(days: days))),
                    ),
                  ActionChip(
                    avatar: const Icon(Icons.event_outlined, size: 18),
                    label: Text(tk2Day(day)),
                    onPressed: () async {
                      final d = await showDatePicker(context: sheet, initialDate: day, firstDate: DateTime(now.year, now.month, now.day), lastDate: DateTime(now.year + 1, 12, 31));
                      if (d != null) setSheet(() => day = d);
                    },
                  ),
                ],
              ),
              const SizedBox(height: 16),
              TextField(
                controller: why,
                textCapitalization: TextCapitalization.sentences,
                decoration: const InputDecoration(labelText: 'Why (optional)', hintText: 'e.g. Send new 2 BHK photos'),
              ),
              const SizedBox(height: 18),
              PrimaryButton(label: 'Save', icon: Icons.check, onPressed: () => Navigator.pop(sheet, true)),
              if (t.followUp.isNotEmpty)
                Center(child: TextButton(onPressed: () => Navigator.pop(sheet, false), child: const Text('No next call'))),
            ],
          ),
        ),
      ),
    );
    if (ok == null) return why.dispose();
    final iso = '${day.year}-${day.month.toString().padLeft(2, '0')}-${day.day.toString().padLeft(2, '0')}';
    await _save(t.copyWith(followUp: ok ? iso : '', followUpWhy: ok ? why.text.trim() : ''));
    why.dispose();
  }

  Future<void> _addNote(Tk2Tenant t) async {
    final text = note.text.trim();
    if (text.isEmpty) return;
    FocusScope.of(context).unfocus();
    note.clear();
    await _save(t.copyWith(notes: [...t.notes, (at: DateTime.now().millisecondsSinceEpoch, text: text)]));
  }

  Future<void> _remove(Tk2Tenant t) async {
    final yes = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: Text('Remove ${t.firstName}?'),
        content: const Text('Their details and notes are deleted from your phone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Keep')),
          TextButton(onPressed: () => Navigator.pop(d, true), child: const Text('Remove', style: TextStyle(color: AppColors.error))),
        ],
      ),
    );
    if (yes != true || !mounted) return;
    Navigator.of(context).pop();
    await store.removeTenant(t.id);
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final t = store.tenant(widget.id);
      if (t == null) {
        return Scaffold(
          appBar: AppBar(),
          body: const Center(child: Text('This tenant is not here any more.', style: TextStyle(fontSize: 16, color: AppColors.muted))),
        );
      }
      final homes = t.looking ? tk2MatchHomes(t, store) : const <Tk2Match>[];
      return GestureDetector(
        onTap: () => FocusScope.of(context).unfocus(),
        child: Scaffold(
          backgroundColor: Colors.white,
          body: SafeArea(
            bottom: false,
            child: Column(
              children: [
                OnbHeader(title: t.name, subtitle: t.phone, onBack: () => Navigator.of(context).maybePop()),
                Expanded(
                  child: OnbShadowBody(
                    child: ListView(
                      padding: const EdgeInsets.fromLTRB(24, 20, 24, 40),
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: FilledButton.icon(
                                style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                                onPressed: () => tk2Call(t.phone),
                                icon: const Icon(Icons.call),
                                label: const Text('Call'),
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: OutlinedButton.icon(
                                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                                onPressed: () => tk2WhatsApp(t.phone),
                                icon: tk2WhatsAppLogo(size: 20),
                                label: const Text('WhatsApp'),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 20),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            for (final (key, label) in const [('looking', 'Looking'), ('found', 'Found a home'), ('off', 'Not interested')])
                              ChoiceChip(label: Text(label), selected: t.status == key, onSelected: (_) => _save(t.copyWith(status: key))),
                          ],
                        ),
                        const SizedBox(height: 16),
                        if (t.looking) _followRow(t),
                        if (!t.complete) ...[
                          const SizedBox(height: 12),
                          _missingBox(t),
                        ],
                        if (t.looking) ...[
                          const SizedBox(height: 28),
                          _heading('Homes for ${t.firstName}', homes.isEmpty ? null : '${homes.length}'),
                          const SizedBox(height: 10),
                          if (!t.wholeHome)
                            const _Note('Matching works for an entire home. Rooms and beds come later.')
                          else if (homes.isEmpty)
                            _Note(
                              store.listings.where((l) => !l.sample).isEmpty
                                  ? 'Add your properties. Homes that suit ${t.firstName} show here.'
                                  : 'None of your homes suits ${t.firstName} yet. Check budget, rooms and move-in date.',
                            )
                          else
                            for (final m in homes) _HomeRow(store: store, tenant: t, match: m),
                        ],
                        const SizedBox(height: 28),
                        _heading('Call notes', null),
                        const SizedBox(height: 10),
                        TextField(
                          controller: note,
                          minLines: 1,
                          maxLines: 4,
                          textCapitalization: TextCapitalization.sentences,
                          decoration: InputDecoration(
                            labelText: 'What did ${t.firstName} say?',
                            suffixIcon: IconButton(tooltip: 'Add note', onPressed: () => _addNote(t), icon: const Icon(Icons.send_rounded)),
                          ),
                          onSubmitted: (_) => _addNote(t),
                        ),
                        for (final n in t.notes.reversed)
                          Padding(
                            padding: const EdgeInsets.only(top: 12),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  '${tk2Day(DateTime.fromMillisecondsSinceEpoch(n.at))} · ${tk2Time(DateTime.fromMillisecondsSinceEpoch(n.at))}',
                                  style: const TextStyle(fontSize: 13, color: AppColors.muted),
                                ),
                                const SizedBox(height: 2),
                                Text(n.text, style: const TextStyle(fontSize: 15.5, height: 22 / 15.5, color: AppColors.heading)),
                              ],
                            ),
                          ),
                        const SizedBox(height: 28),
                        Row(
                          children: [
                            Expanded(child: _heading('Details', null)),
                            TextButton.icon(onPressed: () => openTk2TenantForm(context, store, id: t.id), icon: const Icon(Icons.edit_outlined, size: 18), label: const Text('Edit')),
                          ],
                        ),
                        const SizedBox(height: 6),
                        _details(t),
                        const SizedBox(height: 28),
                        Center(
                          child: TextButton(onPressed: () => _remove(t), child: const Text('Remove tenant', style: TextStyle(color: AppColors.error))),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      );
    },
  );

  Widget _heading(String text, String? count) => Row(
    children: [
      Expanded(
        child: Text(text, style: const TextStyle(fontSize: 18, height: 24 / 18, fontWeight: FontWeight.w600, color: AppColors.heading)),
      ),
      if (count != null) Text(count, style: const TextStyle(fontSize: 15, color: AppColors.muted)),
    ],
  );

  Widget _followRow(Tk2Tenant t) {
    final due = t.followUpDue(DateTime.now());
    final day = DateTime.tryParse(t.followUp);
    return Material(
      color: due ? AppColors.warningSoft : Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: due ? AppColors.warning : AppColors.border),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => _followUp(t),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Icon(Icons.alarm_outlined, color: due ? AppColors.warning : AppColors.primaryDark),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      day == null ? 'Set next call' : 'Next call: ${tk2Day(day)}',
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
                    ),
                    if (t.followUpWhy.isNotEmpty) Text(t.followUpWhy, style: const TextStyle(fontSize: 14.5, color: AppColors.muted)),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right, color: AppColors.muted),
            ],
          ),
        ),
      ),
    );
  }

  Widget _missingBox(Tk2Tenant t) {
    const names = {
      'name': 'name',
      'phone': 'number',
      'budget': 'budget',
      'areas': 'areas',
      'space': 'home or room',
      'rooms': 'rooms',
      'furnished': 'furnished',
      'type': 'tenant type',
      'moveIn': 'move-in date',
    };
    return Material(
      color: AppColors.errorSoft,
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => openTk2TenantForm(context, store, id: t.id),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              const Icon(Icons.edit_note, color: AppColors.error),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  'Ask ${t.firstName}: ${[for (final k in t.missing) names[k]].join(', ')}',
                  style: const TextStyle(fontSize: 15, color: AppColors.heading),
                ),
              ),
              const Icon(Icons.chevron_right, color: AppColors.muted),
            ],
          ),
        ),
      ),
    );
  }

  Widget _details(Tk2Tenant t) {
    final rows = <(String, String)>[
      ('Budget', t.budget > 0 ? '${Tk2Store.money(t.budget)}${t.budgetFlex > 0 ? ' (can go + ${Tk2Store.money(t.budgetFlex)})' : ''}' : '—'),
      ('Areas', t.areas.isEmpty ? '—' : t.areas),
      ('Home or room', t.space.isEmpty ? '—' : t.space),
      if (t.wholeHome) ('Rooms', t.rooms.isEmpty ? '—' : t.rooms),
      ('Furnished', t.furnished.isEmpty ? '—' : t.furnished),
      ('Tenant type', t.tenantType.isEmpty ? '—' : t.tenantType),
      ('Move-in', t.moveIn.isEmpty ? '—' : tk2Date(t.moveIn)),
      if (t.people > 0) ('People', t.people == 5 ? '5 or more' : '${t.people}'),
      if (t.work.isNotEmpty) ('Work', t.work),
      if (t.food.isNotEmpty) ('Food', t.food),
      if (t.pets.isNotEmpty) ('Pets', t.pets == 'yes' ? 'Has pets' : 'No pets'),
      if (t.brokerage.isNotEmpty) ('Brokerage', t.brokerage == 'other' ? Tk2Store.money(t.brokerageAmount) : Tk2Tenant.brokerages[t.brokerage]!),
      if (t.email.isNotEmpty) ('Email', t.email),
      if (t.linkedin.isNotEmpty) ('LinkedIn', t.linkedin),
    ];
    return Column(
      children: [
        for (final (k, v) in rows)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 7),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(width: 120, child: Text(k, style: const TextStyle(fontSize: 15, color: AppColors.muted))),
                Expanded(child: Text(v, style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.heading))),
              ],
            ),
          ),
      ],
    );
  }
}

class _Note extends StatelessWidget {
  const _Note(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(color: AppColors.surfaceMuted, borderRadius: BorderRadius.circular(16)),
    child: Text(text, style: const TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.muted)),
  );
}

/// A home that suits the tenant: title, rent, what to check, Share.
class _HomeRow extends StatelessWidget {
  const _HomeRow({required this.store, required this.tenant, required this.match});
  final Tk2Store store;
  final Tk2Tenant tenant;
  final Tk2Match match;

  @override
  Widget build(BuildContext context) {
    final l = match.listing;
    final sent = tenant.shared.contains(l.id);
    final cost = l.rent + (l.maintenanceIncluded ? 0 : l.maintenance);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: Colors.white,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: AppColors.border),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () => context.push('/p/${l.id}?d=b'),
          child: Padding(
            padding: const EdgeInsets.fromLTRB(14, 12, 10, 12),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${l.property.rooms} · ${Tk2Store.money(cost)}',
                        style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w700, color: AppColors.heading),
                      ),
                      Text(
                        [l.society, l.locality].where((s) => s.trim().isNotEmpty).join(', '),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(fontSize: 14.5, color: AppColors.muted),
                      ),
                      if (sent || match.areaMatch || match.confirm.isNotEmpty) ...[
                        const SizedBox(height: 6),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: [
                            if (sent) const Tk2Pill('Sent', kind: 'ok', icon: Icons.check),
                            if (match.areaMatch) const Tk2Pill('Their area', kind: 'info'),
                            for (final c in match.confirm) Tk2Pill(c, kind: 'wait'),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                sent
                    ? OutlinedButton(
                        onPressed: () => showTk2Send(context, store, l, to: (name: tenant.name, phone: tenant.phone, email: tenant.email)),
                        child: const Text('Again'),
                      )
                    : FilledButton.icon(
                        onPressed: () => showTk2Send(context, store, l, to: (name: tenant.name, phone: tenant.phone, email: tenant.email)),
                        icon: const Icon(Icons.send_rounded, size: 18),
                        label: const Text('Share'),
                      ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
