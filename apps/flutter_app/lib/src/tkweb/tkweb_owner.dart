import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/auth/presentation/approved_auth_widgets.dart';
import '../features/broker/data/broker_property_repository.dart';
import '../features/broker/data/private_documents.dart';
import '../features/broker/presentation/broker_property_screen.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../features/broker/presentation/private_documents_screen.dart';
import '../tk2/tk2_cloud.dart';
import '../tk2/tk2_listing.dart';
import '../tk2/tk2_store.dart';
import '../tk2/tk2_sync.dart';
import 'tkweb_auth.dart';
import 'tkweb_close.dart';
import 'tkweb_session.dart';

Route<void> _route(Widget page) => MaterialPageRoute<void>(builder: (_) => page);

/// Owner opens the broker's invite (WhatsApp link): what we ask, then sign up.
class TkwOwnerInvite extends StatefulWidget {
  const TkwOwnerInvite({required this.brokerName, required this.houseName, this.inviteId, this.papersOnly = false, super.key});
  final bool papersOnly;
  final String brokerName;
  final String houseName;
  final String? inviteId;

  @override
  State<TkwOwnerInvite> createState() => _TkwOwnerInviteState();
}

class _TkwOwnerInviteState extends State<TkwOwnerInvite> {
  bool busy = false;
  Tk2OwnerInvite? sent;
  String? error;

  bool get submitted => sent != null;

  Future<void> _begin() async {
    final nav = Navigator.of(context);
    final id = widget.inviteId;
    var brokerName = widget.brokerName;
    if (id != null) {
      setState(() {
        busy = true;
        error = null;
      });
      try {
        final result = await Tk2Store.instance.sync!.claimInvite(id, TkwSession.instance.name);
        unawaited(Tk2Cloud.addOwnerRole());
        brokerName = result.brokerName;
        // House already sent, or the broker only needs papers: no house form.
        if (result.listingId.isNotEmpty || result.papersOnly) {
          if (!mounted) return;
          nav.popUntil((r) => r.isFirst);
          setState(() {
            busy = false;
            sent = result;
          });
          if (result.papersOnly && result.papers.isEmpty) await _papers();
          return;
        }
      } catch (_) {
        if (!mounted) return;
        nav.popUntil((r) => r.isFirst);
        setState(() {
          busy = false;
          error = 'Use the phone number or email your property agent sent this link to.';
        });
        return;
      }
    }
    if (!mounted) return;
    setState(() => busy = false);
    nav.popUntil((r) => r.isFirst);
    nav.push(_route(TkwOwnerCount(brokerName: brokerName)));
  }

  /// The papers page of this link; what was sent shows when they come back.
  Future<void> _papers() async {
    final link = sent!;
    final house = link.listingId.isEmpty ? 'invite-${widget.inviteId}' : link.listingId;
    final a = TkwSession.instance.owner(house);
    if (link.owners > 0) a['owners'] = link.owners;
    await Navigator.of(context).push(_route(TkwOwnerDocs(houseId: house, brokerName: link.brokerName, inviteId: widget.inviteId)));
    final docs = a['docs'];
    if (!mounted || docs is! Map || docs.isEmpty) return;
    setState(() => sent = (
      brokerName: link.brokerName,
      listingId: link.listingId,
      papersOnly: link.papersOnly,
      papers: Map<String, String>.from(docs),
      owners: link.owners,
    ));
  }

  void _start() {
    if (TkwSession.instance.signedIn && error == null) {
      _begin();
      return;
    }
    Navigator.of(context).push(_route(TkwSignUp(
      allowEmail: true,
      subtitle: 'Your name, and your phone or email. We send a code to check it is you.',
      onDone: _begin,
    )));
  }

