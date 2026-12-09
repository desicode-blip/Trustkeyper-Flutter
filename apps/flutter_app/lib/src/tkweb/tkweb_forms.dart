import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../tk2/tk2_assistant.dart';
import '../tk2/tk2_places.dart';
import '../tk2/tk2_store.dart';
import '../tk2/tk2_tenant.dart';
import 'tkweb_session.dart';

/// WhatsApp chat with the broker (their number from the link), or WhatsApp's
/// own "pick a chat" when the link has none.
Future<void> tkwWhatsAppBroker(String text) async {
  final phone = Tk2Store.instance.brokerPhone.replaceAll(RegExp(r'\D'), '');
  final to = phone.length == 10 ? '91$phone' : phone;
  await launchUrl(Uri.parse('https://wa.me/$to?text=${Uri.encodeComponent(text)}'), mode: LaunchMode.externalApplication);
}

String _brokerFirst(String name) => name.trim().isEmpty ? 'your broker' : name.trim().split(' ').first;

// ------------------------------------------------------------------ photos

/// "Upload photos for this property" (#photos-… link). Anyone with the link,
/// the broker on another phone, the owner or someone at the house, picks
/// photos here. Demo build: nothing is stored online yet, so the photos go to
/// the broker on WhatsApp. With TrustKeyper's server on, they upload straight
/// to the property instead.
class TkwPhotoUpload extends StatefulWidget {
  const TkwPhotoUpload({required this.title, required this.brokerName, super.key});
  final String title;
  final String brokerName;

  @override
  State<TkwPhotoUpload> createState() => _TkwPhotoUploadState();
}

class _TkwPhotoUploadState extends State<TkwPhotoUpload> {
  final List<XFile> picked = [];
  bool sent = false;

  Future<void> _pick() async {
    try {
      final files = await ImagePicker().pickMultiImage(imageQuality: 80, maxWidth: 1600, limit: 10);
      if (files.isNotEmpty && mounted) setState(() => picked.addAll(files.take(10 - picked.length)));
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Could not open your photos. Try again.')));
    }
  }

  Future<void> _send() async {
    await tkwWhatsAppBroker('Photos of ${widget.title.isEmpty ? 'the house' : widget.title} (${picked.length}). Sending them here.');
    if (mounted) setState(() => sent = true);
  }

  @override
  Widget build(BuildContext context) {
    final broker = _brokerFirst(widget.brokerName);
    return OnbPage(
      title: 'Upload photos',
      subtitle: widget.title.isEmpty ? 'For the house $broker is listing.' : 'For ${widget.title}.',
      showBack: false,
      footer: [
        if (picked.isEmpty)
          PrimaryButton(key: const ValueKey('photos-pick'), label: 'Choose photos', icon: Icons.add_photo_alternate_outlined, onPressed: _pick)
        else ...[
          PrimaryButton(key: const ValueKey('photos-send'), label: 'Send ${picked.length} to $broker on WhatsApp', icon: Icons.send_outlined, onPressed: _send),
          if (picked.length < 10) ...[const SizedBox(height: 10), OnbSecondaryButton(label: 'Add more photos', onPressed: _pick)],
        ],
      ],
      children: [
        const OnbBanner('Good photos get more visits: every room, kitchen, bathrooms, balcony and the view. Daylight works best.', kind: 'info', icon: Icons.lightbulb_outline),
        const SizedBox(height: 16),
        if (picked.isNotEmpty)
          GridView.count(
            crossAxisCount: 3,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            mainAxisSpacing: 8,
            crossAxisSpacing: 8,
            children: [
              for (final f in picked)
                ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: Image.network(f.path, fit: BoxFit.cover, errorBuilder: (_, _, _) => const ColoredBox(color: AppColors.surfaceMuted)),
                ),
            ],
          ),
        if (picked.isNotEmpty) ...[
          const SizedBox(height: 16),
          OnbBanner(
            sent ? 'WhatsApp opened. Attach the photos in the chat with $broker and send.' : 'WhatsApp opens the chat with $broker. Attach these photos there and send.',
            kind: sent ? 'ok' : 'mute',
            icon: sent ? Icons.check_circle_outline : Icons.info_outline,
          ),
        ],
      ],
    );
  }
}

