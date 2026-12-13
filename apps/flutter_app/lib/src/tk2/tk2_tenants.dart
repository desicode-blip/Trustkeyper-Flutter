import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../features/auth/presentation/approved_auth_widgets.dart';
import 'tk2_assistant.dart';
import 'tk2_invite.dart';
import 'tk2_link.dart';
import 'tk2_places.dart';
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
/// Edit opens the form; a new tenant first asks "Add details myself" or
/// "Send link to tenant" (like Add property's owner link).
void openTk2TenantForm(BuildContext context, Tk2Store store, {String? id}) =>
    _open(context, id == null ? Tk2TenantAddChoice(store: store) : Tk2TenantForm(store: store, id: id));

/// "Send link to tenant" (new tenant, or Send again): opens the link in the
/// way the broker picks and keeps the tenant waiting for their answers.
/// With the server on, the answers land on the tenant by themselves.
/// Returns the saved tenant, or null when nothing was sent.
Future<Tk2Tenant?> tk2SendTenantLink(BuildContext context, Tk2Store store, Tk2Tenant t) async {
  final first = t.name == t.phone ? '' : t.firstName;
  final via = await tk2PickVia(context, title: 'Send to ${first.isEmpty ? t.phone : first}', phone: t.phone);
  if (via == null || !context.mounted) return null;
  var linkId = t.linkWaiting ? t.linkId : '';
  try {
    if (linkId.isEmpty && store.sync != null) linkId = await store.sync!.tenantLink(name: first.isEmpty ? '' : t.name, phone: t.phone);
  } catch (_) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(behavior: SnackBarBehavior.floating, content: Text('No internet. Try again.')));
    }
    return null;
  }
  final text = [
    'Hi${first.isEmpty ? '' : ' $first'}, tell me what home you need here. It takes a minute, and I will send you homes that match:',
    tk2TenantFormLink(first.isEmpty ? '' : t.name, store.brokerName, store.brokerPhone, t.phone, linkId),
    if (store.brokerName.isNotEmpty) '– ${store.brokerName}',
  ].join('\n');
  if (!context.mounted) return null;
  var opened = false;
  try {
    opened = await tk2OpenVia(context, via, phone: t.phone, text: text, subject: 'Your home search');
  } catch (_) {}
  if (!context.mounted) return null;
  if (!opened) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(behavior: SnackBarBehavior.floating, content: Text('${tk2ViaName(via)} did not open. Try another way.')));
    return null;
  }
  final now = DateTime.now().millisecondsSinceEpoch;
  return store.saveTenant(
    t.copyWith(
      linkId: linkId,
      linkWaiting: true,
      linkSentAt: now,
      notes: [...t.notes, (at: now, text: t.linkWaiting ? 'Sent the home search link again' : 'Sent the link to fill their home search')],
    ),
  );
}

/// Add tenant, first screen: fill it yourself or let the tenant fill it.
class Tk2TenantAddChoice extends StatefulWidget {
  const Tk2TenantAddChoice({required this.store, super.key});
  final Tk2Store store;

  @override
  State<Tk2TenantAddChoice> createState() => _Tk2TenantAddChoiceState();
}

class _Tk2TenantAddChoiceState extends State<Tk2TenantAddChoice> {
  String way = 'manual';
  final name = TextEditingController();
  final phone = TextEditingController();
  String dial = '+91';
  String? phoneError;
  bool sending = false;

  @override
  void dispose() {
    name.dispose();
    phone.dispose();
    super.dispose();
  }

