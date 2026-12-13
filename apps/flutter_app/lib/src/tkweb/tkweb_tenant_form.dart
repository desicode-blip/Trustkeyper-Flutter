import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/auth/presentation/approved_auth_widgets.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../tk2/tk2_assistant.dart';
import '../tk2/tk2_places.dart';
import '../tk2/tk2_store.dart';
import '../tk2/tk2_tenant.dart';
import '../tk2/tk2_widgets.dart';
import 'tkweb_forms.dart';
import 'tkweb_session.dart';

/// "Send link to tenant": the tenant fills their own home search. Same three
/// screens, boxes and checks as the broker's "Add details myself", in the
/// tenant's words. Name and number come filled from the broker; the number
/// is locked (they can add another one). With TrustKeyper's server on
/// ([linkId]) "Send my details" puts them straight on the broker's tenant;
/// the demo build falls back to a WhatsApp message the broker pastes.
class TkwTenantForm extends StatefulWidget {
  const TkwTenantForm({required this.brokerName, this.tenantName = '', this.linkId, this.state = 'waiting', super.key});
  final String brokerName;
  final String tenantName;

  /// Server link id (null in the demo build).
  final String? linkId;

  /// Server link: waiting · filled/taken (already sent) · cancelled · gone.
  final String state;

  @override
  State<TkwTenantForm> createState() => _TkwTenantFormState();
}

class _TkwTenantFormState extends State<TkwTenantForm> {
  late final name = TextEditingController(text: widget.tenantName.isNotEmpty ? widget.tenantName : TkwSession.instance.hintName);
  final _sentTo = TkwSession.instance.hintPhone;
  late final phone = TextEditingController(text: _sentTo?.number ?? '');
  final phone2 = TextEditingController();
  final budget = TextEditingController();
  final flexOther = TextEditingController();
  final areaInput = TextEditingController();
  final areaFocus = FocusNode();
  final email = TextEditingController();
  final linkedin = TextEditingController();
  final List<String> areas = [];
  bool flexible = false;
  int flex = 0;
  bool flexTyped = false;
  bool another = false;
  final Set<String> spaces = {'Entire home'};
  final Set<String> roomSet = {};
  final Set<String> furnishedSet = {};
  String type = '';
  String moveIn = '';
  int people = 0;
  String work = '';
  String food = '';
  String pets = '';
  final Set<String> missing = {};
  bool sending = false;
  String? sendError;
  late String state = widget.state;

  /// 0 you and your budget · 1 the home you want · 2 a little more.
  int step = 0;
  static const _titles = ['You and your budget', 'The home you want', 'A little more about you'];
  static const _stepKeys = [
    {'name', 'phone', 'budget', 'areas'},
    {'space', 'rooms', 'furnished', 'type', 'moveIn'},
    <String>{},
  ];
  static const _flexSteps = [2000, 5000, 10000, 15000, 20000];

  /// The number came from the broker's link: shown, not editable.
  bool get _phoneLocked => _sentTo != null && _sentTo.number.length >= 6;

  String get _broker => widget.brokerName.trim().isEmpty ? 'your broker' : widget.brokerName.trim().split(' ').first;

  @override
  void dispose() {
    for (final c in [name, phone, phone2, budget, flexOther, areaInput, email, linkedin]) {
      c.dispose();
    }
    areaFocus.dispose();
    super.dispose();
  }

  int _num(TextEditingController c) => int.tryParse(c.text.replaceAll(RegExp(r'\D'), '')) ?? 0;
  static String _ordered(Set<String> picked, List<String> order) => [for (final o in order) if (picked.contains(o)) o].join(', ');

  String get _phoneText => _phoneLocked ? '${_sentTo!.dial} ${_sentTo.number}' : '+91 ${phone.text.trim()}';