// ------------------------------------------------------------------ tenant form

/// "Send link to tenant" (#tenant-… link): the tenant fills their own details,
/// then sends them to the broker on WhatsApp. The broker pastes the message
/// into Add tenant (assistant → Paste) and every box fills exactly.
class TkwTenantForm extends StatefulWidget {
  const TkwTenantForm({required this.brokerName, this.tenantName = '', super.key});
  final String brokerName;
  final String tenantName;

  @override
  State<TkwTenantForm> createState() => _TkwTenantFormState();
}

class _TkwTenantFormState extends State<TkwTenantForm> {
  late final name = TextEditingController(text: widget.tenantName);
  // The number the broker sent this link to; the tenant can change it.
  final phone = TextEditingController(text: TkwSession.instance.hintPhone?.number ?? '');
  final budget = TextEditingController();
  final area = TextEditingController();
  final List<String> areas = [];
  final Set<String> spaces = {'Entire home'};
  final Set<String> rooms = {};
  final Set<String> furnished = {};
  String type = '';
  String moveIn = '';
  final Set<String> bad = {};
  bool sent = false;

  @override
  void dispose() {
    for (final c in [name, phone, budget, area]) {
      c.dispose();
    }
    super.dispose();
  }

  static String _ordered(Set<String> picked, List<String> order) => [for (final o in order) if (picked.contains(o)) o].join(', ');

  String get _text {
    final l = tk2TenantFormLabels;
    return [
      '$tk2TenantFormHeader (TrustKeyper)',
      '${l.name}: ${name.text.trim()}',
      '${l.phone}: ${phone.text.trim()}',
      '${l.space}: ${_ordered(spaces, Tk2Tenant.spaces)}',
      if (rooms.isNotEmpty) '${l.rooms}: ${_ordered(rooms, Tk2Tenant.roomChoices)}',
      if (furnished.isNotEmpty) '${l.furnished}: ${_ordered(furnished, Tk2Tenant.furnishedChoices)}',
      '${l.budget}: ${budget.text.replaceAll(RegExp(r'\D'), '')}',
      if (areas.isNotEmpty) '${l.areas}: ${areas.join(', ')}',
      if (moveIn.isNotEmpty) '${l.moveIn}: $moveIn',
      if (type.isNotEmpty) '${l.type}: $type',
    ].join('\n');
  }

  Future<void> _send() async {
    FocusScope.of(context).unfocus();
    final digits = phone.text.replaceAll(RegExp(r'\D'), '');
    setState(() {
      bad
        ..clear()
        ..addAll([
          if (name.text.trim().isEmpty) 'name',
          if (digits.length < 10) 'phone',
          if (spaces.isEmpty) 'space',
          if (spaces.contains('Entire home') && rooms.isEmpty) 'rooms',
          if ((int.tryParse(budget.text.replaceAll(RegExp(r'\D'), '')) ?? 0) <= 0) 'budget',
        ]);
    });
    if (bad.isNotEmpty) return;
    await tkwWhatsAppBroker(_text);
    if (mounted) setState(() => sent = true);
  }

  Future<void> _pickDate() async {
    final now = DateUtils.dateOnly(DateTime.now());
    final d = await showDatePicker(context: context, initialDate: now, firstDate: now, lastDate: now.add(const Duration(days: 180)), helpText: 'Move in from');
    if (d != null) setState(() => moveIn = '${d.year}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}');
  }

  void _addArea(String v) {
    final a = v.trim();
    if (a.isEmpty) return;
    setState(() {
      if (!areas.any((x) => x.toLowerCase() == a.toLowerCase())) areas.add(a);
      area.clear();
    });
  }