  @override
  Widget build(BuildContext context) => ApprovedAuthScaffold(
    showBack: false,
    header: const ApprovedLoginHero(),
    footer: PrimaryButton(
      label: !submitted
          ? 'Start'
          : sent!.papers.isEmpty
          ? 'Upload documents'
          : 'Send documents again',
      icon: Icons.chevron_right,
      loading: busy,
      onPressed: busy
          ? null
          : submitted
          ? _papers
          : _start,
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(widget.papersOnly ? 'Send your documents' : 'Add your house', style: Theme.of(context).textTheme.displaySmall),
        const SizedBox(height: 8),
        Text.rich(
          TextSpan(
            children: [
              TextSpan(
                text: widget.brokerName.isEmpty ? 'Your agent' : widget.brokerName,
                style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.heading),
              ),
              TextSpan(
                text: widget.papersOnly
                    ? ' asked you for the documents of your house. We need them for the rent agreement.'
                    : widget.houseName.isEmpty
                    ? ' asked you to add your house on TrustKeyper. It takes about 5 minutes.'
                    : ' asked you to add ${widget.houseName} on TrustKeyper. It takes about 5 minutes.',
              ),
            ],
          ),
          style: const TextStyle(fontSize: 16, height: 23 / 16, color: AppColors.muted),
        ),
        if (error != null) ...[const SizedBox(height: 12), OnbBanner(error!, kind: 'need', icon: Icons.error_outline)],
        if (submitted && sent!.listingId.isNotEmpty) ...[const SizedBox(height: 12), const OnbBanner('Your house details were already sent.', kind: 'ok', icon: Icons.check_circle_outline)],
        if (submitted && sent!.papers.isNotEmpty) ...[
          const SizedBox(height: 12),
          const OnbBanner('Your documents were received.', kind: 'ok', icon: Icons.check_circle_outline),
        ],
        const SizedBox(height: 18),
        for (final (icon, title, sub) in widget.papersOnly ? const [
          (Icons.badge_outlined, 'Aadhaar card', 'Front and back, for every owner'),
          (Icons.home_work_outlined, 'Ownership proof', "First page with the owner's name"),
          (Icons.account_balance_outlined, 'Bank details for the rent', 'A cancelled cheque or passbook page'),
        ] : const [
          (Icons.home_work_outlined, 'About the house', 'Address, rooms, size, furnishing'),
          (Icons.currency_rupee, 'Rent and who can rent', 'Rent, deposit, tenants, pets'),
          (Icons.event_available_outlined, 'Visits and photos', 'When people can come and see it'),
          (Icons.key_outlined, 'Keys', 'Who has them, for visits'),
        ]) ...[OnbRow(icon: icon, title: title, subtitle: sub, chevron: false), const SizedBox(height: 10)],
        const SizedBox(height: 4),
        widget.papersOnly ? const OnbBanner(
          'Only your property agent and TrustKeyper see these.',
          kind: 'ok',
          icon: Icons.lock_outline,
        ) : const OnbBanner(
          'Your flat number, phone and key details are only for your property agent and TrustKeyper. Tenants never see them.',
          kind: 'ok',
          icon: Icons.lock_outline,
        ),
      ],
    ),
  );
}

/// Same "How many owners?" question as the main app's owner flow, then "Are you one of them?".
class TkwOwnerCount extends StatefulWidget {
  const TkwOwnerCount({required this.brokerName, super.key});
  final String brokerName;

  @override
  State<TkwOwnerCount> createState() => _TkwOwnerCountState();
}

class _TkwOwnerCountState extends State<TkwOwnerCount> {
  int owners = 1;
  bool? me;
  bool bad = false;

