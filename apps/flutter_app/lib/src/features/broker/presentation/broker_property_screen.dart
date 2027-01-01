import 'package:flutter/material.dart';
import 'property_visit_share.dart';
import 'package:flutter/rendering.dart' show ScrollDirection;
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/primary_button.dart';
import '../data/broker_property_repository.dart';
import '../data/city_areas.dart';
import 'onboarding_start_screens.dart';
import 'onboarding_widgets.dart';

class BrokerPropertyScreen extends StatefulWidget {
  const BrokerPropertyScreen({
    this.repository,
    this.initialProperty,
    this.onSelected,
    this.startNew = false,
    this.showStepLabel = true,
    this.doneLabel = 'Next: Owner',
    this.askThings = true,
    this.askHowToAdd = false,
    this.ownerLink,
    this.inviteOwner,
    this.firstStage,
    this.initialName = '',
    this.heading,
    this.initialCity = 'Hyderabad',
    super.key,
  });

  /// Open straight on "Add new property" (skips the picker; Back from the name step leaves).
  final bool startNew;

  /// Show the "Step 1 of 5" bar (the rent agreement journey). Off in TrustKeeper 2.
  final bool showStepLabel;

  /// Label of the last button after the property is saved.
  final String doneLabel;

  /// Ask "Things in the house". Off in TrustKeeper 2 (asked later, while drafting the agreement).
  final bool askThings;

  /// After the name of a new property, ask "Send link to owner" or "Add manually"
  /// (the main app's Onboard property choice). On in TrustKeeper 2.
  final bool askHowToAdd;

  /// TrustKeeper 2: link to the owner web app, sent by "Send link to owner".
  final Future<String> Function(String houseName, String ownerName, String recipient)? ownerLink;

  /// TrustKeeper 2: how "Send link to owner" sends the invite (see [OwnerInviteSender]).
  final OwnerInviteSender? inviteOwner;

  /// Open on this step (e.g. 2 after "Add manually"); Back on it leaves the screen.
  final int? firstStage;
  final String initialName;

  /// Title instead of "Add new property" (the owner's web flow says "Your house").
  final String? heading;

  /// City of a new property before one is picked. Empty on the owner's page:
  /// they pick it, since their house can be in any city.
  final String initialCity;

  final BrokerPropertyRepository? repository;
  final BrokerProperty? initialProperty;
  final ValueChanged<BrokerProperty>? onSelected;

  /// TrustKeeper 2 sets this: suggestions for "Society" and "Area / locality"
  /// from the 3rd letter typed ([kind] is 'society' or 'area'), in the chosen
  /// city. Null = none.
  static List<String> Function(String typed, String kind, String city)? placeSuggestions;

  @override
  State<BrokerPropertyScreen> createState() => _BrokerPropertyScreenState();
}

class _BrokerPropertyScreenState extends State<BrokerPropertyScreen> {
  late final BrokerPropertyRepository repository;
  late final Stream<List<BrokerProperty>> properties;
  final name = TextEditingController();
  final address = TextEditingController();
  final flat = TextEditingController();
  final society = TextEditingController();
  final area = TextEditingController();
  late final city = TextEditingController(text: widget.initialCity);
  bool legacy = false;
  bool get _oneLine =>
      legacy &&
      flat.text.trim().isEmpty &&
      society.text.trim().isEmpty &&
      city.text.trim().isEmpty;

  /// manual · saleDeed · oldAgreement (how the broker wants to add details)
  String addWay = 'manual';
  final size = TextEditingController();
  int stage = 0;
  int floor = 0;
  int totalFloors = 0;
  int cars = 0;
  int bikes = 0;
  String? rooms;
  String? furnishing;
  String? facing;
  String? error;

  /// Parts that need attention, shown in red where they are:
  /// name · address · size · rooms · floors · furnishing.
  final Set<String> bad = {};
  bool saving = false;

  /// Phone: the header slides away while the person swipes up through the
  /// form and comes back on a swipe down, so the fields get the whole screen.
  bool _headerShown = true;
  int _headerStage = -1;

  bool _onScroll(UserScrollNotification n) {
    if (MediaQuery.sizeOf(context).width >= 600 || n.metrics.axis != Axis.vertical) return false;
    final show = switch (n.direction) {
      ScrollDirection.reverse => n.metrics.pixels <= 0,
      ScrollDirection.forward => true,
      ScrollDirection.idle => n.metrics.pixels <= 0 || _headerShown,
    };
    if (show != _headerShown) setState(() => _headerShown = show);
    return false;
  }
  bool justSaved = false;
  BrokerProperty? selected;
  final inventory = {for (final name in BrokerProperty.inventoryItems) name: 0};

  @override
  void initState() {
    super.initState();
    repository = widget.repository ?? FirebaseBrokerPropertyRepository();
    properties = repository.watchProperties();
    address.addListener(_changed);
    for (final c in [flat, society, area, city]) {
      c.addListener(_changed);
    }
    size.addListener(_changed);
    name.addListener(_changed);
    if (widget.initialProperty != null) {
      selected = widget.initialProperty;
      _editSelected();
    } else if (widget.firstStage != null) {
      stage = widget.firstStage!;
      name.text = widget.initialName;
    } else if (widget.startNew) {
      stage = 1;
    }
  }

  void _changed() {
    if (mounted) {
      setState(() {
        error = null;
        bad.removeAll(const ['name', 'flat', 'area', 'city', 'size']);
      });
    }
  }

  @override
  void dispose() {
    name.dispose();
    address.dispose();
    for (final c in [flat, society, area, city]) {
      c.dispose();
    }
    size.dispose();
    super.dispose();
  }

  /// Last step before saving: 5 (things) or 4 (rooms) when things are skipped.
  int get _lastInput => widget.askThings ? 5 : 4;

  void _back() {
    if (saving) return;
    if (stage == 1 && widget.startNew && context.canPop()) {
      context.pop();
      return;
    }
    if (stage == widget.firstStage && context.canPop()) {
      Navigator.of(context).pop();
      return;
    }
    if (stage > 0) {
      setState(() {
        // Editing skips "how to add details", so Back skips it too.
        stage = stage == 3 && selected != null
            ? 1
            : stage == 6 && !widget.askThings
            ? 4
            : stage - 1;
        error = null;
      });
    } else if (context.canPop()) {
      context.pop();
    } else {
      context.go('/broker/start');
    }
  }

  String get _title => widget.heading != null && stage > 0
      ? widget.heading!
      : stage == 0
      ? 'Select the property'
      : widget.initialProperty != null
      ? 'Edit property'
      : 'Add new property';

