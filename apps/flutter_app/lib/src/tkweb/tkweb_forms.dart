import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../tk2/tk2_assistant.dart';
import '../tk2/tk2_cloud.dart';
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
  const TkwPhotoUpload({required this.title, required this.brokerName, this.dropId, super.key});
  final String title;
  final String brokerName;

  /// The broker's drop (server link); null for a demo link.
  final String? dropId;

  @override
  State<TkwPhotoUpload> createState() => _TkwPhotoUploadState();
}

class _TkwPhotoUploadState extends State<TkwPhotoUpload> {
  final List<({XFile file, int bytes})> picked = [];
  bool uploading = false;
  bool sent = false;
  String? error;

  int get _used => picked.fold(0, (sum, p) => sum + p.bytes);
  bool get _full => picked.length >= tkwMaxPhotos || _used >= tkwMaxUploadBytes;

  Future<void> _pick() async {
    try {
      final files = await ImagePicker().pickMultiImage(imageQuality: 80, maxWidth: 1600, limit: tkwMaxPhotos - picked.length);
      if (files.isEmpty || !mounted) return;
      var used = _used;
      var skipped = 0;
      final add = <({XFile file, int bytes})>[];
      for (final f in files.take(tkwMaxPhotos - picked.length)) {
        final bytes = await f.length();
        if (used + bytes > tkwMaxUploadBytes) {
          skipped++;
          continue;
        }
        used += bytes;
        add.add((file: f, bytes: bytes));
      }
      if (!mounted) return;
      setState(() {
        picked.addAll(add);
        sent = false;
        error = skipped == 0 ? null : '$skipped ${skipped == 1 ? 'photo was' : 'photos were'} left out: all photos together can be up to 10 MB.';
      });
    } catch (_) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Could not open your photos. Try again.')));
    }
  }

  /// Upload. Server link (#u-…): straight to the house, the broker's app
  /// takes them in. Demo link: WhatsApp opens the broker's chat to attach them.
  Future<void> _upload() async {
    setState(() {
      uploading = true;
      error = null;
    });
    try {
      final drop = widget.dropId;
      if (drop != null) {
        for (final p in picked) {
          await Tk2Cloud.uploadDropPhoto(drop, await p.file.readAsBytes(), p.file.mimeType);
        }
      } else {
        await tkwWhatsAppBroker('Photos of ${widget.title.isEmpty ? 'the house' : widget.title} (${picked.length}). Sending them here.');
      }
      if (mounted) setState(() => sent = true);
    } catch (_) {
      if (mounted) setState(() => error = 'Upload did not finish. Check your internet and try again.');
    } finally {
      if (mounted) setState(() => uploading = false);
    }
  }

  Widget _addTile() => InkWell(
    key: const ValueKey('photos-add'),
    borderRadius: BorderRadius.circular(12),
    onTap: uploading ? null : _pick,
    child: Container(
      decoration: BoxDecoration(
        color: AppColors.primarySoft,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppColors.primaryBorder),
      ),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(Icons.add_a_photo_outlined, color: AppColors.primaryDark),
          const SizedBox(height: 6),
          Text(
            picked.isEmpty ? 'Add photos' : 'Add more',
            style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: AppColors.primaryDark),
          ),
        ],
      ),
    ),
  );

  Widget _tile(int i) {
    final p = picked[i];
    return Stack(
      fit: StackFit.expand,
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(12),
          child: Image.network(p.file.path, fit: BoxFit.cover, errorBuilder: (_, _, _) => const ColoredBox(color: AppColors.surfaceMuted)),
        ),
        if (!uploading && !sent)
          Positioned(
            top: 4,
            right: 4,
            child: InkWell(
              onTap: () => setState(() {
                picked.removeAt(i);
                error = null;
              }),
              child: const CircleAvatar(radius: 12, backgroundColor: Colors.black54, child: Icon(Icons.close, size: 15, color: Colors.white)),
            ),
          ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final broker = _brokerFirst(widget.brokerName);
    final mb = (_used / (1024 * 1024)).toStringAsFixed(1);
    return OnbPage(
      title: 'Upload photos',
      subtitle: widget.title.isEmpty ? 'For the house $broker is listing.' : 'For ${widget.title}.',
      showBack: false,
      footer: [
        PrimaryButton(
          key: const ValueKey('photos-upload'),
          label: sent ? 'Uploaded' : (picked.isEmpty ? 'Upload' : 'Upload ${picked.length}'),
          icon: sent ? Icons.check : Icons.cloud_upload_outlined,
          loading: uploading,
          onPressed: picked.isEmpty || uploading || sent ? null : _upload,
        ),
      ],
      children: [
        const OnbBanner('Good photos get more visits: every room, kitchen, bathrooms, balcony and the view. Daylight works best.', kind: 'info', icon: Icons.lightbulb_outline),
        const SizedBox(height: 16),
        GridView.count(
          crossAxisCount: 3,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: 8,
          crossAxisSpacing: 8,
          children: [
            for (var i = 0; i < picked.length; i++) _tile(i),
            if (!_full && !sent) _addTile(),
          ],
        ),
        const SizedBox(height: 8),
        Text('$mb MB of 10 MB used · up to $tkwMaxPhotos photos', style: const TextStyle(fontSize: 14, color: AppColors.muted)),
        if (error != null) ...[
          const SizedBox(height: 12),
          OnbBanner(error!, kind: 'wait', icon: Icons.error_outline),
        ],
        if (sent) ...[
          const SizedBox(height: 16),
          OnbBanner(
            widget.dropId != null ? 'Uploaded. $broker can see them on the property now.' : 'WhatsApp opened. Attach the photos in the chat with $broker and send.',
            kind: 'ok',
            icon: Icons.check_circle_outline,
          ),
        ],
      ],
    );
  }
}

/// All photos of one upload together (Aman, 9 Dec 2026).
const tkwMaxUploadBytes = 10 * 1024 * 1024;
const tkwMaxPhotos = 10;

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