  /// What the broker's app takes in (see [Tk2Tenant.withAnswers]).
  Map<String, Object?> get _answers => {
    'name': name.text.trim(),
    if (phone2.text.trim().isNotEmpty) 'phone2': phone2.text.trim(),
    'budget': _num(budget),
    if (flexible) 'budgetFlex': flexTyped ? _num(flexOther) : flex,
    'areas': [...areas, if (areaInput.text.trim().isNotEmpty) areaInput.text.trim()].join(', '),
    'space': _ordered(spaces, Tk2Tenant.spaces),
    if (spaces.contains('Entire home')) 'rooms': _ordered(roomSet, Tk2Tenant.roomChoices),
    'furnished': _ordered(furnishedSet, Tk2Tenant.furnishedChoices),
    'tenantType': type,
    'moveIn': moveIn,
    if (people > 0) 'people': people,
    if (work.isNotEmpty) 'work': work,
    if (food.isNotEmpty) 'food': food,
    if (pets.isNotEmpty) 'pets': pets,
    if (email.text.trim().isNotEmpty) 'email': email.text.trim(),
    if (linkedin.text.trim().isNotEmpty) 'linkedin': linkedin.text.trim(),
  };

  /// Demo build: the same details as a WhatsApp message the broker pastes.
  String get _message {
    final l = tk2TenantFormLabels;
    return [
      '$tk2TenantFormHeader (TrustKeyper)',
      '${l.name}: ${name.text.trim()}',
      '${l.phone}: $_phoneText',
      '${l.space}: ${_ordered(spaces, Tk2Tenant.spaces)}',
      if (roomSet.isNotEmpty) '${l.rooms}: ${_ordered(roomSet, Tk2Tenant.roomChoices)}',
      if (furnishedSet.isNotEmpty) '${l.furnished}: ${_ordered(furnishedSet, Tk2Tenant.furnishedChoices)}',
      '${l.budget}: ${_num(budget)}',
      if (areas.isNotEmpty) '${l.areas}: ${areas.join(', ')}',
      if (moveIn.isNotEmpty) '${l.moveIn}: $moveIn',
      if (type.isNotEmpty) '${l.type}: $type',
    ].join('\n');
  }

  Set<String> get _missingAll {
    final a = _answers;
    return {
      if (name.text.trim().length < 2) 'name',
      if (!_phoneLocked && phone.text.replaceAll(RegExp(r'\D'), '').length < 10) 'phone',
      if (_num(budget) <= 0) 'budget',
      if ((a['areas'] as String).isEmpty) 'areas',
      if (spaces.isEmpty) 'space',
      if (spaces.contains('Entire home') && roomSet.isEmpty) 'rooms',
      if (furnishedSet.isEmpty) 'furnished',
      if (type.isEmpty) 'type',
      if (moveIn.isEmpty) 'moveIn',
    };
  }

  void _next() {
    FocusScope.of(context).unfocus();
    final bad = _missingAll.intersection(_stepKeys[step]);
    setState(() {
      missing
        ..clear()
        ..addAll(bad);
      if (bad.isEmpty) step++;
    });
  }

  void _back() => setState(() {
    missing.clear();
    if (step > 0) step--;
  });