  void _next() {
    if (me == null) return setState(() => bad = true);
    final store = Tk2Store.instance;
    Navigator.of(context).push(
      _route(
        BrokerPropertyScreen(
          repository: Tk2PropertyRepository(store),
          showStepLabel: false,
          askThings: false,
          firstStage: 3,
          initialName: 'My house',
          initialCity: '',
          heading: 'Your house',
          doneLabel: 'Next: rent',
          onSelected: (BrokerProperty p) {
            TkwSession.instance.owner(p.id)
              ..['owners'] = owners
              ..['ownerIsMe'] = me;
            TkwSession.instance.save();
            Navigator.of(context).push(
              _route(
                Tk2ListingForm(
                  store: store,
                  id: p.id,
                  isNew: true,
                  ownerMode: true,
                  onDone: () => Navigator.of(context).push(_route(TkwOwnerKeys(houseId: p.id, brokerName: widget.brokerName))),
                ),
              ),
            );
          },
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => OnbPage(
    title: 'Owner details',
    onBack: () => Navigator.of(context).maybePop(),
    footer: [PrimaryButton(label: 'Next', icon: Icons.chevron_right, onPressed: _next)],
    children: [
      const SizedBox(height: 8),
      Center(
        child: Container(
          width: 80,
          height: 80,
          decoration: const BoxDecoration(color: AppColors.primarySoft, shape: BoxShape.circle),
          child: const Icon(Icons.people_outline, size: 36, color: AppColors.primaryDark),
        ),
      ),
      const SizedBox(height: 16),
      const Center(
        child: Text(
          'How many owners?',
          style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.heading),
        ),
      ),
      const SizedBox(height: 6),
      const Center(
        child: Text('Everyone whose name is on the house documents.', style: TextStyle(fontSize: 15, color: AppColors.muted)),
      ),
      const SizedBox(height: 18),
      Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          _round(Icons.remove, owners > 1 ? () => setState(() => owners--) : null),
          Container(
            width: 96,
            height: 80,
            margin: const EdgeInsets.symmetric(horizontal: 18),
            alignment: Alignment.center,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: AppColors.primary, width: 1.6),
            ),
            child: AnimatedSwitcher(
              duration: const Duration(milliseconds: 180),
              transitionBuilder: (c, a) => ScaleTransition(scale: a, child: c),
              child: Text(
                '$owners',
                key: ValueKey(owners),
                style: const TextStyle(fontSize: 40, fontWeight: FontWeight.w700, color: AppColors.heading),
              ),
            ),
          ),
          _round(Icons.add, owners < 9 ? () => setState(() => owners++) : null, filled: true),
        ],
      ),
      const SizedBox(height: 32),
      AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: EdgeInsets.all(bad ? 12 : 0),
        decoration: BoxDecoration(
          color: bad ? AppColors.errorSoft : Colors.transparent,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: bad ? AppColors.error : Colors.transparent, width: 1.4),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              owners == 1 ? 'Are you the owner?' : 'Are you one of the owners?',
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading),
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                for (final v in const [true, false]) ...[
                  Expanded(
                    child: _choice(
                      v ? 'Yes' : 'No',
                      me == v,
                      () => setState(() {
                        me = v;
                        bad = false;
                      }),
                    ),
                  ),
                  if (v) const SizedBox(width: 12),
                ],
              ],
            ),
            if (bad) ...[
              const SizedBox(height: 10),
              const Row(
                children: [
                  Icon(Icons.error_outline, size: 18, color: AppColors.error),
                  SizedBox(width: 6),
                  Text('Choose one', style: TextStyle(fontSize: 14.5, color: AppColors.error)),
                ],
              ),
            ],
          ],
        ),
      ),
    ],
  );

  Widget _round(IconData icon, VoidCallback? onTap, {bool filled = false}) => Material(
    color: onTap == null ? const Color(0xFFE6EAF0) : (filled ? AppColors.primary : const Color(0xFFE6EAF0)),
    shape: const CircleBorder(),
    child: InkWell(
      customBorder: const CircleBorder(),
      onTap: onTap,
      child: SizedBox(width: 56, height: 56, child: Icon(icon, color: filled && onTap != null ? Colors.white : AppColors.muted)),
    ),
  );

  Widget _choice(String label, bool on, VoidCallback onTap) => Material(
    color: on ? AppColors.primary : AppColors.surfaceMuted,
    borderRadius: BorderRadius.circular(16),
    child: InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: onTap,
      child: SizedBox(
        height: 58,
        child: Center(
          child: Text(
            label,
            style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: on ? Colors.white : AppColors.heading),
          ),
        ),
      ),
    ),
  );
}

/// Keys: who has them, and how we get them when a visit is booked.
/// (Documents are asked later, when a tenant blocks the house.)
class TkwOwnerKeys extends StatefulWidget {
  const TkwOwnerKeys({required this.houseId, required this.brokerName, super.key});
  final String houseId;
  final String brokerName;

  @override
  State<TkwOwnerKeys> createState() => _TkwOwnerKeysState();
}