  /// No line under the heading on the form steps: the fields get the space.
  String? get _subtitle => switch (stage) {
    3 || 4 => null,
    0 => 'Pick your property, or add a new one.',
    1 => 'Give it a name you will remember.',
    2 => 'How do you want to add the details?',
    5 => 'Things in the house. Tap + or −.',
    _ => 'Check the details below.',
  };

  @override
  Widget build(BuildContext context) {
    // A new step starts with the header showing.
    if (_headerStage != stage) {
      _headerStage = stage;
      _headerShown = true;
    }
    return _page(context);
  }

  Widget _page(BuildContext context) => Scaffold(
    backgroundColor: Colors.white,
    body: SafeArea(
      child: Column(
        children: [
          ClipRect(
            child: AnimatedAlign(
            duration: const Duration(milliseconds: 200),
            curve: Curves.easeOut,
            alignment: Alignment.bottomCenter,
            heightFactor: _headerShown ? 1 : 0,
            child: OnbHeader(
            title: _title,
            subtitle: _subtitle,
            onBack: _back,
            // Rent agreement journey only: step, progress and call.
            top: widget.showStepLabel
                ? Column(
                    children: [
                      ClipRRect(
                        borderRadius: BorderRadius.circular(4),
                        child: const LinearProgressIndicator(
                          value: .2,
                          minHeight: 6,
                          color: AppColors.primary,
                          backgroundColor: AppColors.primaryBorder,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              stage == 0
                                  ? 'Step 1 of 5 · House'
                                  : 'Step 1 of 5 · Property',
                              style: const TextStyle(
                                fontSize: 15,
                                fontWeight: FontWeight.w600,
                                color: AppColors.primaryDark,
                              ),
                            ),
                          ),
                          _CircleAction(
                            icon: 'call',
                            label: 'Call us',
                            onPressed: () =>
                                launchUrl(Uri.parse('tel:+918088516875')),
                          ),
                        ],
                      ),
                    ],
                  )
                : null,
          ),
          ),
          ),
          Expanded(
            child: OnbShadowBody(
              child: NotificationListener<UserScrollNotification>(
              onNotification: _onScroll,
              child: SingleChildScrollView(
                keyboardDismissBehavior:
                    ScrollViewKeyboardDismissBehavior.onDrag,
                padding: const EdgeInsets.fromLTRB(24, 32, 24, 24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    switch (stage) {
                      0 => _picker(),
                      1 => _nameField(),
                      2 => _howToAdd(),
                      3 => _addressFields(),
                      4 => _roomFields(),
                      5 => _inventoryFields(),
                      _ => _summary(),
                    },
                  ],
                ),
              ),
              ),
            ),
          ),
          if (stage > 0)
            Container(
              padding: const EdgeInsets.fromLTRB(24, 14, 24, 28),
              decoration: const BoxDecoration(
                border: Border(top: BorderSide(color: Color(0xFFEDF1F6))),
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (error != null) ...[
                    Text(
                      error!,
                      style: const TextStyle(
                        color: AppColors.error,
                        fontSize: 15,
                      ),
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 10),
                  ],
                  Row(
                    children: [
                      TextButton(
                        style: TextButton.styleFrom(
                          padding: EdgeInsets.zero,
                          minimumSize: const Size(72, 56),
                        ),
                        onPressed: saving ? null : _back,
                        child: const Row(
                          children: [
                            Icon(Icons.chevron_left, size: 20),
                            SizedBox(width: 4),
                            Text('Back', style: TextStyle(fontSize: 17)),
                          ],
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: PrimaryButton(
                          label: saving
                              ? 'Saving…'
                              : stage == _lastInput
                              ? 'Save property'
                              : stage == 6
                              ? widget.doneLabel
                              : 'Next',
                          icon: stage == _lastInput
                              ? Icons.check
                              : Icons.chevron_right,
                          onPressed: saving ? null : _next,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
        ],
      ),
    ),
  );

  Widget _picker() => StreamBuilder<List<BrokerProperty>>(
    stream: properties,
    builder: (context, snapshot) {
      final values = snapshot.data ?? const <BrokerProperty>[];
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _FieldLabel(
            icon: 'building',
            label: 'My properties (${values.length})',
          ),
          const SizedBox(height: 12),
          if (snapshot.hasError) ...[
            const Text(
              'Could not load your properties. Check your connection.',
              style: TextStyle(color: AppColors.error),
            ),
          ] else if (!snapshot.hasData)
            const Center(child: CircularProgressIndicator()),
          OutlinedButton(
            onPressed: snapshot.hasData && !snapshot.hasError
                ? () => _chooseProperty(values)
                : null,
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(64),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(10),
              ),
              side: const BorderSide(color: AppColors.border),
            ),
            child: const Row(
              children: [
                Icon(Icons.search, size: 24),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Search & select a property',
                    style: TextStyle(fontSize: 17, color: AppColors.muted),
                  ),
                ),
                Icon(Icons.expand_more, color: AppColors.muted),
              ],
            ),
          ),
          const SizedBox(height: 22),
          const Row(
            children: [
              Expanded(child: Divider(color: AppColors.border)),
              Padding(
                padding: EdgeInsets.symmetric(horizontal: 12),
                child: Text('or', style: TextStyle(color: AppColors.muted)),
              ),
              Expanded(child: Divider(color: AppColors.border)),
            ],
          ),
          const SizedBox(height: 22),
          _DashedAction(
            onPressed: _startNewProperty,
            child: const Column(
              children: [
                CircleAvatar(
                  radius: 28,
                  backgroundColor: AppColors.primary,
                  child: Icon(Icons.add, size: 30, color: Colors.white),
                ),
                SizedBox(height: 10),
                Text(
                  'Add new property',
                  style: TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w600,
                    color: AppColors.primaryDark,
                  ),
                ),
              ],
            ),
          ),
        ],
      );
    },
  );

  /// Step: the name the broker wants for this property.
  Widget _nameField() => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      TextField(
        key: const ValueKey('property-name'),
        controller: name,
        autofocus: true,
        textCapitalization: TextCapitalization.words,
        textInputAction: TextInputAction.next,
        onSubmitted: (_) => _next(),
        style: const TextStyle(
          fontSize: 18,
          height: 24 / 18,
          color: AppColors.heading,
        ),
        decoration: InputDecoration(
          errorText: bad.contains('name')
              ? 'Type a name for the property'
              : null,
          labelText: 'Property name',
          hintText: 'For example: Flat 402, Madhapur',
          contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 18),
        ),
      ),
      const SizedBox(height: 10),
      const Text(
        'Only you see this name. You can change it later.',
        style: TextStyle(fontSize: 14, height: 19 / 14, color: AppColors.muted),
      ),
    ],
  );

  /// Sale deed and old rent agreement are locked for now (Aman, 20 Dec 2026).
  /// Set to true to open them again.
  static const _papersOpen = false;

  /// Step: add details yourself (main way), or from a sale deed / old rent agreement.
  Widget _howToAdd() {
    Widget option(
      String value,
      IconData icon,
      String title,
      String sub, {
      bool recommended = false,
      bool locked = false,
    }) {
      final on = addWay == value;
      return Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: Material(
          color: on ? AppColors.primarySoft : Colors.white,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(20),
            side: BorderSide(
              color: on ? AppColors.primary : AppColors.border,
              width: on ? 2 : 1,
            ),
          ),
          child: InkWell(
            key: ValueKey('add-way-$value'),
            borderRadius: BorderRadius.circular(20),
            onTap: locked
                ? null
                : () => setState(() {
                    addWay = value;
                    error = null;
                  }),
            child: Padding(
              padding: EdgeInsets.all(recommended ? 18 : 16),
              child: Row(
                children: [
                  Container(
                    width: recommended ? 52 : 44,
                    height: recommended ? 52 : 44,
                    decoration: BoxDecoration(
                      color: recommended
                          ? AppColors.primary
                          : AppColors.surfaceMuted,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Icon(
                      icon,
                      size: recommended ? 26 : 22,
                      color: recommended
                          ? Colors.white
                          : (locked ? AppColors.muted : AppColors.primaryDark),
                    ),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Flexible(
                              child: Text(
                                title,
                                style: TextStyle(
                                  fontSize: recommended ? 18 : 17,
                                  fontWeight: FontWeight.w600,
                                  color: locked
                                      ? AppColors.muted
                                      : AppColors.heading,
                                ),
                              ),
                            ),
                            if (recommended) ...[
                              const SizedBox(width: 8),
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 8,
                                  vertical: 3,
                                ),
                                decoration: BoxDecoration(
                                  color: AppColors.successSoft,
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: const Text(
                                  'Best',
                                  style: TextStyle(
                                    fontSize: 12.5,
                                    fontWeight: FontWeight.w600,
                                    color: AppColors.success,
                                  ),
                                ),
                              ),
                            ],
                          ],
                        ),
                        const SizedBox(height: 2),
                        Text(
                          sub,
                          style: const TextStyle(
                            fontSize: 14,
                            height: 19 / 14,
                            color: AppColors.muted,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Icon(
                    locked
                        ? Icons.lock_outline
                        : on
                        ? Icons.radio_button_checked
                        : Icons.radio_button_unchecked,
                    color: on ? AppColors.primary : AppColors.muted,
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        option(
          'manual',
          Icons.edit_note,
          'Add details myself',
          'Answer a few quick questions. Takes 2 minutes.',
          recommended: true,
        ),
        const Padding(
          padding: EdgeInsets.fromLTRB(4, 6, 4, 12),
          child: Text(
            'Or let us read a paper',
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w500,
              color: AppColors.muted,
            ),
          ),
        ),
        option(
          'saleDeed',
          Icons.description_outlined,
          'Upload sale deed',
          _papersOpen ? 'We fill the details from it. You check them.' : 'Coming soon',
          locked: !_papersOpen,
        ),
        option(
          'oldAgreement',
          Icons.history_edu_outlined,
          'Upload old rent agreement',
          _papersOpen ? 'We fill the details from it. You check them.' : 'Coming soon',
          locked: !_papersOpen,
        ),
      ],
    );
  }

  /// Reading papers needs the backend. Say so plainly and offer the main way.
  Future<void> _uploadNotReady() async {
    final paper = addWay == 'saleDeed' ? 'sale deed' : 'old rent agreement';
    final manual = await showModalBottomSheet<bool>(
      context: context,
      showDragHandle: true,
      backgroundColor: Colors.white,
      builder: (sheet) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 0, 24, 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Reading a $paper is coming soon',
                style: const TextStyle(
                  fontSize: 22,
                  height: 28 / 22,
                  fontWeight: FontWeight.w700,
                  color: AppColors.heading,
                ),
              ),
              const SizedBox(height: 6),
              const Text(
                'For now, add the details yourself. It takes 2 minutes.',
                style: TextStyle(
                  fontSize: 16,
                  height: 23 / 16,
                  color: AppColors.muted,
                ),
              ),
              const SizedBox(height: 20),
              PrimaryButton(
                label: 'Add details myself',
                onPressed: () => Navigator.pop(sheet, true),
              ),
              const SizedBox(height: 4),
              Center(
                child: TextButton(
                  onPressed: () => Navigator.pop(sheet, false),
                  child: const Text('Go back'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
    if (manual == true && mounted) {
      setState(() {
        addWay = 'manual';
        stage = 3;
        error = null;
      });
    }
  }

  /// The box whose suggestions are open ('area' · 'society'), or null.
  String? _suggesting;

  Widget _part(
    TextEditingController c,
    String label,
    String? key,
    String? need,
  ) {
    final kind = key ?? 'society';
    final suggest = BrokerPropertyScreen.placeSuggestions;
    final typed = c.text.trim();
    final options = suggest != null && (kind == 'area' || kind == 'society') && _suggesting == kind && typed.length >= 3
        ? suggest(typed, kind, city.text).where((o) => o.toLowerCase() != typed.toLowerCase()).toList()
        : const <String>[];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TextField(
          key: ValueKey('property-$kind'),
          controller: c,
          textCapitalization: TextCapitalization.words,
          onChanged: suggest == null ? null : (_) => setState(() => _suggesting = kind),
          style: const TextStyle(
            fontSize: 18,
            height: 24 / 18,
            color: AppColors.heading,
          ),
          decoration: InputDecoration(
            labelText: label,
            helperText: kind == 'area' && suggest != null && !legacy && city.text.trim().isEmpty ? 'Choose the city first to see its areas' : null,
            errorText: key != null && bad.contains(key) ? need : null,
          ),
        ),
        if (options.isNotEmpty)
          Container(
            key: ValueKey('property-$kind-suggestions'),
            margin: const EdgeInsets.only(top: 6),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: AppColors.border),
            ),
            child: Column(
              children: [
                for (final o in options.take(6))
                  ListTile(
                    dense: true,
                    leading: const Icon(Icons.place_outlined, size: 20),
                    title: Text(o, style: const TextStyle(fontSize: 15.5)),
                    onTap: () => setState(() {
                      c.text = o;
                      c.selection = TextSelection.collapsed(offset: o.length);
                      _suggesting = null;
                      bad.remove(key);
                    }),
                  ),
              ],
            ),
          ),
      ],
    );
  }

  Future<void> _pickCity() async {
    FocusScope.of(context).unfocus();
    final picked = await showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      backgroundColor: Colors.white,
      builder: (_) => _CitySheet(current: city.text),
    );
    if (picked == null || !mounted) return;
    setState(() {
      // An area picked from the other city's list is wrong now. Typed ones stay.
      final typed = area.text.trim();
      if (cityNamed(picked) != cityNamed(city.text) && areasOf(city.text).contains(typed) && !areasOf(picked).contains(typed)) {
        area.clear();
      }
      city.text = picked;
      _suggesting = null;
      bad.remove('city');
    });
  }

  Widget _cityField() => Semantics(
    button: true,
    child: InkWell(
      key: const ValueKey('property-city'),
      borderRadius: BorderRadius.circular(16),
      onTap: _pickCity,
      child: InputDecorator(
        isEmpty: city.text.trim().isEmpty,
        decoration: InputDecoration(
          labelText: 'City',
          suffixIcon: const Icon(Icons.expand_more, color: AppColors.muted),
          errorText: bad.contains('city') ? 'Choose the city' : null,
        ),
        child: Text(city.text, style: const TextStyle(fontSize: 18, height: 24 / 18, color: AppColors.heading)),
      ),
    ),
  );

  Widget _addressFields() => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      // City first: the area box suggests places in that city.
      _cityField(),
      const SizedBox(height: 14),
      // Address in parts: flat stays private, the rest can be shown.
      _part(
        flat,
        'Flat / house number',
        'flat',
        'Type the flat or house number',
      ),
      const Padding(
        padding: EdgeInsets.only(top: 6, left: 4),
        child: Row(
          children: [
            Icon(Icons.lock_outline, size: 15, color: AppColors.success),
            SizedBox(width: 6),
            Expanded(
              child: Text(
                'Only you see the flat number. Tenants never do.',
                style: TextStyle(fontSize: 13.5, color: AppColors.success),
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: 14),
      _part(society, 'Society / building name (if any)', null, null),
      const SizedBox(height: 14),
      _part(area, 'Area / locality', 'area', 'Type the area'),
      const SizedBox(height: 26),
      TextField(
        key: const ValueKey('property-size'),
        controller: size,
        style: const TextStyle(
          fontSize: 22,
          height: 26 / 22,
          fontWeight: FontWeight.w600,
          color: AppColors.heading,
        ),
        keyboardType: const TextInputType.numberWithOptions(decimal: true),
        inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9.]'))],
        decoration: InputDecoration(
          errorText: bad.contains('size') ? 'Enter a valid size' : null,
          labelText: 'Size',
          suffixIcon: Padding(
            padding: EdgeInsets.symmetric(horizontal: 16),
            child: Center(
              widthFactor: 1,
              heightFactor: 1,
              child: Text(
                'sq ft',
                style: TextStyle(
                  fontFamily: 'Roboto',
                  fontSize: 16,
                  color: AppColors.muted,
                ),
              ),
            ),
          ),
          suffixIconConstraints: BoxConstraints(minHeight: 60),
          contentPadding: EdgeInsets.symmetric(horizontal: 16, vertical: 17),
        ),
      ),
      const SizedBox(height: 26),
      const _FieldLabel(icon: 'compass', label: 'Main door faces'),
      const SizedBox(height: 10),
      _choiceGrid(
        [
          'North-West',
          'North',
          'North-East',
          'West',
          '',
          'East',
          'South-West',
          'South',
          'South-East',
        ],
        facing,
        (value) => setState(() => facing = value),
        direction: true,
      ),
      const SizedBox(height: 26),
      Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: _labelCounter(
              'car',
              'Car parking',
              cars,
              (value) => setState(() => cars = value),
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: _labelCounter(
              'bike',
              'Bike parking',
              bikes,
              (value) => setState(() => bikes = value),
            ),
          ),
        ],
      ),
    ],
  );

  Widget _roomFields() => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      _Attention(
        message: bad.contains('rooms') ? 'Choose the rooms' : null,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const _FieldLabel(icon: 'rooms', label: 'BHK'),
            const SizedBox(height: 10),
            _choiceGrid(
              BrokerProperty.roomChoices,
              rooms,
              (value) => setState(() {
                rooms = value;
                error = null;
                bad.remove('rooms');
              }),
            ),
          ],
        ),
      ),
      const SizedBox(height: 26),
      _Attention(
        message: bad.contains('floors')
            ? 'Total floors cannot be less than the floor'
            : null,
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: _labelCounter(
                'floor',
                'Floor',
                floor,
                (value) => setState(() {
                  floor = value;
                  bad.remove('floors');
                }),
                maximum: 200,
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: _labelCounter(
                'building',
                'Total floors',
                totalFloors,
                (value) => setState(() {
                  totalFloors = value;
                  bad.remove('floors');
                }),
                maximum: 200,
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: 26),
      _Attention(
        message: bad.contains('furnishing') ? 'Choose the furnishing' : null,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const _FieldLabel(icon: 'furnished', label: 'Furnished'),
            const SizedBox(height: 10),
            _choiceGrid(
              BrokerProperty.furnishingChoices,
              furnishing,
              (value) => setState(() {
                furnishing = value;
                error = null;
                bad.remove('furnishing');
              }),
              furnished: true,
            ),
          ],
        ),
      ),
    ],
  );

  Widget _choiceGrid(
    List<String> choices,
    String? selection,
    ValueChanged<String> onChanged, {
    bool direction = false,
    bool furnished = false,
  }) => LayoutBuilder(
    builder: (context, constraints) => Wrap(
      spacing: 8,
      runSpacing: 8,
      children: choices.map((choice) {
        final active = choice == selection;
        return SizedBox(
          width: (constraints.maxWidth - 16) / 3,
          child: choice.isEmpty
              ? const SizedBox(
                  height: 54,
                  child: Center(child: _DesignIcon('compass', size: 24)),
                )
              : Semantics(
                  selected: active,
                  button: true,
                  label: choice,
                  child: Material(
                    color: active ? AppColors.primary : AppColors.surfaceMuted,
                    borderRadius: BorderRadius.circular(14),
                    child: InkWell(
                      onTap: () => onChanged(choice),
                      borderRadius: BorderRadius.circular(14),
                      child: Padding(
                        padding: EdgeInsets.symmetric(
                          horizontal: 4,
                          vertical: furnished
                              ? 12
                              : direction
                              ? 8
                              : 14,
                        ),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            if (direction || furnished) ...[
                              Transform.rotate(
                                angle: direction
                                    ? (switch (choice) {
                                            'North-West' => -1,
                                            'North-East' => 1,
                                            'West' => -2,
                                            'East' => 2,
                                            'South-West' => -3,
                                            'South' => 4,
                                            'South-East' => 3,
                                            _ => 0,
                                          }) *
                                          3.141592653589793 /
                                          4
                                    : 0,
                                child: _DesignIcon(
                                  choice.toLowerCase(),
                                  size: furnished ? 24 : 18,
                                  color: active
                                      ? Colors.white
                                      : AppColors.muted,
                                ),
                              ),
                              SizedBox(height: direction ? 3 : 4),
                            ],
                            Text(
                              choice,
                              textAlign: TextAlign.center,
                              style: TextStyle(
                                fontSize: direction
                                    ? 13.5
                                    : furnished
                                    ? 15
                                    : 16,
                                height: direction
                                    ? 17 / 13.5
                                    : furnished
                                    ? 20 / 15
                                    : 24 / 16,
                                fontWeight: active
                                    ? FontWeight.w600
                                    : FontWeight.w500,
                                color: active
                                    ? Colors.white
                                    : AppColors.heading,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
        );
      }).toList(),
    ),
  );

  Widget _labelCounter(
    String icon,
    String label,
    int value,
    ValueChanged<int> onChanged, {
    int maximum = 100,
  }) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      _FieldLabel(icon: icon, label: label),
      const SizedBox(height: 10),
      Container(
        height: 56,
        padding: const EdgeInsets.all(5),
        decoration: BoxDecoration(
          border: Border.all(color: AppColors.border),
          borderRadius: BorderRadius.circular(28),
        ),
        child: _Counter(
          label: label,
          value: value,
          onChanged: onChanged,
          maximum: maximum,
          size: 44,
        ),
      ),
    ],
  );

  Widget _inventoryFields() => Column(
    children: [
      for (final item in inventory.entries)
        Container(
          padding: const EdgeInsets.symmetric(vertical: 10),
          decoration: BoxDecoration(
            border: item.key == inventory.keys.last
                ? null
                : const Border(bottom: BorderSide(color: Color(0xFFEDF1F6))),
          ),
          child: Row(
            children: [
              BrokerProperty.inventoryItems.contains(item.key)
                  ? _DesignIcon(item.key.toLowerCase(), size: 24)
                  : const Icon(
                      Icons.inventory_2_outlined,
                      color: AppColors.muted,
                      size: 24,
                    ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  item.key,
                  style: const TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.w500,
                    color: AppColors.heading,
                  ),
                ),
              ),
              SizedBox(
                width: 136,
                child: _Counter(
                  label: item.key,
                  value: item.value,
                  onChanged: (value) =>
                      setState(() => inventory[item.key] = value),
                ),
              ),
            ],
          ),
        ),
      const SizedBox(height: 18),
      _DashedAction(
        onPressed: _addItem,
        child: const Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.add, color: AppColors.primaryDark, size: 20),
            SizedBox(width: 10),
            Text(
              'Add other item',
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w600,
                color: AppColors.primaryDark,
              ),
            ),
          ],
        ),
      ),
    ],
  );

  Widget _summary() {
    final property = selected!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (justSaved && widget.initialProperty == null && widget.onSelected == null)
          PropertyVisitButton.saved(property),
        if (justSaved) ...[
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            decoration: BoxDecoration(
              color: AppColors.successSoft,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Row(
              children: [
                const CircleAvatar(
                  radius: 20,
                  backgroundColor: Color(0xFF2FA866),
                  child: Icon(Icons.check, size: 22, color: Colors.white),
                ),
                const SizedBox(width: 12),
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Property added',
                        style: TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.w700,
                          color: AppColors.success,
                        ),
                      ),
                      Text(
                        'Saved in My properties',
                        style: TextStyle(fontSize: 14, color: AppColors.muted),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
        ],
        Container(
          decoration: BoxDecoration(
            border: Border.all(color: AppColors.border),
            borderRadius: BorderRadius.circular(20),
          ),
          clipBehavior: Clip.antiAlias,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 18, 20, 14),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        property.displayName,
                        style: const TextStyle(
                          fontSize: 22,
                          height: 28 / 22,
                          fontWeight: FontWeight.w700,
                          color: AppColors.heading,
                        ),
                      ),
                    ),
                    IconButton(
                      onPressed: _editSelected,
                      tooltip: 'Change property details',
                      icon: const Icon(
                        Icons.edit_outlined,
                        color: AppColors.primaryDark,
                      ),
                    ),
                  ],
                ),
              ),
              const Divider(height: 1, color: Color(0xFFEDF1F6)),
              Padding(
                padding: const EdgeInsets.all(12),
                child: LayoutBuilder(
                  builder: (context, constraints) => Wrap(
                    children: [
                      for (final fact in [
                        ('rooms', property.rooms),
                        (
                          'floor',
                          'Floor ${property.floor} of ${property.totalFloors}',
                        ),
                        (
                          'size',
                          property.sizeSqFt == null
                              ? 'Size not added'
                              : '${NumberFormat('#,##0.#', 'en_IN').format(property.sizeSqFt)} sq ft',
                        ),
                        ('furnished', '${property.furnishing} furnished'),
                        (
                          'compass',
                          property.facing == null
                              ? 'Facing not added'
                              : '${property.facing} facing',
                        ),
                        (
                          'car',
                          '${property.carParking} car · ${property.bikeParking} bike',
                        ),
                      ])
                        SizedBox(
                          width: constraints.maxWidth / 3,
                          child: Padding(
                            padding: const EdgeInsets.symmetric(
                              vertical: 12,
                              horizontal: 4,
                            ),
                            child: Column(
                              children: [
                                _DesignIcon(
                                  fact.$1,
                                  size: 26,
                                  color: AppColors.primaryDark,
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  fact.$2,
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(
                                    fontSize: 15,
                                    height: 18 / 15,
                                    color: AppColors.heading,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
              if (widget.askThings)
                Container(
                  color: AppColors.surfaceMuted,
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Things in the house',
                        style: TextStyle(fontSize: 14, color: AppColors.muted),
                      ),
                      const SizedBox(height: 8),
                      if (property.inventory.values.every(
                        (count) => count == 0,
                      ))
                        const Text('No items added'),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final item in property.inventory.entries)
                            if (item.value > 0)
                              Container(
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 12,
                                  vertical: 6,
                                ),
                                decoration: BoxDecoration(
                                  color: Colors.white,
                                  borderRadius: BorderRadius.circular(16),
                                ),
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    if (BrokerProperty.inventoryItems.contains(
                                      item.key,
                                    )) ...[
                                      _DesignIcon(
                                        item.key.toLowerCase(),
                                        color: AppColors.primaryDark,
                                      ),
                                      const SizedBox(width: 6),
                                    ],
                                    Text(
                                      '${item.value} ${item.key}',
                                      style: const TextStyle(
                                        fontSize: 14,
                                        color: AppColors.heading,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                        ],
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }

  void _editSelected() {
    final property = selected!;
    name.text = property.name;
    address.text = property.address;
    flat.text = property.flat;
    society.text = property.society;
    // Older properties saved one address line: keep it as is (in Area).
    legacy =
        property.flat.isEmpty && property.area.isEmpty && property.city.isEmpty;
    area.text = legacy ? property.address : property.area;
    city.text = legacy ? '' : property.city;
    size.text = property.sizeSqFt?.toString() ?? '';
    setState(() {
      rooms = property.rooms;
      furnishing = property.furnishing;
      facing = property.facing;
      floor = property.floor;
      totalFloors = property.totalFloors;
      cars = property.carParking;
      bikes = property.bikeParking;
      inventory
        ..clear()
        ..addAll({for (final name in BrokerProperty.inventoryItems) name: 0})
        ..addAll(property.inventory);
      stage = 1;
    });
  }

  void _startNewProperty() {
    name.clear();
    addWay = 'manual';
    address.clear();
    for (final c in [flat, society, area]) {
      c.clear();
    }
    size.clear();
    setState(() {
      selected = null;
      justSaved = false;
      rooms = furnishing = facing = error = null;
      floor = totalFloors = cars = bikes = 0;
      inventory
        ..clear()
        ..addAll({for (final name in BrokerProperty.inventoryItems) name: 0});
      stage = 1;
    });
  }

  Future<void> _chooseProperty(List<BrokerProperty> values) async {
    final property = await showModalBottomSheet<BrokerProperty>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (context) => _PropertySearch(properties: values),
    );
    if (mounted && property != null) {
      selected = property;
      justSaved = false;
      _editSelected();
      setState(() => stage = 6);
    }
  }

  Future<void> _addItem() async {
    final item = await showDialog<(String, int)>(
      context: context,
      builder: (context) => const _AddInventoryItemDialog(),
    );
    if (!mounted || item == null) return;
    final name = item.$1;
    if (inventory.keys.any(
      (existing) => existing.toLowerCase() == name.toLowerCase(),
    )) {
      setState(() => error = 'That item is already in the list');
      return;
    }
    setState(() {
      inventory[name] = item.$2;
      error = null;
    });
  }

  /// "Send link to owner" or "Add manually". Each Back goes one screen back.
  Future<void> _openChoice() async {
    final label = name.text.trim();
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (choose) => OnboardChooseScreen(
          onLink: () => Navigator.of(choose).push(
            MaterialPageRoute<void>(
              builder: (_) => OnboardNewScreen(
                label: label,
                ownerLink: widget.ownerLink == null ? null : (owner, recipient) => widget.ownerLink!(label, owner, recipient),
                inviteOwner: widget.inviteOwner,
              ),
            ),
          ),
          // Opens like "Send link to owner" does (a new screen slides in).
          onManual: () => Navigator.of(choose).push(
            MaterialPageRoute<void>(
              builder: (_) => BrokerPropertyScreen(
                repository: repository,
                showStepLabel: widget.showStepLabel,
                doneLabel: widget.doneLabel,
                askThings: widget.askThings,
                onSelected: widget.onSelected,
                firstStage: 2,
                initialName: label,
              ),
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _next() async {
    if (stage == 1) {
      if (name.text.trim().length < 2) {
        setState(
          () => bad
            ..clear()
            ..add('name'),
        );
        return;
      }
      if (widget.askHowToAdd && selected == null) {
        await _openChoice();
        return;
      }
      // Editing a saved property: no need to ask how to add details again.
      setState(() {
        stage = selected != null ? 3 : 2;
        error = null;
      });
      return;
    }
    if (stage == 2) {
      if (addWay != 'manual') {
        await _uploadNotReady();
        return;
      }
      setState(() {
        stage = 3;
        error = null;
      });
      return;
    }
    if (stage == 6) {
      if (selected!.validationError != null) {
        setState(
          () => error =
              '${selected!.validationError} Tap edit to update this field.',
        );
        return;
      }
      if (widget.onSelected != null) {
        widget.onSelected!(selected!);
      } else {
        context.push('/broker/agreement', extra: selected);
      }
      return;
    }
    // Mark every part that needs attention at once (red, in place).
    final need = <String>{
      if (stage == 3 && !legacy && flat.text.trim().isEmpty) 'flat',
      if (stage == 3 && area.text.trim().length < 2) 'area',
      if (stage == 3 && !legacy && city.text.trim().length < 2) 'city',
      if (stage == 3 &&
          size.text.isNotEmpty &&
          (double.tryParse(size.text) == null || double.parse(size.text) <= 0))
        'size',
      if (stage == 4 && rooms == null) 'rooms',
      if (stage == 4 && totalFloors < floor) 'floors',
      if (stage == 4 && furnishing == null) 'furnishing',
    };
    if (need.isNotEmpty) {
      setState(
        () => bad
          ..clear()
          ..addAll(need),
      );
      return;
    }
    if (stage < _lastInput) {
      setState(() {
        stage++;
        error = null;
        bad.clear();
      });
      return;
    }
    final property = BrokerProperty(
      id: selected?.id ?? '',
      name: name.text.trim(),
      address: BrokerProperty.compose(
        flat: flat.text,
        society: society.text,
        area: area.text,
        city: city.text,
      ),
      // An older one-line address left as is stays one line.
      flat: flat.text.trim(),
      society: society.text.trim(),
      area: _oneLine ? '' : area.text.trim(),
      city: city.text.trim(),
      rooms: rooms!,
      floor: floor,
      totalFloors: totalFloors,
      furnishing: furnishing!,
      sizeSqFt: double.tryParse(size.text),
      facing: facing,
      carParking: cars,
      bikeParking: bikes,
      inventory: inventory,
    );
    setState(() {
      saving = true;
      error = null;
    });
    try {
      final saved = await repository.save(property);
      if (mounted) {
        setState(() {
          selected = saved;
          justSaved = true;
          stage = 6;
        });
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => error =
              'Could not save your property. Check your connection and property agent approval, then try again.',
        );
      }
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }
}

/// Pick a city: the list, a search box, and "Use …" for a city not listed.
class _CitySheet extends StatefulWidget {
  const _CitySheet({required this.current});
  final String current;

  @override
  State<_CitySheet> createState() => _CitySheetState();
}

class _CitySheetState extends State<_CitySheet> {
  String typed = '';

  @override
  Widget build(BuildContext context) {
    final cities = citiesMatching(typed);
    final other = typed.trim();
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: SizedBox(
        height: MediaQuery.sizeOf(context).height * .62,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Padding(
              padding: EdgeInsets.fromLTRB(24, 0, 24, 14),
              child: Text(
                'Which city is the house in?',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: AppColors.heading),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 24),
              child: TextField(
                key: const ValueKey('city-search'),
                textCapitalization: TextCapitalization.words,
                decoration: const InputDecoration(labelText: 'Search city', prefixIcon: Icon(Icons.search)),
                onChanged: (v) => setState(() => typed = v),
              ),
            ),
            const SizedBox(height: 8),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(12, 0, 12, 16),
                children: [
                  for (final c in cities)
                    ListTile(
                      leading: const Icon(Icons.location_city_outlined, color: AppColors.primaryDark),
                      title: Text(c, style: const TextStyle(fontSize: 17, color: AppColors.heading)),
                      trailing: c == cityNamed(widget.current) ? const Icon(Icons.check, color: AppColors.primary) : null,
                      onTap: () => Navigator.of(context).pop(c),
                    ),
                  if (other.length >= 2 && !cities.contains(cityNamed(other)))
                    ListTile(
                      key: const ValueKey('city-other'),
                      leading: const Icon(Icons.add_location_alt_outlined, color: AppColors.primaryDark),
                      title: Text('Use “$other”', style: const TextStyle(fontSize: 17, color: AppColors.heading)),
                      onTap: () => Navigator.of(context).pop(other),
                    ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _AddInventoryItemDialog extends StatefulWidget {
  const _AddInventoryItemDialog();

  @override
  State<_AddInventoryItemDialog> createState() =>
      _AddInventoryItemDialogState();
}

class _AddInventoryItemDialogState extends State<_AddInventoryItemDialog> {
  final controller = TextEditingController();
  int count = 1;

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Dialog(
    backgroundColor: Colors.white,
    surfaceTintColor: Colors.transparent,
    insetPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
    child: SingleChildScrollView(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 22, 20, 18),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const Expanded(
                  child: Text(
                    'Add item',
                    style: TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w700,
                      color: AppColors.heading,
                    ),
                  ),
                ),
                IconButton(
                  onPressed: () => Navigator.pop(context),
                  tooltip: 'Close',
                  icon: const Icon(Icons.close),
                ),
              ],
            ),
            const SizedBox(height: 20),
            TextField(
              controller: controller,
              autofocus: true,
              maxLength: 60,
              textCapitalization: TextCapitalization.words,
              onChanged: (_) => setState(() {}),
              decoration: const InputDecoration(
                labelText: 'Item name, for example Chimney',
                counterText: '',
              ),
            ),
            const SizedBox(height: 20),
            const _FieldLabel(icon: 'plus', label: 'How many'),
            const SizedBox(height: 10),
            Container(
              height: 56,
              padding: const EdgeInsets.all(5),
              decoration: BoxDecoration(
                border: Border.all(color: AppColors.border),
                borderRadius: BorderRadius.circular(28),
              ),
              child: _Counter(
                label: 'new item count',
                value: count,
                size: 44,
                onChanged: (value) => setState(() => count = value),
              ),
            ),
            const SizedBox(height: 20),
            PrimaryButton(
              label: 'Add',
              icon: Icons.check,
              onPressed: controller.text.trim().isEmpty || count == 0
                  ? null
                  : () =>
                        Navigator.pop(context, (controller.text.trim(), count)),
            ),
          ],
        ),
      ),
    ),
  );
}

class _DesignIcon extends StatelessWidget {
  const _DesignIcon(this.name, {this.size = 16, this.color = AppColors.muted});
  final String name;
  final double size;
  final Color color;
  @override
  Widget build(BuildContext context) => SvgPicture.asset(
    'assets/design/property-$name.svg',
    width: size,
    height: size,
    colorFilter: ColorFilter.mode(color, BlendMode.srcIn),
  );
}

/// Wraps a section; when [message] is set the whole section turns red.
class _Attention extends StatelessWidget {
  const _Attention({required this.child, this.message});
  final Widget child;
  final String? message;

  @override
  Widget build(BuildContext context) => AnimatedContainer(
    duration: const Duration(milliseconds: 200),
    padding: EdgeInsets.all(message == null ? 0 : 12),
    decoration: BoxDecoration(
      color: message == null ? Colors.transparent : AppColors.errorSoft,
      borderRadius: BorderRadius.circular(18),
      border: Border.all(
        color: message == null ? Colors.transparent : AppColors.error,
        width: 1.4,
      ),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        child,
        if (message != null) ...[
          const SizedBox(height: 10),
          Row(
            children: [
              const Icon(Icons.error_outline, size: 18, color: AppColors.error),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  message!,
                  style: const TextStyle(
                    fontSize: 14.5,
                    color: AppColors.error,
                  ),
                ),
              ),
            ],
          ),
        ],
      ],
    ),
  );
}

class _FieldLabel extends StatelessWidget {
  const _FieldLabel({required this.icon, required this.label});
  final String icon;
  final String label;
  @override
  Widget build(BuildContext context) => Row(
    children: [
      _DesignIcon(icon),
      const SizedBox(width: 6),
      Expanded(
        child: Text(
          label,
          style: const TextStyle(
            fontSize: 14,
            height: 16 / 14,
            fontWeight: FontWeight.w500,
            color: AppColors.muted,
          ),
        ),
      ),
    ],
  );
}

class _CircleAction extends StatelessWidget {
  const _CircleAction({
    required this.icon,
    required this.label,
    required this.onPressed,
  });
  final String icon;
  final String label;
  final VoidCallback onPressed;
  @override
  Widget build(BuildContext context) => Material(
    color: Colors.white,
    elevation: 1,
    shadowColor: AppColors.heading.withValues(alpha: .1),
    surfaceTintColor: Colors.transparent,
    shape: const CircleBorder(side: BorderSide(color: AppColors.border)),
    child: InkWell(
      onTap: onPressed,
      customBorder: const CircleBorder(),
      child: SizedBox(
        width: 48,
        height: 48,
        child: Semantics(
          button: true,
          label: label,
          child: Center(
            child: _DesignIcon(icon, size: 20, color: AppColors.heading),
          ),
        ),
      ),
    ),
  );
}

/// − value +. The number can also be tapped and typed on the keypad
/// (high floors, big counts), kept between 0 and [maximum].
class _Counter extends StatefulWidget {
  const _Counter({
    required this.label,
    required this.value,
    required this.onChanged,
    this.maximum = 100,
    this.size = 40,
  });
  final String label;
  final int value;
  final int maximum;
  final double size;
  final ValueChanged<int> onChanged;

  @override
  State<_Counter> createState() => _CounterState();
}

class _CounterState extends State<_Counter> {
  late final text = TextEditingController(text: '${widget.value}');
  final focus = FocusNode();

  @override
  void initState() {
    super.initState();
    focus.addListener(() {
      if (focus.hasFocus) {
        text.selection = TextSelection(baseOffset: 0, extentOffset: text.text.length);
      } else if (text.text != '${widget.value}') {
        text.text = '${widget.value}';
      }
    });
  }

  @override
  void didUpdateWidget(_Counter old) {
    super.didUpdateWidget(old);
    if (!focus.hasFocus && text.text != '${widget.value}') text.text = '${widget.value}';
  }

  @override
  void dispose() {
    text.dispose();
    focus.dispose();
    super.dispose();
  }

  void _typed(String raw) {
    if (raw.isEmpty) return;
    final n = int.parse(raw);
    final v = n > widget.maximum ? widget.maximum : n;
    if (v != n) {
      text.text = '$v';
      text.selection = TextSelection.collapsed(offset: text.text.length);
    }
    if (v != widget.value) widget.onChanged(v);
  }

  void _step(int v) {
    focus.unfocus();
    text.text = '$v';
    widget.onChanged(v);
  }

  @override
  Widget build(BuildContext context) {
    final value = widget.value;
    final size = widget.size;
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        _control('minus', 'Decrease ${widget.label}', value > 0 ? () => _step(value - 1) : null),
        Expanded(
          child: TextField(
            controller: text,
            focusNode: focus,
            keyboardType: TextInputType.number,
            inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter('${widget.maximum}'.length)],
            textAlign: TextAlign.center,
            onChanged: _typed,
            onTapOutside: (_) => focus.unfocus(),
            onSubmitted: (_) => focus.unfocus(),
            style: TextStyle(
              fontSize: size == 44 ? 22 : 20,
              fontWeight: FontWeight.w700,
              color: value == 0 ? const Color(0xFF8C99AB) : AppColors.heading,
            ),
            decoration: InputDecoration(
              isDense: true,
              filled: false,
              border: InputBorder.none,
              enabledBorder: InputBorder.none,
              focusedBorder: InputBorder.none,
              contentPadding: EdgeInsets.zero,
              semanticCounterText: widget.label,
            ),
          ),
        ),
        _control('plus', 'Increase ${widget.label}', value < widget.maximum ? () => _step(value + 1) : null),
      ],
    );
  }

  Widget _control(String icon, String tooltip, VoidCallback? action) => Tooltip(
    message: tooltip,
    child: Semantics(
      button: true,
      label: tooltip,
      enabled: action != null,
      child: Material(
        color: action == null
            ? const Color(0xFFEDF1F6)
            : icon == 'plus'
            ? AppColors.primary
            : AppColors.primarySoft,
        shape: const CircleBorder(),
        child: InkWell(
          onTap: action,
          customBorder: const CircleBorder(),
          child: SizedBox(
            width: widget.size,
            height: widget.size,
            child: Center(
              child: _DesignIcon(
                icon,
                size: 20,
                color: action == null
                    ? const Color(0xFF8C99AB)
                    : icon == 'plus'
                    ? Colors.white
                    : AppColors.primary,
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class _DashedAction extends StatelessWidget {
  const _DashedAction({required this.child, required this.onPressed});
  final Widget child;
  final VoidCallback onPressed;
  @override
  Widget build(BuildContext context) => CustomPaint(
    painter: _DashedBorder(),
    child: Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onPressed,
        borderRadius: BorderRadius.circular(20),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(vertical: 17, horizontal: 16),
          child: child,
        ),
      ),
    ),
  );
}

class _DashedBorder extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final path = Path()
      ..addRRect(
        RRect.fromRectAndRadius(Offset.zero & size, const Radius.circular(20)),
      );
    final paint = Paint()
      ..color = const Color(0xFF9DB2FF)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1;
    for (final metric in path.computeMetrics()) {
      for (double distance = 0; distance < metric.length; distance += 6) {
        canvas.drawPath(
          metric.extractPath(distance, (distance + 3).clamp(0, metric.length)),
          paint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _PropertySearch extends StatefulWidget {
  const _PropertySearch({required this.properties});
  final List<BrokerProperty> properties;
  @override
  State<_PropertySearch> createState() => _PropertySearchState();
}

class _PropertySearchState extends State<_PropertySearch> {
  String query = '';
  @override
  Widget build(BuildContext context) {
    final matches = widget.properties
        .where(
          (property) =>
              property.displayName.toLowerCase().contains(
                query.toLowerCase(),
              ) ||
              property.address.toLowerCase().contains(query.toLowerCase()),
        )
        .toList();
    return SafeArea(
      child: Padding(
        padding: EdgeInsets.fromLTRB(
          24,
          8,
          24,
          MediaQuery.viewInsetsOf(context).bottom + 20,
        ),
        child: SizedBox(
          height: MediaQuery.sizeOf(context).height * .65,
          child: Column(
            children: [
              TextField(
                autofocus: true,
                decoration: const InputDecoration(
                  hintText: 'Search properties',
                  prefixIcon: Icon(Icons.search),
                ),
                onChanged: (value) => setState(() => query = value),
              ),
              const SizedBox(height: 12),
              Expanded(
                child: matches.isEmpty
                    ? const Center(
                        child: Text('No properties found. Add a new property.'),
                      )
                    : ListView.builder(
                        itemCount: matches.length,
                        itemBuilder: (context, index) => ListTile(
                          title: Text(matches[index].address),
                          subtitle: Text(matches[index].rooms),
                          trailing: const Icon(Icons.chevron_right),
                          onTap: () => Navigator.pop(context, matches[index]),
                        ),
                      ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