  Future<void> _send() async {
    FocusScope.of(context).unfocus();
    final all = _missingAll;
    if (all.isNotEmpty) {
      final at = [0, 1].firstWhere((i) => all.intersection(_stepKeys[i]).isNotEmpty);
      setState(() {
        step = at;
        missing
          ..clear()
          ..addAll(all.intersection(_stepKeys[at]));
      });
      return;
    }
    setState(() {
      sending = true;
      sendError = null;
    });
    try {
      final sync = Tk2Store.instance.sync;
      if (widget.linkId != null && sync != null) {
        await sync.fillTenantLink(widget.linkId!, _answers);
      } else {
        await tkwWhatsAppBroker(_message);
      }
      if (mounted) setState(() => state = 'sent');
    } catch (_) {
      // The broker cancelled the link meanwhile, or there is no internet.
      final now = widget.linkId == null ? null : await Tk2Store.instance.sync?.openTenantLink(widget.linkId!).catchError((Object _) => null);
      if (!mounted) return;
      setState(() {
        if (now != null && now['status'] != 'waiting') {
          state = now['status'] == 'cancelled' ? 'cancelled' : 'filled';
        } else {
          sendError = 'Could not send. Check your internet and try again.';
        }
      });
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  Future<void> _pickMoveIn() async {
    final now = DateUtils.dateOnly(DateTime.now());
    final d = await showDatePicker(context: context, initialDate: DateTime.tryParse(moveIn) ?? now, firstDate: now, lastDate: now.add(const Duration(days: 365)), helpText: 'Move in from');
    if (d == null) return;
    setState(() {
      moveIn = '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
      missing.remove('moveIn');
    });
  }

  void _addArea(String v) {
    final a = v.trim();
    if (a.isEmpty) return;
    setState(() {
      if (!areas.any((x) => x.toLowerCase() == a.toLowerCase())) areas.add(a);
      areaInput.clear();
      missing.remove('areas');
    });
  }

  // ------------------------------------------------------------------ screens

  @override
  Widget build(BuildContext context) {
    final first = name.text.trim().split(' ').first;
    if (state == 'sent' || state == 'filled' || state == 'taken') {
      return OnbPage(
        title: 'Done',
        showBack: false,
        children: [
          OnbCentered(
            icon: Icons.check,
            kind: 'ok',
            title: first.isEmpty ? 'Thank you!' : 'Thank you, $first!',
            message: widget.linkId == null && state == 'sent'
                ? 'Press send in WhatsApp so $_broker gets your details.'
                : '$_broker has your details now and will send you homes that suit you.',
          ),
        ],
      );
    }
    if (state == 'cancelled' || state == 'gone') {
      return OnbPage(
        title: 'Link closed',
        showBack: false,
        children: [
          OnbCentered(
            icon: Icons.link_off,
            title: 'This link is no longer open',
            message: '$_broker is adding your details another way. Call or message $_broker if you need anything.',
          ),
        ],
      );
    }
    return PopScope(
      canPop: step == 0,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _back();
      },
      child: GestureDetector(
        onTap: () => FocusScope.of(context).unfocus(),
        child: Scaffold(
          backgroundColor: Colors.white,
          body: SafeArea(
            child: Column(
              children: [
                OnbHideOnScroll(
                  header: _header(),
                  body: OnbShadowBody(
                    child: ListView(
                      key: ValueKey('tf-step-$step'),
                      padding: const EdgeInsets.fromLTRB(24, 24, 24, 40),
                      children: [
                        ...switch (step) {
                          0 => _stepOne(first),
                          1 => _stepTwo(),
                          _ => _stepThree(),
                        },
                        if (missing.isNotEmpty) ...[
                          const SizedBox(height: 16),
                          const Text('Fill the boxes in red', style: TextStyle(color: AppColors.error, fontSize: 14.5)),
                        ],
                        if (sendError != null) ...[
                          const SizedBox(height: 16),
                          Text(sendError!, style: const TextStyle(color: AppColors.error, fontSize: 14.5)),
                        ],
                        const SizedBox(height: 24),
                        if (step < 2)
                          PrimaryButton(key: const ValueKey('tf-next'), label: 'Next', icon: Icons.chevron_right, onPressed: _next)
                        else
                          PrimaryButton(
                            key: const ValueKey('tf-send'),
                            label: 'Send my details',
                            icon: Icons.check,
                            loading: sending,
                            onPressed: sending ? null : _send,
                          ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _header() => Container(
    color: Colors.white,
    padding: const EdgeInsets.fromLTRB(24, 10, 24, 12),
    child: Row(
      children: [
        if (step > 0) ...[ApprovedBackButton(onPressed: _back), const SizedBox(width: 12)],
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(_titles[step], style: const TextStyle(fontSize: 24, height: 30 / 24, fontWeight: FontWeight.w700, color: AppColors.heading)),
              const SizedBox(height: 4),
              Text('Step ${step + 1} of 3', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: AppColors.primaryDark)),
            ],
          ),
        ),
      ],
    ),
  );

  List<Widget> _stepOne(String first) => [
    // The welcome scrolls away with the page, so the boxes get the screen.
    Text(
      '${first.isEmpty ? 'Hi' : 'Hi $first'}, tell $_broker what home you need. $_broker will send you homes that match. It takes about a minute.',
      style: const TextStyle(fontSize: 16, height: 23 / 16, color: AppColors.muted),
    ),
    const SizedBox(height: 20),
    _text(name, 'Your name', Icons.person_outline, key: 'name', words: true),
    if (missing.contains('name')) _needed('Type your name'),
    const SizedBox(height: 12),
    if (_phoneLocked)
      TextField(
        key: const ValueKey('tf-phone-locked'),
        controller: TextEditingController(text: _phoneText),
        enabled: false,
        decoration: const InputDecoration(labelText: 'Your number', prefixIcon: Icon(Icons.call_outlined), suffixIcon: Icon(Icons.lock_outline, size: 20)),
      )
    else ...[
      _text(phone, 'Your mobile number', Icons.call_outlined, key: 'phone', phone: true),
      if (missing.contains('phone')) _needed('Type a 10-digit number'),
    ],
    if (another) ...[
      const SizedBox(height: 12),
      _text(phone2, 'Another number (optional)', Icons.add_call, key: 'phone2', phone: true),
    ] else
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(onPressed: () => setState(() => another = true), icon: const Icon(Icons.add, size: 18), label: const Text('Add another number')),
      ),
    const SizedBox(height: 12),
    _money(budget, 'Budget / month', key: 'budget'),
    if (missing.contains('budget')) _needed('Type your budget'),
    CheckboxListTile(
      value: flexible,
      dense: true,
      contentPadding: EdgeInsets.zero,
      controlAffinity: ListTileControlAffinity.leading,
      title: const Text('I can stretch my budget a little', style: TextStyle(fontSize: 16, color: AppColors.heading)),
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
      if (flexTyped) ...[const SizedBox(height: 12), _money(flexOther, 'Up by', key: 'flex')],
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
    _chips('Who will stay', Tk2Tenant.types, type, (v) => type = v, key: 'type'),
    const SizedBox(height: 20),
    _dateRow(),
    if (missing.contains('moveIn')) _needed('Pick your move-in date'),
  ];

  List<Widget> _stepThree() => [
    _hint('All optional. It helps $_broker pick the right homes.'),
    const SizedBox(height: 16),
    _chips('People', [for (final p in Tk2Tenant.peopleChoices) p == 5 ? '5 or more' : '$p'], people == 0 ? '' : (people == 5 ? '5 or more' : '$people'), (v) => people = v == '5 or more' ? 5 : int.parse(v), optional: true),
    const SizedBox(height: 20),
    _chips('Work', Tk2Tenant.works, work, (v) => work = v, optional: true),
    const SizedBox(height: 20),
    _chips('Food', Tk2Tenant.foods, food, (v) => food = v, optional: true),
    const SizedBox(height: 20),
    _chips('Pets', const ['Has pets', 'No pets'], pets == 'yes' ? 'Has pets' : (pets == 'no' ? 'No pets' : ''), (v) => pets = v == 'Has pets' ? 'yes' : 'no', optional: true),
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

  // ------------------------------------------------------------- the boxes
  // Same look and checks as the broker's form (tk2_tenants.dart).

  static final _redBorder = OutlineInputBorder(borderRadius: BorderRadius.circular(16), borderSide: const BorderSide(color: AppColors.error, width: 1.6));

  Widget _needed(String text) => Padding(
    padding: const EdgeInsets.only(top: 6, left: 4),
    child: Text(text, style: const TextStyle(color: AppColors.error, fontSize: 14)),
  );

  Widget _hint(String text) => Padding(
    padding: const EdgeInsets.only(top: 6, left: 4),
    child: Text(text, style: const TextStyle(color: AppColors.muted, fontSize: 13.5)),
  );

  Widget _text(TextEditingController c, String label, IconData icon, {required String key, bool phone = false, bool words = false}) {
    final bad = missing.contains(key);
    return TextField(
      key: ValueKey('tf-$key'),
      controller: c,
      keyboardType: phone ? TextInputType.phone : TextInputType.text,
      textCapitalization: words ? TextCapitalization.words : TextCapitalization.none,
      inputFormatters: phone ? [FilteringTextInputFormatter.allow(RegExp(r'[\d+ ]')), LengthLimitingTextInputFormatter(16)] : null,
      onChanged: (_) {
        if (bad) setState(() => missing.remove(key));
      },
      decoration: InputDecoration(labelText: label, prefixIcon: Icon(icon), enabledBorder: bad ? _redBorder : null, focusedBorder: bad ? _redBorder : null),
    );
  }

  Widget _money(TextEditingController c, String label, {required String key}) {
    final bad = missing.contains(key);
    return TextField(
      key: ValueKey('tf-$key'),
      controller: c,
      keyboardType: TextInputType.number,
      inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(8)],
      onChanged: (_) {
        if (bad) setState(() => missing.remove(key));
      },
      decoration: InputDecoration(labelText: label, prefixText: '₹ ', enabledBorder: bad ? _redBorder : null, focusedBorder: bad ? _redBorder : null),
    );
  }

  Widget _areaPicker() {
    final bad = missing.contains('areas');
    final typed = areaInput.text.trim();
    final suggestions = typed.length >= 3 ? tk2PlaceSuggestions(typed, Tk2Store.instance, picked: areas) : const <String>[];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TextField(
          key: const ValueKey('tf-areas'),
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
            labelText: 'Areas or societies you like',
            prefixIcon: const Icon(Icons.location_on_outlined),
            enabledBorder: bad ? _redBorder : null,
            focusedBorder: bad ? _redBorder : null,
          ),
        ),
        if (suggestions.isNotEmpty || typed.length >= 3)
          Container(
            margin: const EdgeInsets.only(top: 6),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(14), border: Border.all(color: AppColors.border)),
            child: Column(
              children: [
                for (final sug in suggestions)
                  ListTile(dense: true, leading: const Icon(Icons.place_outlined, size: 20), title: Text(sug, style: const TextStyle(fontSize: 15.5)), onTap: () => _addArea(sug)),
                if (typed.length >= 3 && !suggestions.any((x) => x.toLowerCase() == typed.toLowerCase()))
                  ListTile(dense: true, leading: const Icon(Icons.add, size: 20), title: Text('Add "$typed"', style: const TextStyle(fontSize: 15.5)), onTap: () => _addArea(typed)),
              ],
            ),
          ),
        if (areas.isNotEmpty) ...[
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [for (final a in areas) InputChip(label: Text(a), onDeleted: () => setState(() => areas.remove(a)))],
          ),
        ],
        if (bad) _needed('Add at least one area') else if (areas.isEmpty) _hint('Type 3 letters to see suggestions. Add as many as you like.'),
      ],
    );
  }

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
    }
  }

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
                  key: ValueKey('tf-$key-$o'),
                  label: Text(o),
                  selected: picked.contains(o),
                  onSelected: (on) => setState(() {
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
              Text(moveIn.isEmpty ? 'Pick' : tk2Date(moveIn), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.primaryDark)),
              const SizedBox(width: 4),
              const Icon(Icons.chevron_right, color: AppColors.muted),
            ],
          ),
        ),
      ),
    );
  }
}