class _TkwOwnerKeysState extends State<TkwOwnerKeys> {
  static const choices = [
    ('Me', 'tk2-key-me'),
    ('Another property agent', 'tk2-key-broker'),
    ('Security', 'tk2-key-security'),
    ('Someone else', 'tk2-key-other'),
  ];
  late final Map<String, dynamic> a = TkwSession.instance.owner(widget.houseId);
  late String? who = switch (a['keys'] as String?) {
    // Saved by older versions of this page.
    'Another broker' || 'Another property broker' => 'Another property agent',
    final v => v,
  };
  late final name = TextEditingController(text: a['keyName'] as String? ?? '');
  late final phone = TextEditingController(text: a['keyPhone'] as String? ?? '');
  late final note = TextEditingController(text: a['keyNote'] as String? ?? '');
  String dial = '+91';
  final Set<String> bad = {};
  bool sending = false;
  String? sendError;

  @override
  void dispose() {
    for (final c in [name, phone, note]) {
      c.dispose();
    }
    super.dispose();
  }

  bool get _needsPerson => who != null && who != 'Me';

  void _pick(String c) => setState(() {
    who = c;
    bad.clear();
  });

  Future<void> _send() async {
    final digits = phone.text.replaceAll(RegExp(r'\D'), '');
    bad
      ..clear()
      ..addAll({
        if (who == null) 'who',
        if (who == 'Me' && note.text.trim().isEmpty) 'note',
        if (_needsPerson && name.text.trim().length < 2) 'name',
        if (_needsPerson && !PhoneCountry.valid(dial, digits)) 'phone',
      });
    if (bad.isNotEmpty) return setState(() {});
    a
      ..['keys'] = who
      ..['keyName'] = _needsPerson ? name.text.trim() : ''
      ..['keyPhone'] = _needsPerson ? PhoneCountry.format(dial, digits) : ''
      ..['keyNote'] = note.text.trim();
    setState(() {
      sending = true;
      sendError = null;
    });
    final session = TkwSession.instance;
    try {
      await session.save();
      await Tk2Store.instance.sync?.submitOwnerListing(widget.houseId, a, name: session.name, contact: session.contact);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        sending = false;
        sendError = tkwSubmitError(e);
      });
      return;
    }
    if (!mounted) return;
    setState(() => sending = false);
    Navigator.of(context).push(_route(TkwOwnerDone(houseId: widget.houseId, brokerName: widget.brokerName)));
  }

  /// Fields for the picked option, shown inside its own card.
  List<Widget> _details(String c) => switch (c) {
    'Me' => [
      OnbTextField(
        label: 'How do we collect the keys?',
        controller: note,
        maxLines: 3,
        capitalization: TextCapitalization.sentences,
        error: bad.contains('note') ? 'Tell us how to collect the keys' : null,
        onChanged: (_) => setState(() => bad.remove('note')),
      ),
      const SizedBox(height: 6),
      const Text('When a visit is booked. For example: call me 1 hour before, I live nearby.', style: TextStyle(fontSize: 13.5, color: AppColors.muted)),
    ],
    _ => [
      OnbTextField(
        label: switch (c) {
          'Another property agent' => "Agent's name",
          'Security' => "Security guard's name",
          _ => 'Their name',
        },
        controller: name,
        capitalization: TextCapitalization.words,
        error: bad.contains('name') ? 'Type their name' : null,
        onChanged: (_) => setState(() => bad.remove('name')),
      ),
      const SizedBox(height: 12),
      ApprovedPhoneField(
        controller: phone,
        dialCode: dial,
        onDialCodeChanged: (d) => setState(() => dial = d),
        error: bad.contains('phone') ? (dial == '+91' ? 'Enter a valid 10-digit mobile number' : 'Enter a valid phone number') : null,
      ),
      if (c == 'Security' || c == 'Someone else') ...[
        const SizedBox(height: 12),
        OnbTextField(label: 'How to collect the keys (optional)', controller: note, maxLines: 3, capitalization: TextCapitalization.sentences),
      ],
    ],
  };

  Widget _option(String c, String svg) {
    final on = who == c;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        decoration: BoxDecoration(
          color: on ? AppColors.primarySoft : Colors.white,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: on ? AppColors.primary : AppColors.border, width: on ? 1.6 : 1),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            InkWell(
              borderRadius: BorderRadius.circular(16),
              onTap: () => _pick(c),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                child: Row(
                  children: [
                    SvgPicture.asset(
                      'assets/design/$svg.svg',
                      width: 24,
                      height: 24,
                      colorFilter: const ColorFilter.mode(AppColors.primaryDark, BlendMode.srcIn),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        c,
                        style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w600, color: AppColors.heading),
                      ),
                    ),
                    AnimatedOpacity(
                      opacity: on ? 1 : 0,
                      duration: const Duration(milliseconds: 150),
                      child: const Icon(Icons.check_circle, color: AppColors.primary),
                    ),
                  ],
                ),
              ),
            ),
            AnimatedSize(
              duration: const Duration(milliseconds: 240),
              curve: Curves.easeOutCubic,
              alignment: Alignment.topCenter,
              child: on
                  ? Padding(
                      padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: _details(c)),
                    )
                  : const SizedBox(width: double.infinity),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => OnbPage(
    title: 'Keys',
    onBack: () => Navigator.of(context).maybePop(),
    footer: [
      if (sendError != null) OnbBanner(sendError!, kind: 'need', icon: Icons.error_outline),
      PrimaryButton(label: 'Save and submit', icon: Icons.check, loading: sending, onPressed: sending ? null : _send),
    ],
    children: [
      AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        padding: EdgeInsets.all(bad.contains('who') ? 12 : 0),
        decoration: BoxDecoration(
          color: bad.contains('who') ? AppColors.errorSoft : Colors.transparent,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: bad.contains('who') ? AppColors.error : Colors.transparent, width: 1.4),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Who has the house keys now?',
              style: TextStyle(fontSize: 20, height: 26 / 20, fontWeight: FontWeight.w700, color: AppColors.heading),
            ),
            const SizedBox(height: 4),
            const Text(
              'We ask this person for the keys when someone comes to see the house.',
              style: TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.muted),
            ),
            const SizedBox(height: 16),
            for (final (c, svg) in choices) _option(c, svg),
            if (bad.contains('who')) const Text('Choose who has the keys', style: TextStyle(fontSize: 14.5, color: AppColors.error)),
          ],
        ),
      ),
      const SizedBox(height: 6),
      const OnbBanner(
        'Documents like Aadhaar and bank details are asked later, only when a tenant blocks your house.',
        kind: 'info',
        icon: Icons.description_outlined,
      ),
    ],
  );
}