  Future<void> _next() async {
    final store = widget.store;
    if (way == 'manual') {
      Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => Tk2TenantForm(store: store)));
      return;
    }
    final digits = phone.text.replaceAll(RegExp(r'\D'), '');
    if (!PhoneCountry.valid(dial, digits)) {
      setState(() => phoneError = dial == '+91' ? 'Enter a valid 10-digit mobile number' : 'Enter a valid phone number');
      return;
    }
    FocusScope.of(context).unfocus();
    final number = PhoneCountry.format(dial, digits);
    final who = name.text.trim();
    final dup = store.tenants.where((t) => t.phone.replaceAll(RegExp(r'\D'), '').endsWith(digits)).firstOrNull;
    if (dup != null) {
      setState(() => phoneError = '${dup.name} already has this number in your tenants');
      return;
    }
    setState(() => sending = true);
    final sent = await tk2SendTenantLink(context, store, Tk2Tenant(id: '', name: who.isEmpty ? number : who, phone: number));
    if (!mounted) return;
    setState(() => sending = false);
    if (sent == null) return;
    Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => Tk2TenantPage(store: store, id: sent.id)));
  }

  Widget _option(String key, IconData icon, String title, String sub, {bool recommended = false}) {
    final on = way == key;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Material(
        color: on ? AppColors.primarySoft : Colors.white,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(color: on ? AppColors.primary : AppColors.border, width: on ? 1.6 : 1),
        ),
        child: InkWell(
          key: ValueKey('add-tenant-$key'),
          borderRadius: BorderRadius.circular(16),
          onTap: () => setState(() {
            way = key;
            phoneError = null;
          }),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Icon(icon, size: 28, color: AppColors.primaryDark),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading)),
                      const SizedBox(height: 2),
                      Text(sub, style: const TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted)),
                      if (recommended) ...[const SizedBox(height: 6), const Tk2Pill('Quickest on a call', kind: 'ok')],
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                Icon(on ? Icons.radio_button_checked : Icons.radio_button_unchecked, color: on ? AppColors.primary : AppColors.muted),
              ],
            ),
          ),
        ),
      ),
    );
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
            OnbHeader(title: 'Add tenant', subtitle: 'How do you want to add them?', onBack: () => Navigator.of(context).maybePop()),
            Expanded(
              child: OnbShadowBody(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(24, 20, 24, 40),
                  children: [
                    _option('manual', Icons.edit_note, 'Add details myself', 'Fill it in, or let the assistant listen to your call.', recommended: true),
                    _option('link', Icons.send_outlined, 'Send link to tenant', 'They fill their own home search and send it back to you.'),
                    AnimatedSize(
                      duration: const Duration(milliseconds: 220),
                      curve: Curves.easeOutCubic,
                      child: way == 'link'
                          ? Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                const SizedBox(height: 8),
                                ApprovedPhoneField(controller: phone, error: phoneError, dialCode: dial, onDialCodeChanged: (c) => setState(() => dial = c)),
                                const SizedBox(height: 12),
                                TextField(
                                  controller: name,
                                  textCapitalization: TextCapitalization.words,
                                  decoration: const InputDecoration(labelText: 'Name (optional)', prefixIcon: Icon(Icons.person_outline)),
                                ),
                              ],
                            )
                          : const SizedBox(width: double.infinity),
                    ),
                    const SizedBox(height: 24),
                    PrimaryButton(
                      key: const ValueKey('add-tenant-next'),
                      label: way == 'manual' ? 'Next' : 'Send link',
                      icon: way == 'manual' ? Icons.chevron_right : Icons.send_outlined,
                      loading: sending,
                      onPressed: sending ? null : _next,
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
}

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
                          if (t.linkWaiting) const Tk2Pill('Waiting for their details', kind: 'wait', icon: Icons.schedule)
                          else if (t.looking && !t.complete) const Tk2Pill('Details missing', kind: 'need'),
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
  final areaInput = TextEditingController();
  final areaFocus = FocusNode();
  late final List<String> areas = [for (final a in start.areas.split(',')) if (a.trim().isNotEmpty) a.trim()];
  late final email = TextEditingController(text: start.email);
  late final linkedin = TextEditingController(text: start.linkedin);
  late final otherAmount = TextEditingController(text: start.brokerageAmount > 0 ? '${start.brokerageAmount}' : '');
  late bool flexible = start.budgetFlex > 0;
  late int flex = start.budgetFlex;
  late bool flexTyped = start.budgetFlex > 0 && !_flexSteps.contains(start.budgetFlex);
  late final Set<String> spaces = {...start.spaceList};
  late final Set<String> roomSet = {...start.roomList};
  late final Set<String> furnishedSet = {...start.furnishedList};
  late String type = start.tenantType;
  late String moveIn = start.moveIn;
  late int people = start.people;
  late String work = start.work;
  late String food = start.food;
  late String pets = start.pets;
  late String brokerage = start.brokerage;
  final Set<String> missing = {};
  bool saving = false;

  /// 0 tenant and budget · 1 the home they want · 2 good to have.
  int step = 0;
  static const _titles = ['Tenant and budget', 'The home they want', 'Good to have'];
  static const _stepKeys = [
    {'name', 'phone', 'dup', 'budget', 'areas'},
    {'space', 'rooms', 'furnished', 'type', 'moveIn'},
    {'brokerage'},
  ];

  // Call assistant.
  bool assistant = false;
  String listenStatus = 'starting';
  String heardFinal = '';
  String heardLive = '';
  final List<String> filled = [];
  StreamSubscription<Tk2ListenEvent>? _listen;

  /// Boxes the agent typed or picked: the assistant never overwrites them.
  final Set<String> _touched = {};

  static const _flexSteps = [2000, 5000, 10000, 15000, 20000];

  @override
  void dispose() {
    for (final c in [name, phone, budget, flexOther, areaInput, email, linkedin, otherAmount]) {
      c.dispose();
    }
    areaFocus.dispose();
    _listen?.cancel();
    if (assistant) Tk2Listener.stop();
    super.dispose();
  }

  int _num(TextEditingController c) => int.tryParse(c.text.replaceAll(RegExp(r'\D'), '')) ?? 0;

  Tk2Tenant _build() => start.copyWith(
    name: name.text.trim(),
    phone: phone.text.trim(),
    budget: _num(budget),
    budgetFlex: !flexible ? 0 : (flexTyped ? _num(flexOther) : flex),
    areas: [...areas, if (areaInput.text.trim().isNotEmpty) areaInput.text.trim()].join(', '),
    space: _ordered(spaces, Tk2Tenant.spaces),
    rooms: spaces.contains('Entire home') ? _ordered(roomSet, Tk2Tenant.roomChoices) : '',
    furnished: _ordered(furnishedSet, Tk2Tenant.furnishedChoices),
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

  /// Everything missing, as keys ('name', 'dup', 'brokerage', …).
  Set<String> _missingAll(Tk2Tenant t) {
    final dup = widget.store.tenants.where(
      (x) => x.id != t.id && x.phone.replaceAll(RegExp(r'\D'), '').endsWith(t.phone.replaceAll(RegExp(r'\D'), '')) && t.phone.replaceAll(RegExp(r'\D'), '').length >= 10,
    );
    return {...t.missing, if (dup.isNotEmpty) 'dup', if (brokerage == 'other' && _num(otherAmount) <= 0) 'brokerage'};
  }

  /// Next: checks only this screen's boxes, all at once, in red.
  void _next() {
    FocusScope.of(context).unfocus();
    final bad = _missingAll(_build()).intersection(_stepKeys[step]);
    setState(() {
      missing
        ..clear()
        ..addAll(bad);
      if (bad.isEmpty) step++;
    });
  }

  void _back() {
    if (step == 0) {
      Navigator.of(context).maybePop();
      return;
    }
    setState(() {
      missing.clear();
      step--;
    });
  }

  Future<void> _save() async {
    FocusScope.of(context).unfocus();
    final t = _build();
    final all = _missingAll(t);
    if (all.isNotEmpty) {
      // Go back to the first screen with a box to fill.
      final at = [0, 1, 2].firstWhere((i) => all.intersection(_stepKeys[i]).isNotEmpty);
      setState(() {
        step = at;
        missing
          ..clear()
          ..addAll(all.intersection(_stepKeys[at]));
      });
      return;
    }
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
      _touched.add('moveIn');
    });
  }

  // ---- call assistant

  Future<void> _setAssistant(bool on) async {
    if (!on) {
      await _stopListening();
      setState(() => assistant = false);
      return;
    }
    setState(() {
      assistant = true;
      listenStatus = 'starting';
    });
    final stream = await Tk2Listener.start();
    if (!mounted) return;
    if (stream == null) {
      setState(() => listenStatus = 'unavailable');
      return;
    }
    _listen = stream.listen((e) {
      if (!mounted) return;
      setState(() {
        if (e.status.isNotEmpty) {
          listenStatus = e.status.startsWith('error') ? 'unavailable' : e.status;
        }
        if (e.text.isNotEmpty) {
          if (e.final_) {
            heardFinal = '$heardFinal ${e.text}'.trim();
            heardLive = '';
          } else {
            heardLive = e.text;
          }
          _apply(tk2ExtractTenant('$heardFinal $heardLive'));
        }
      });
      if (e.file.isNotEmpty) {
        Tk2CallQueue.add(file: e.file, transcript: heardFinal, tenantName: name.text.trim());
      }
    });
  }

  Future<void> _stopListening() async {
    await Tk2Listener.stop();
    await _listen?.cancel();
    _listen = null;
    if (mounted && assistant) setState(() => listenStatus = 'stopped');
  }

  Future<void> _paste() async {
    final c = TextEditingController();
    final text = await showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      backgroundColor: Colors.white,
      builder: (sheet) => Padding(
        padding: EdgeInsets.fromLTRB(24, 0, 24, 16 + MediaQuery.of(sheet).viewInsets.bottom),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('What was said', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.heading)),
            const SizedBox(height: 6),
            const Text('Type or paste the call notes, in any mix of English, Hindi or Telugu.', style: TextStyle(fontSize: 15, color: AppColors.muted)),
            const SizedBox(height: 12),
            TextField(
              key: const ValueKey('assistant-text'),
              controller: c,
              autofocus: true,
              minLines: 4,
              maxLines: 8,
              decoration: const InputDecoration(hintText: 'e.g. Ravi, 2 BHK in Kondapur, budget 30 thousand, family, from next month'),
            ),
            const SizedBox(height: 12),
            PrimaryButton(label: 'Fill the boxes', icon: Icons.auto_fix_high, onPressed: () => Navigator.pop(sheet, c.text)),
          ],
        ),
      ),
    );
    // Not disposed here: the sheet still animates out with it (it is freed with the sheet).
    if (text == null || text.trim().isEmpty || !mounted) return;
    setState(() {
      heardFinal = '$heardFinal ${text.trim()}'.trim();
      _apply(tk2ExtractTenant(heardFinal));
    });
  }

  /// Fills empty boxes from what was heard. Boxes the agent touched stay.
  void _apply(Tk2Heard h) {
    void put(String key, String label, bool empty, void Function() set) {
      if (_touched.contains(key) || !empty) return;
      set();
      missing.remove(key);
      if (!filled.contains(label)) filled.add(label);
    }

    if (h.name != null) put('name', 'Name', name.text.trim().isEmpty, () => name.text = h.name!);
    if (h.phone != null) put('phone', 'Number', phone.text.trim().isEmpty, () => phone.text = h.phone!);
    if (h.budget != null) put('budget', 'Budget', budget.text.trim().isEmpty, () => budget.text = '${h.budget}');
    if (h.budgetFlex != null) {
      put('flex', 'Adjustable budget', !flexible, () {
        flexible = true;
        flexTyped = !_flexSteps.contains(h.budgetFlex);
        flex = h.budgetFlex!;
        if (flexTyped) flexOther.text = '${h.budgetFlex}';
      });
    }
    for (final a in h.areas) {
      if (!_touched.contains('areas') && !areas.any((x) => x.toLowerCase() == a.toLowerCase())) {
        areas.add(a);
        missing.remove('areas');
        if (!filled.contains('Areas')) filled.add('Areas');
      }
    }
    // Several picks arrive as "2 BHK, 3 BHK" (the tenant's own form).
    if (h.space != null) put('space', 'Home or room', spaces.isEmpty, () => spaces.addAll(Tk2Tenant.split(h.space!)));
    if (h.rooms != null) put('rooms', 'BHK', roomSet.isEmpty, () => roomSet.addAll(Tk2Tenant.split(h.rooms!)));
    if (h.furnished != null) put('furnished', 'Furnished', furnishedSet.isEmpty, () => furnishedSet.addAll(Tk2Tenant.split(h.furnished!)));
    if (h.tenantType != null) put('type', 'Tenant type', type.isEmpty, () => type = h.tenantType!);
    if (h.moveIn != null) put('moveIn', 'Move-in', moveIn.isEmpty, () => moveIn = h.moveIn!);
    if (h.people != null) put('people', 'People', people == 0, () => people = h.people!);
    if (h.work != null) put('work', 'Work', work.isEmpty, () => work = h.work!);
    if (h.food != null) put('food', 'Food', food.isEmpty, () => food = h.food!);
    if (h.pets != null) put('pets', 'Pets', pets.isEmpty, () => pets = h.pets!);
  }

  // ---- areas: suggestions from the 3rd letter, many can be picked

  void _addArea(String v) {
    final a = v.trim();
    if (a.isEmpty) return;
    setState(() {
      if (!areas.any((x) => x.toLowerCase() == a.toLowerCase())) areas.add(a);
      areaInput.clear();
      missing.remove('areas');
      _touched.add('areas');
    });
  }

  Widget _areaPicker() {
    final bad = missing.contains('areas');
    final typed = areaInput.text.trim();
    final suggestions = tk2PlaceSuggestions(typed, widget.store, picked: areas);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TextField(
          key: const ValueKey('field-areas'),
          controller: areaInput,
          focusNode: areaFocus,
          textCapitalization: TextCapitalization.words,
          textInputAction: TextInputAction.done,
          onChanged: (_) => setState(() {}),
          onSubmitted: (v) {
            _addArea(v);
            areaFocus.requestFocus();
          },
          decoration: InputDecoration(
            labelText: 'Preferred societies or areas',
            prefixIcon: const Icon(Icons.location_on_outlined),
            enabledBorder: bad ? _redBorder : null,
            focusedBorder: bad ? _redBorder : null,
          ),
        ),
        if (suggestions.isNotEmpty || typed.length >= 3)
          Container(
            key: const ValueKey('area-suggestions'),
            margin: const EdgeInsets.only(top: 6),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppColors.border),
            ),
            child: Column(
              children: [
                for (final sug in suggestions)
                  ListTile(
                    dense: true,
                    leading: const Icon(Icons.place_outlined, size: 20),
                    title: Text(sug, style: const TextStyle(fontSize: 15.5)),
                    onTap: () => _addArea(sug),
                  ),
                if (typed.length >= 3 && !suggestions.any((x) => x.toLowerCase() == typed.toLowerCase()))
                  ListTile(
                    dense: true,
                    leading: const Icon(Icons.add, size: 20),
                    title: Text('Add "$typed"', style: const TextStyle(fontSize: 15.5)),
                    onTap: () => _addArea(typed),
                  ),
              ],
            ),
          ),
        if (areas.isNotEmpty) ...[
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final a in areas)
                InputChip(
                  label: Text(a),
                  onDeleted: () => setState(() {
                    areas.remove(a);
                    _touched.add('areas');
                  }),
                ),
            ],
          ),
        ],
        if (bad) _needed('Add at least one area') else if (areas.isEmpty) _hint('Type 3 letters to see suggestions. Add as many as you like.'),
      ],
    );
  }

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: step == 0,
    onPopInvokedWithResult: (didPop, _) {
      if (!didPop) _back();
    },
    child: Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            OnbHeader(
              title: step == 0 ? (widget.id == null ? 'Add tenant' : 'Edit tenant') : _titles[step],
              subtitle: step == 0 ? _titles[0] : null,
              onBack: _back,
              trailing: Tk2AssistantToggle(on: assistant, onChanged: _setAssistant),
            ),
            Expanded(
              child: OnbShadowBody(
                child: ListView(
                  key: ValueKey('tenant-step-$step'),
                  padding: const EdgeInsets.fromLTRB(24, 24, 24, 32),
                  children: [
                    if (assistant)
                      Tk2AssistantPanel(
                        status: listenStatus,
                        words: '$heardFinal $heardLive'.trim(),
                        filled: filled,
                        onPaste: _paste,
                        onStop: _stopListening,
                      ),
                    ...switch (step) {
                      0 => _stepOne(),
                      1 => _stepTwo(),
                      _ => _stepThree(),
                    },
                    if (missing.isNotEmpty) ...[
                      const SizedBox(height: 16),
                      const Text('Fill the boxes in red', style: TextStyle(color: AppColors.error, fontSize: 14.5)),
                    ],
                    const SizedBox(height: 24),
                    if (step < 2)
                      PrimaryButton(key: const ValueKey('tenant-next'), label: 'Next', icon: Icons.chevron_right, onPressed: _next)
                    else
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

  List<Widget> _stepOne() => [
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
        _touched.add('flex');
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
    _areaPicker(),
  ];

  List<Widget> _stepTwo() => [
    _multiChips('Home or room', Tk2Tenant.spaces, spaces, key: 'space'),
    if (spaces.contains('Entire home')) ...[
      const SizedBox(height: 20),
      _multiChips('BHK', Tk2Tenant.roomChoices, roomSet, key: 'rooms'),
    ],
    const SizedBox(height: 20),
    _multiChips('Furnished', Tk2Tenant.furnishedChoices, furnishedSet, key: 'furnished', any: 'Any'),
    const SizedBox(height: 20),
    _chips('Tenant type', Tk2Tenant.types, type, (v) => type = v, key: 'type'),
    const SizedBox(height: 20),
    _dateRow(),
    if (missing.contains('moveIn')) _needed('Pick the move-in date'),
  ];

  List<Widget> _stepThree() => [
    _hint('All optional. Save now or add what you know.'),
    const SizedBox(height: 16),
    _section('Who will live'),
    _chips('People', [for (final p in Tk2Tenant.peopleChoices) p == 5 ? '5 or more' : '$p'], people == 0 ? '' : (people == 5 ? '5 or more' : '$people'), (v) => people = v == '5 or more' ? 5 : int.parse(v), optional: true, key: 'people'),
    const SizedBox(height: 20),
    _chips('Work', Tk2Tenant.works, work, (v) => work = v, optional: true, key: 'work'),
    const SizedBox(height: 20),
    _chips('Food', Tk2Tenant.foods, food, (v) => food = v, optional: true, key: 'food'),
    const SizedBox(height: 20),
    _chips('Pets', const ['Has pets', 'No pets'], pets == 'yes' ? 'Has pets' : (pets == 'no' ? 'No pets' : ''), (v) => pets = v == 'Has pets' ? 'yes' : 'no', optional: true, key: 'pets'),
    const SizedBox(height: 32),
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
  ];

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
        _touched.add(key);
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
        _touched.add(key);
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
                    if (key != null) _touched.add(key);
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

  static String _ordered(Set<String> picked, List<String> order) => [for (final o in order) if (picked.contains(o)) o].join(', ');

  /// A label and chips where several can be picked ("Pick one or more").
  /// [any] (e.g. "Any") clears the others, and picking another clears it.
  Widget _multiChips(String label, List<String> options, Set<String> picked, {required String key, String? any}) {
    final bad = missing.contains(key);
    return Container(
      padding: bad ? const EdgeInsets.all(12) : EdgeInsets.zero,
      decoration: bad ? BoxDecoration(borderRadius: BorderRadius.circular(16), border: Border.all(color: AppColors.error, width: 1.6)) : null,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading)),
          const SizedBox(height: 2),
          const Text('Pick one or more', style: TextStyle(fontSize: 13.5, color: AppColors.muted)),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final o in options)
                FilterChip(
                  label: Text(o),
                  selected: picked.contains(o),
                  onSelected: (on) => setState(() {
                    _touched.add(key);
                    if (!on) {
                      picked.remove(o);
                    } else if (o == any) {
                      picked
                        ..clear()
                        ..add(o);
                    } else {
                      if (any != null) picked.remove(any);
                      picked.add(o);
                    }
                    missing.remove(key);
                  }),
                ),
            ],
          ),
          if (bad) const Padding(padding: EdgeInsets.only(top: 8), child: Text('Pick at least one', style: TextStyle(color: AppColors.error, fontSize: 14))),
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

  /// Rebuilds the Status dropdown when its questions are cancelled.
  int _statusTry = 0;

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

  /// WhatsApp chat with the tenant. When WhatsApp Business is on the phone
  /// too, ask which one.
  Future<void> _whatsApp(Tk2Tenant t) async {
    final via = await tk2HasWhatsAppBusiness() && mounted
        ? await tk2PickVia(context, title: 'WhatsApp ${t.firstName}', phone: t.phone, whatsappOnly: true)
        : 'whatsapp';
    if (via == null || !mounted) return;
    try {
      await tk2OpenVia(context, via, phone: t.phone, text: '');
    } catch (_) {
      await tk2WhatsApp(t.phone);
    }
  }

  /// "Send properties": tick several homes (ones that suit first), one message.
  Future<void> _sendProperties(Tk2Tenant t, List<Tk2Match> homes) async {
    final suits = {for (final m in homes) m.listing.id};
    final all = [
      for (final m in homes) m.listing,
      for (final l in store.listings)
        if (!l.sample && store.isActive(l.id) && !suits.contains(l.id)) l,
    ];
    if (all.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(behavior: SnackBarBehavior.floating, content: Text('Add a property first, then send it here.')));
      return;
    }
    final picked = <String>{for (final m in homes.take(3)) if (!t.shared.contains(m.listing.id)) m.listing.id};
    final chosen = await showModalBottomSheet<List<Tk2Listing>>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      backgroundColor: Colors.white,
      builder: (sheet) => StatefulBuilder(
        builder: (sheet, setSheet) => SafeArea(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxHeight: MediaQuery.of(sheet).size.height * 0.85),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 24),
                  child: tk2SheetTitle('Send properties', 'Pick homes for ${t.firstName}. They go in one message.'),
                ),
                Flexible(
                  child: ListView(
                    shrinkWrap: true,
                    padding: const EdgeInsets.symmetric(horizontal: 24),
                    children: [
                      for (final l in all)
                        tk2SheetRow(
                          key: ValueKey('pick-home-${l.id}'),
                          on: picked.contains(l.id),
                          leading: Icon(Icons.home_outlined, size: 28, color: suits.contains(l.id) ? AppColors.primaryDark : AppColors.muted),
                          title: l.publicTitle,
                          sub: [
                            if (suits.contains(l.id)) 'Suits ${t.firstName}',
                            if (t.shared.contains(l.id)) 'Sent before',
                            if (l.hasRent) Tk2Store.money(l.rent),
                          ].join(' · '),
                          trailing: IgnorePointer(child: Checkbox(value: picked.contains(l.id), onChanged: (_) {})),
                          onTap: () => setSheet(() => picked.contains(l.id) ? picked.remove(l.id) : picked.add(l.id)),
                        ),
                    ],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(24, 8, 24, 16),
                  child: PrimaryButton(
                    key: const ValueKey('send-homes'),
                    label: picked.isEmpty ? 'Pick at least one home' : 'Send ${picked.length} ${picked.length == 1 ? 'home' : 'homes'}',
                    icon: Icons.send_rounded,
                    onPressed: picked.isEmpty ? null : () => Navigator.pop(sheet, [for (final l in all) if (picked.contains(l.id)) l]),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    if (chosen == null || chosen.isEmpty || !mounted) return;
    await tk2SendHomes(context, store, chosen, (name: t.name, phone: t.phone, email: t.email));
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
                        // Link sent: their details (still empty) come first, with the wait.
                        if (t.linkWaiting) ...[
                          _waiting(t),
                          const SizedBox(height: 28),
                        ],
                        // Main job on this page: send homes. Call and WhatsApp come second.
                        FilledButton.icon(
                          key: const ValueKey('send-properties'),
                          style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56), textStyle: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
                          onPressed: () => _sendProperties(t, homes),
                          icon: const Icon(Icons.send_rounded),
                          label: const Text('Send properties'),
                        ),
                        const SizedBox(height: 10),
                        Row(
                          children: [
                            Expanded(
                              child: OutlinedButton.icon(
                                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                                onPressed: () => tk2Call(t.phone),
                                icon: const Icon(Icons.call_outlined),
                                label: const Text('Call'),
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: OutlinedButton.icon(
                                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                                onPressed: () => _whatsApp(t),
                                icon: tk2WhatsAppLogo(size: 20),
                                label: const Text('WhatsApp'),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 20),
                        _statusField(t),
                        if (!t.looking) ...[
                          const SizedBox(height: 12),
                          _closedBox(t),
                        ],
                        const SizedBox(height: 16),
                        if (t.looking || t.followUp.isNotEmpty) _followRow(t),
                        if (!t.complete && !t.linkWaiting && t.looking) ...[
                          const SizedBox(height: 12),
                          _missingBox(t),
                        ],
                        if (t.looking && !t.linkWaiting) ...[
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
                        if (!t.linkWaiting) ...[
                          const SizedBox(height: 28),
                          Row(
                            children: [
                              Expanded(child: _heading('Details', null)),
                              TextButton.icon(onPressed: () => openTk2TenantForm(context, store, id: t.id), icon: const Icon(Icons.edit_outlined, size: 18), label: const Text('Edit')),
                            ],
                          ),
                          const SizedBox(height: 6),
                          _details(t),
                        ],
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

  // ---- "Send link to tenant": waiting for their answers

  /// Top of the page while the link is open: the wait, the empty details,
  /// and the only two things the broker can do (send again, or cancel the
  /// link and fill it in themselves).
  Widget _waiting(Tk2Tenant t) {
    final who = t.name == t.phone ? 'the tenant' : t.firstName;
    final sent = t.linkSentAt > 0 ? DateTime.fromMillisecondsSinceEpoch(t.linkSentAt) : null;
    return Column(
      key: const ValueKey('tenant-waiting'),
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _heading('Details', null),
        const SizedBox(height: 10),
        OnbBanner(
          'Waiting for $who to add their details${sent == null ? '' : ' (link sent ${tk2Day(sent).toLowerCase()}, ${tk2Time(sent)})'}. '
          '${store.sync != null ? 'They show here by themselves.' : 'When $who sends them on WhatsApp, cancel the link and paste them in.'}',
          kind: 'wait',
          loading: true,
        ),
        const SizedBox(height: 6),
        _details(t),
        const SizedBox(height: 8),
        OutlinedButton.icon(
          key: const ValueKey('tenant-cancel-link'),
          style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
          onPressed: () => _cancelLink(t),
          icon: const Icon(Icons.edit_outlined),
          label: const Text('Cancel link and add manually'),
        ),
        TextButton.icon(
          onPressed: () => tk2SendTenantLink(context, store, t),
          icon: const Icon(Icons.send_outlined, size: 18),
          label: const Text('Send the link again'),
        ),
      ],
    );
  }

  Future<void> _cancelLink(Tk2Tenant t) async {
    final who = t.name == t.phone ? 'The tenant' : t.firstName;
    final yes = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: const Text('Cancel the link?'),
        content: Text('$who can no longer send details from it. You add them yourself.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Keep waiting')),
          TextButton(onPressed: () => Navigator.pop(d, true), child: const Text('Cancel link')),
        ],
      ),
    );
    if (yes != true || !mounted) return;
    try {
      if (t.linkId.isNotEmpty && store.sync != null) await store.sync!.cancelTenantLink(t.linkId);
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(behavior: SnackBarBehavior.floating, content: Text('No internet. Try again.')));
      return;
    }
    final now = DateTime.now().millisecondsSinceEpoch;
    // The tenant may have sent them just now: then they are already in.
    final latest = store.tenant(t.id) ?? t;
    if (latest.linkWaiting) {
      await _save(latest.copyWith(linkWaiting: false, notes: [...latest.notes, (at: now, text: 'Cancelled the link, adding the details myself')]));
    }
    if (mounted) openTk2TenantForm(context, store, id: t.id);
  }

  // ---- Status (dropdown) and the Rental Desk's status questions

  Widget _statusField(Tk2Tenant t) => DropdownButtonFormField<String>(
    key: ValueKey('tenant-status-${t.status}-$_statusTry'),
    initialValue: Tk2Tenant.statuses.containsKey(t.status) ? t.status : 'looking',
    decoration: const InputDecoration(labelText: 'Status', prefixIcon: Icon(Icons.flag_outlined)),
    items: [for (final e in Tk2Tenant.statuses.entries) DropdownMenuItem(value: e.key, child: Text(e.value))],
    onChanged: (v) {
      if (v != null && v != t.status) _changeStatus(t, v);
    },
  );

  Future<void> _changeStatus(Tk2Tenant t, String to) async {
    if (to == 'looking') {
      // Looking again: the 10-month check-back call is not needed any more.
      final checkBack = t.followUpWhy.startsWith('10-month check');
      await _save(t.copyWith(status: 'looking', followUp: checkBack ? '' : null, followUpWhy: checkBack ? '' : null));
      return;
    }
    final out = await showTk2StatusQuestions(context, t, to);
    if (!mounted) return;
    if (out == null) {
      setState(() => _statusTry++); // Cancelled: the dropdown goes back to the old status.
      return;
    }
    await _save(out);
  }

  /// Found a home / Not interested: the answers, and the 10-month check-back.
  Widget _closedBox(Tk2Tenant t) {
    final parts = [
      if (t.closeReason.isNotEmpty) Tk2Tenant.reasonLabel(t.closeReason),
      if (t.closeFrom.isNotEmpty) 'Moved in ${tk2Date(t.closeFrom)}',
      if (t.closePlace.isNotEmpty) 'At ${t.closePlace}',
      if (t.closeRent > 0) 'Rent ${Tk2Store.money(t.closeRent)}',
      if (t.closeNotes.isNotEmpty) t.closeNotes,
    ];
    return Material(
      color: AppColors.surfaceMuted,
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        key: const ValueKey('tenant-closed-box'),
        borderRadius: BorderRadius.circular(16),
        onTap: () async {
          final out = await showTk2StatusQuestions(context, t, t.status);
          if (out != null) await _save(out);
        },
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Icon(t.status == 'found' ? Icons.home_outlined : Icons.do_not_disturb_on_outlined, color: AppColors.muted),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  parts.isEmpty ? 'Add where ${t.firstName} went' : parts.join(' · '),
                  style: const TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.heading),
                ),
              ),
              const Icon(Icons.chevron_right, color: AppColors.muted),
            ],
          ),
        ),
      ),
    );
  }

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
      if (t.phone2.isNotEmpty) ('Other number', t.phone2),
      ('Budget', t.budget > 0 ? '${Tk2Store.money(t.budget)}${t.budgetFlex > 0 ? ' (can go + ${Tk2Store.money(t.budgetFlex)})' : ''}' : '—'),
      ('Areas', t.areas.isEmpty ? '—' : t.areas),
      ('Home or room', t.space.isEmpty ? '—' : t.space),
      if (t.wholeHome) ('BHK', t.rooms.isEmpty ? '—' : t.rooms),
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

