import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../tk2/tk2_cloud.dart';
import '../tk2/tk2_store.dart';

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