/// Owner is done. "Done" closes the tab; documents can be added now if they like.
class TkwOwnerDone extends StatefulWidget {
  const TkwOwnerDone({required this.houseId, required this.brokerName, super.key});
  final String houseId;
  final String brokerName;

  @override
  State<TkwOwnerDone> createState() => _TkwOwnerDoneState();
}

class _TkwOwnerDoneState extends State<TkwOwnerDone> {
  bool closeTried = false;

  Map<String, dynamic> get a => TkwSession.instance.owner(widget.houseId);

  Future<void> _done() async {
    tkwCloseTab();
    // Browsers only close tabs a script opened; otherwise say it is safe to close.
    await Future<void>.delayed(const Duration(milliseconds: 300));
    if (mounted) setState(() => closeTried = true);
  }

  @override
  Widget build(BuildContext context) {
    // On the server only files that really arrived count as sent.
    final docs = a['docsSent'] == true && (!Tk2Cloud.on || a['docs'] is Map);
    return OnbPage(
      title: 'All done',
      showBack: false,
      // No main button (Aman, 9 Dec): documents are optional, Done ends it.
      footer: [
        if (!docs)
          OnbSecondaryButton(
            label: 'Upload documents now',
            onPressed: () async {
              await Navigator.of(context).push(_route(TkwOwnerDocs(houseId: widget.houseId, brokerName: widget.brokerName, inviteId: Tk2Store.instance.sync?.inviteId)));
              if (mounted) setState(() {});
            },
          ),
        const SizedBox(height: 6),
        TextButton(key: const ValueKey('owner-done'), onPressed: _done, child: const Text('Done')),
      ],
      children: [
        OnbCentered(
          icon: Icons.check,
          kind: 'ok',
          title: 'Thank you, ${TkwSession.instance.name.split(' ').first}!',
          message: '${widget.brokerName.isEmpty ? 'Your agent' : widget.brokerName} can now share your house with tenants.'
              '${Tk2Cloud.on ? '' : ' We message you on WhatsApp when someone books a visit.'}',
        ),
        const SizedBox(height: 24),
        docs
            ? const OnbBanner(
                'Documents received. We use them to make the rent agreement when a tenant blocks your house.',
                kind: 'ok',
                icon: Icons.check_circle_outline,
              )
            : const OnbBanner(
                'When a tenant blocks your house, we need a few documents for the rent agreement. Add them now to save time later, or we will ask then.',
                kind: 'info',
                icon: Icons.description_outlined,
              ),
        if (closeTried) ...[
          const SizedBox(height: 12),
          const OnbBanner('You are all set. You can close this tab now.', kind: 'ok', icon: Icons.check_circle_outline),
        ],
      ],
    );
  }
}