// ------------------------------------------------------ status questions

/// "Found a home" / "Not interested": the Rental Desk's "Where did the
/// tenant go?" questions (reason, moved in from, where, monthly rent, notes),
/// all optional. Saving also sets the Rental Desk's 10-month check-back call.
/// Returns the tenant with the new status, or null when cancelled.
Future<Tk2Tenant?> showTk2StatusQuestions(BuildContext context, Tk2Tenant t, String to) async {
  final reasons = Tk2Tenant.closeReasons[to]!;
  final same = t.status == to;
  var reason = same && reasons.containsKey(t.closeReason) ? t.closeReason : reasons.keys.first;
  var from = same ? t.closeFrom : '';
  final place = TextEditingController(text: same ? t.closePlace : '');
  final rent = TextEditingController(text: same && t.closeRent > 0 ? '${t.closeRent}' : '');
  final notes = TextEditingController(text: same ? t.closeNotes : '');
  final who = t.firstName;
  final save = await showModalBottomSheet<bool>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    backgroundColor: Colors.white,
    builder: (sheet) => StatefulBuilder(
      builder: (sheet, setSheet) => GestureDetector(
        onTap: () => FocusScope.of(sheet).unfocus(),
        child: Padding(
          padding: EdgeInsets.only(bottom: MediaQuery.of(sheet).viewInsets.bottom),
          child: ConstrainedBox(
            constraints: BoxConstraints(maxHeight: MediaQuery.of(sheet).size.height * 0.88),
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
              children: [
                tk2SheetTitle(
                  to == 'found' ? 'Where did $who move?' : 'Why is $who not looking?',
                  'Status: ${Tk2Tenant.statuses[to]}. All optional. We remind you to call $who again after 10 months.',
                ),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final e in reasons.entries)
                      ChoiceChip(
                        key: ValueKey('close-reason-${e.key}'),
                        label: Text(e.value),
                        selected: reason == e.key,
                        onSelected: (_) => setSheet(() => reason = e.key),
                      ),
                  ],
                ),
                const SizedBox(height: 18),
                Material(
                  color: Colors.white,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: const BorderSide(color: AppColors.border)),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(16),
                    onTap: () async {
                      final now = DateTime.now();
                      final d = await showDatePicker(
                        context: sheet,
                        initialDate: DateTime.tryParse(from) ?? now,
                        firstDate: DateTime(now.year - 1),
                        lastDate: DateTime(now.year + 1, 12, 31),
                        helpText: 'Moved in from',
                      );
                      if (d != null) setSheet(() => from = '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}');
                    },
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Row(
                        children: [
                          const Icon(Icons.event_outlined, color: AppColors.primaryDark),
                          const SizedBox(width: 12),
                          const Expanded(child: Text('Moved in from (date)', style: TextStyle(fontSize: 16, color: AppColors.heading))),
                          Text(from.isEmpty ? 'Pick' : tk2Date(from), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.primaryDark)),
                          const SizedBox(width: 4),
                          const Icon(Icons.chevron_right, color: AppColors.muted),
                        ],
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  key: const ValueKey('close-place'),
                  controller: place,
                  textCapitalization: TextCapitalization.words,
                  decoration: const InputDecoration(labelText: 'Where (society / area)', hintText: 'e.g. My Home Bhooja', prefixIcon: Icon(Icons.location_on_outlined)),
                ),
                const SizedBox(height: 12),
                TextField(
                  key: const ValueKey('close-rent'),
                  controller: rent,
                  keyboardType: TextInputType.number,
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(8)],
                  decoration: const InputDecoration(labelText: 'Monthly rent', prefixText: '₹ '),
                ),
                const SizedBox(height: 12),
                TextField(
                  key: const ValueKey('close-notes'),
                  controller: notes,
                  minLines: 1,
                  maxLines: 4,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(labelText: 'Notes', prefixIcon: Icon(Icons.notes)),
                ),
                const SizedBox(height: 20),
                PrimaryButton(key: const ValueKey('close-save'), label: 'Save', icon: Icons.check, onPressed: () => Navigator.pop(sheet, true)),
                if (!same) Center(child: TextButton(onPressed: () => Navigator.pop(sheet, false), child: const Text('Skip questions'))),
              ],
            ),
          ),
        ),
      ),
    ),
  );
  final answers = (place: place.text.trim(), rent: int.tryParse(rent.text) ?? 0, notes: notes.text.trim());
  // Not disposed here: the sheet still animates out with them (freed with it).
  if (save == null) return null;
  final kept = save
      ? (reason: reason, from: from, place: answers.place, rent: answers.rent, notes: answers.notes)
      : (reason: reasons.keys.first, from: '', place: '', rent: 0, notes: '');
  final now = DateTime.now();
  final start = DateTime.tryParse(kept.from) ?? now;
  final back = DateTime(start.year, start.month + 10, start.day);
  final out = t.copyWith(
    status: to,
    closeReason: kept.reason,
    closeFrom: kept.from,
    closePlace: kept.place,
    closeRent: kept.rent,
    closeNotes: kept.notes,
    linkWaiting: false,
    followUp: '${back.year}-${back.month.toString().padLeft(2, '0')}-${back.day.toString().padLeft(2, '0')}',
  );
  return out.copyWith(
    followUpWhy: out.checkBackNote,
    notes: same ? null : [...t.notes, (at: now.millisecondsSinceEpoch, text: 'Status: ${Tk2Tenant.statuses[to]} (${reasons[kept.reason]})')],
  );
}