  Widget _label(String text, {bool error = false, String? note}) => Padding(
    padding: const EdgeInsets.only(top: 20, bottom: 8),
    child: Text.rich(
      TextSpan(
        text: text,
        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: error ? AppColors.error : AppColors.heading),
        children: [if (note != null) TextSpan(text: '  $note', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w400, color: AppColors.muted))],
      ),
    ),
  );

  Widget _chips(List<String> options, Set<String> picked, String key, {String? any}) => Wrap(
    spacing: 8,
    runSpacing: 8,
    children: [
      for (final o in options)
        FilterChip(
          key: ValueKey('tf-$key-$o'),
          label: Text(o),
          selected: picked.contains(o),
          onSelected: (on) => setState(() {
            bad.remove(key);
            if (!on) {
              picked.remove(o);
              return;
            }
            if (any != null && o == any) picked.clear();
            if (any != null && o != any) picked.remove(any);
            picked.add(o);
          }),
        ),
    ],
  );

  @override
  Widget build(BuildContext context) {
    final broker = _brokerFirst(widget.brokerName);
    if (sent) {
      return OnbPage(
        title: 'Sent',
        showBack: false,
        footer: [OnbSecondaryButton(label: 'Send again', onPressed: () => tkwWhatsAppBroker(_text))],
        children: [
          OnbCentered(
            icon: Icons.check,
            kind: 'ok',
            title: 'Thank you, ${name.text.trim().split(' ').first}!',
            message: 'Once you press send in WhatsApp, $broker has your details and shares homes that suit you.',
          ),
        ],
      );
    }
    final typed = area.text.trim();
    final suggestions = typed.length >= 3 ? tk2PlaceSuggestions(typed, Tk2Store.instance, picked: areas, max: 6) : const <String>[];
    return GestureDetector(
      onTap: () => FocusScope.of(context).unfocus(),
      child: OnbPage(
        title: 'Your home search',
        subtitle: '$broker finds homes that suit you. Takes a minute.',
        showBack: false,
        footer: [PrimaryButton(key: const ValueKey('tf-send'), label: 'Send to $broker on WhatsApp', icon: Icons.send_outlined, onPressed: _send)],
        children: [
          OnbTextField(label: 'Your name', controller: name, capitalization: TextCapitalization.words, error: bad.contains('name') ? 'Enter your name' : null),
          const SizedBox(height: 12),
          OnbTextField(
            label: 'Mobile number',
            controller: phone,
            keyboard: TextInputType.phone,
            prefix: '+91 ',
            formatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(10)],
            error: bad.contains('phone') ? 'Enter a 10-digit number' : null,
          ),
          _label('Home or room', error: bad.contains('space'), note: 'Pick one or more'),
          _chips(Tk2Tenant.spaces, spaces, 'space'),
          if (spaces.contains('Entire home')) ...[
            _label('BHK', error: bad.contains('rooms'), note: 'Pick one or more'),
            _chips(Tk2Tenant.roomChoices, rooms, 'rooms'),
          ],
          _label('Furnished', note: 'Pick one or more'),
          _chips(Tk2Tenant.furnishedChoices, furnished, 'furnished', any: 'Any'),
          const SizedBox(height: 20),
          OnbTextField(
            label: 'Budget a month (₹)',
            controller: budget,
            keyboard: TextInputType.number,
            formatters: [FilteringTextInputFormatter.digitsOnly],
            onChanged: (_) => setState(() => bad.remove('budget')),
            error: bad.contains('budget') ? 'Enter your budget' : null,
          ),
          _label('Areas', note: 'Type 3 letters, pick one or more'),
          if (areas.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [for (final a in areas) InputChip(label: Text(a), onDeleted: () => setState(() => areas.remove(a)))],
              ),
            ),
          OnbTextField(label: 'Area or society', controller: area, capitalization: TextCapitalization.words, onChanged: (_) => setState(() {})),
          for (final s in suggestions)
            ListTile(dense: true, leading: const Icon(Icons.place_outlined, color: AppColors.muted), title: Text(s), onTap: () => _addArea(s)),
          if (typed.isNotEmpty && suggestions.isEmpty) TextButton(onPressed: () => _addArea(typed), child: Text('Add "$typed"')),
          _label('Who will stay'),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final t in Tk2Tenant.types) ChoiceChip(label: Text(t), selected: type == t, onSelected: (on) => setState(() => type = on ? t : '')),
            ],
          ),
          _label('Move in'),
          OutlinedButton.icon(
            onPressed: _pickDate,
            icon: const Icon(Icons.event_outlined),
            label: Text(moveIn.isEmpty ? 'Pick a date' : moveIn),
            style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(52), alignment: Alignment.centerLeft),
          ),
        ],
      ),
    );
  }
}