/// Documents for the rent agreement: Aadhaar of every owner, ownership proof,
/// bank, old agreement. With the backend on, the files go to the owner's
/// invite ([inviteId]) or to the deal ([dealId]); only the broker and this
/// owner can open them. The demo build only remembers that they were added.
class TkwOwnerDocs extends StatefulWidget {
  const TkwOwnerDocs({required this.houseId, required this.brokerName, this.inviteId, this.dealId, super.key});
  final String houseId;
  final String brokerName;
  final String? inviteId;
  final String? dealId;

  /// Tests pick a file without the phone's file window.
  @visibleForTesting
  static Future<DocumentFile?> Function() pick = pickPrivateDocument;

  @override
  State<TkwOwnerDocs> createState() => _TkwOwnerDocsState();
}

class _TkwOwnerDocsState extends State<TkwOwnerDocs> {
  late final Map<String, dynamic> a = TkwSession.instance.owner(widget.houseId);
  late int owners = (a['owners'] as int? ?? 1).clamp(1, 9);

  /// Picked in this visit, and those already on the server (kept for a retry).
  final files = <String, DocumentFile>{};
  final sentPaths = <String, String>{};
  final Set<String> bad = {};
  bool sending = false;
  String? error;

  String _of(int i) => owners == 1 ? '' : ' · owner ${i + 1}';

  List<(String title, String sub, bool must)> get _papers => [
    for (var i = 0; i < owners; i++) ...[
      ('Aadhaar front${_of(i)}', 'The side with the photo', true),
      // One PDF usually has both sides.
      ('Aadhaar back${_of(i)}', 'The side with the address', files['Aadhaar front${_of(i)}']?.contentType != 'application/pdf'),
    ],
    ('Ownership proof', "First page with the owner's name", true),
    ('Bank details for the rent', 'A cancelled cheque or passbook page', true),
    ('Old rent agreement', 'Optional · only if it was rented before', false),
  ];

  Future<void> _pick(String title) async {
    try {
      final file = await TkwOwnerDocs.pick();
      if (file == null) return;
      file.validate();
      if (!mounted) return;
      setState(() {
        files[title] = file;
        sentPaths.remove(title);
        bad.remove(title);
        error = null;
      });
    } catch (_) {
      if (mounted) setState(() => error = 'Choose a JPG, PNG or PDF up to 10 MB.');
    }
  }

  Future<String> _upload(DocumentFile file) async {
    if (!Tk2Cloud.on) return 'Received';
    if (widget.dealId != null) return Tk2Cloud.uploadDealBytes(widget.dealId!, file.bytes);
    return Tk2Cloud.uploadOwnerPaper(widget.inviteId!, file.bytes);
  }

  Future<void> _send() async {
    bad
      ..clear()
      ..addAll([for (final (title, _, must) in _papers) if (must && files[title] == null) title]);
    if (bad.isNotEmpty) return setState(() {});
    setState(() {
      sending = true;
      error = null;
    });
    try {
      for (final (title, _, _) in _papers) {
        final file = files[title];
        if (file != null && sentPaths[title] == null) sentPaths[title] = await _upload(file);
      }
      final papers = {for (final (title, _, _) in _papers) title: ?sentPaths[title]};
      if (Tk2Cloud.on && widget.dealId == null) await Tk2Store.instance.sync!.saveOwnerPapers(widget.inviteId!, papers);
      a
        ..['docs'] = papers
        ..['docsSent'] = true
        ..['docsSentAt'] = DateTime.now().millisecondsSinceEpoch;
      await TkwSession.instance.save();
    } catch (_) {
      if (!mounted) return;
      return setState(() {
        sending = false;
        error = 'Your documents were not sent. Check your internet and tap Send again.';
      });
    }
    if (mounted) Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: !sending,
    child: OnbPage(
      title: 'Documents',
      subtitle: 'For the rent agreement. Only your property agent and TrustKeyper see these.',
      onBack: () => Navigator.of(context).maybePop(),
      footer: [
        if (error != null) ...[OnbBanner(error!, kind: 'need', icon: Icons.error_outline), const SizedBox(height: 12)],
        PrimaryButton(label: 'Send documents', icon: Icons.chevron_right, loading: sending, onPressed: sending ? null : _send),
      ],
      children: [
        for (final (title, sub, _) in _papers)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: OnbRow(
              icon: files[title] != null ? Icons.check : Icons.upload_file_outlined,
              title: title,
              subtitle: files[title] != null
                  ? 'Added · tap to change'
                  : bad.contains(title)
                  ? 'Add this to continue'
                  : sub,
              tone: files[title] != null
                  ? 'ok'
                  : bad.contains(title)
                  ? 'need'
                  : 'info',
              onTap: sending ? null : () => _pick(title),
            ),
          ),
        // The count is asked with the house; a papers-only link never asked it.
        if (a['owners'] == null && owners < 9)
          TextButton.icon(
            onPressed: sending
                ? null
                : () => setState(() {
                    // "Aadhaar front" becomes "Aadhaar front · owner 1".
                    for (final side in owners == 1 ? const ['Aadhaar front', 'Aadhaar back'] : const <String>[]) {
                      final file = files.remove(side);
                      if (file != null) files['$side · owner 1'] = file;
                      sentPaths.remove(side);
                    }
                    bad.clear();
                    owners++;
                  }),
            icon: const Icon(Icons.person_add_alt_outlined),
            label: const Text('Add another owner'),
          ),
      ],
    ),
  );
}

/// The house details an owner sends the broker on WhatsApp (demo links).
String tkwOwnerDetailsText(Tk2Listing? l, Map<String, dynamic> a, String name, String contact) {
  final keys = a['keys'] as String? ?? '';
  final keyPerson = [a['keyName'] as String? ?? '', a['keyPhone'] as String? ?? ''].where((s) => s.isNotEmpty).join(', ');
  final keyNote = a['keyNote'] as String? ?? '';
  return [
    'House details for TrustKeyper',
    if (name.isNotEmpty || contact.isNotEmpty) 'Owner: ${[name, contact].where((s) => s.isNotEmpty).join(', ')}',
    if (l != null) ...[
      if (l.publicTitle.isNotEmpty) 'House: ${l.publicTitle}',
      if (l.fullAddress.isNotEmpty) 'Address: ${l.fullAddress}',
      if (l.hasRent) 'Rent: ${l.rentLine}${l.deposit > 0 ? ' · Deposit ${Tk2Store.money(l.deposit)}' : ''}',
      'Available ${l.availableFrom.isEmpty ? 'now' : 'from ${l.availableFrom}'}',
      if (l.photos.isNotEmpty) 'Photos: ${l.photos.length} added',
    ],
    if (keys.isNotEmpty) 'Keys: $keys${keyPerson.isEmpty ? '' : ' ($keyPerson)'}${keyNote.isEmpty ? '' : ' · $keyNote'}',
  ].join('\n');
}

/// Plain words for a failed owner submit, with what to do next.
String tkwSubmitError(Object e) {
  final t = e.toString().toLowerCase();
  if (t.contains('photo-too-large')) return 'Each photo must be 10 MB or smaller. Go back to Photos and choose a smaller file.';
  if (t.contains('invalid-photo') || t.contains('invalid-format')) return 'Go back to Photos and choose a valid photo, such as a JPG or PNG.';
  if (t.contains('owner invite is required') || t.contains('unauthenticated')) {
    return 'Open the original link and sign in with the phone number or email your property agent invited.';
  }
  if (t.contains('network') || t.contains('unavailable') || t.contains('offline') || t.contains('retry-limit-exceeded')) {
    return 'Check your connection and tap Save and submit again.';
  }
  if (t.contains('unauthorized') || t.contains('permission-denied')) {
    return 'We could not verify access. Open the original link with the invited account. If this continues, ask your property agent to check the invitation.';
  }
  if (t.contains('storage/')) return 'The photo upload failed. Tap Save and submit again. If this continues, contact TrustKeyper support.';
  return 'We could not save the house details. Tap Save and submit again.';
}
