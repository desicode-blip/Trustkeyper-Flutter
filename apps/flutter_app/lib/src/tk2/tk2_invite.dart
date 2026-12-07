import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../features/broker/data/property_onboarding.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import 'tk2_send.dart';
import 'tk2_widgets.dart';

/// Ways a message can go out from the phone.
/// 'whatsapp' · 'sms' · 'email' (Mail app) · 'gmail' · 'copy' (any other app).
String tk2ViaName(String via) => onbViaName(via);

/// Phone number with country code, digits only ("91…").
String tk2FullNumber(String phone) {
  final digits = phone.replaceAll(RegExp(r'\D'), '');
  return !phone.trim().startsWith('+') && digits.length == 10 ? '91$digits' : digits;
}

/// Opens [via] with [text] written. Returns false when that app could not open.
Future<bool> tk2OpenVia(BuildContext context, String via, {String phone = '', String email = '', required String text, String subject = 'Your house on TrustKeyper'}) async {
  final full = tk2FullNumber(phone);
  final body = Uri.encodeComponent(text);
  final messenger = ScaffoldMessenger.of(context);
  switch (via) {
    case 'whatsapp':
      // The normal WhatsApp app directly (no wa.me chooser), else wa.me.
      final app = Uri.parse('whatsapp://send?phone=$full&text=$body');
      final ok = await canLaunchUrl(app) && await launchUrl(app, mode: LaunchMode.externalApplication);
      return ok || await launchUrl(Uri.parse('https://wa.me/$full?text=$body'), mode: LaunchMode.externalApplication);
    case 'sms':
      // iOS reads "sms:number&body=", Android "sms:number?body=".
      return launchUrl(Uri.parse('sms:+$full${defaultTargetPlatform == TargetPlatform.iOS ? '&' : '?'}body=$body'), mode: LaunchMode.externalApplication);
    case 'email':
      return launchUrl(Uri.parse('mailto:$email?subject=${Uri.encodeComponent(subject)}&body=$body'), mode: LaunchMode.externalApplication);
    case 'gmail':
      final gmail = Uri.parse('googlegmail:///co?to=${Uri.encodeComponent(email)}&subject=${Uri.encodeComponent(subject)}&body=$body');
      try {
        return await launchUrl(gmail, mode: LaunchMode.externalApplication);
      } catch (_) {
        return false;
      }
    default:
      try {
        await Clipboard.setData(ClipboardData(text: text));
        messenger.showSnackBar(const SnackBar(behavior: SnackBarBehavior.floating, content: Text('Message and link copied. Paste it in any app.')));
        return true;
      } catch (_) {
        return false;
      }
  }
}

/// "Where should we send it?" – asked every time a link goes out.
/// Shows WhatsApp and Text message when there is a number, Email and Gmail
/// when there is an email, and Copy link always. [current] is marked
/// "Used last time". Returns the pick, or null when closed.
Future<String?> tk2PickVia(BuildContext context, {required String title, String phone = '', String email = '', String? current}) {
  final full = tk2FullNumber(phone);
  final hasPhone = full.length >= 10;
  final hasEmail = email.contains('@');
  final shown = hasPhone ? '+${full.length == 12 ? '${full.substring(0, 2)} ${full.substring(2, 7)} ${full.substring(7)}' : full}' : email;
  return showModalBottomSheet<String>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    backgroundColor: Colors.white,
    builder: (sheet) {
      void pick(String how) => Navigator.of(sheet).pop(how);
      String? last(String via) => current == via ? 'Used last time' : null;
      return SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(24, 0, 24, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              tk2SheetTitle(title, hasPhone && hasEmail ? '$shown · $email' : shown),
              if (hasPhone) ...[
                tk2SheetRow(key: const ValueKey('via-whatsapp'), leading: tk2WhatsAppLogo(size: 28), title: 'WhatsApp', sub: last('whatsapp'), onTap: () => pick('whatsapp')),
                tk2SheetRow(
                  key: const ValueKey('via-sms'),
                  leading: const Icon(Icons.sms_outlined, size: 28, color: AppColors.primaryDark),
                  title: 'Text message',
                  sub: last('sms'),
                  onTap: () => pick('sms'),
                ),
              ],
              if (hasEmail) ...[
                tk2SheetRow(
                  key: const ValueKey('via-email'),
                  leading: const Icon(Icons.mail_outline, size: 28, color: AppColors.primaryDark),
                  title: 'Email',
                  sub: last('email') ?? 'Mail app. Pick the sending account in "From".',
                  onTap: () => pick('email'),
                ),
                tk2SheetRow(
                  key: const ValueKey('via-gmail'),
                  leading: const Icon(Icons.alternate_email, size: 28, color: AppColors.primaryDark),
                  title: 'Gmail',
                  sub: last('gmail') ?? 'Pick the sending account in "From".',
                  onTap: () => pick('gmail'),
                ),
              ],
              tk2SheetRow(
                key: const ValueKey('via-copy'),
                leading: const Icon(Icons.copy_rounded, size: 28, color: AppColors.primaryDark),
                title: 'Copy link',
                sub: last('copy') ?? 'For WhatsApp Business, a second WhatsApp or any app',
                onTap: () => pick('copy'),
              ),
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text(
                  'iPhone does not let apps see which WhatsApp or email accounts are on the phone. '
                  'For a second WhatsApp use Copy link; for email pick the account in "From".',
                  style: TextStyle(fontSize: 13, color: AppColors.muted),
                ),
              ),
            ],
          ),
        ),
      );
    },
  );
}

/// "Send link to owner": ask how, then open that app with the message written.
/// Returns how it was sent, or null when the sheet was closed without picking
/// (nothing is sent, the broker stays put).
Future<String?> showTk2OwnerInvite(
  BuildContext context, {
  required String ownerName,
  required String phone,
  String email = '',
  required Future<String> Function() message,
  String? title,
  String? current,
}) async {
  final first = ownerName.trim().split(' ').first;
  final how = await tk2PickVia(context, title: title ?? 'Send the invite to ${first.isEmpty ? 'the owner' : first}', phone: phone, email: email, current: current);
  if (how == null) return null;
  final text = await message();
  if (!context.mounted) return null;
  final opened = await tk2OpenVia(context, how, phone: phone, email: email, text: text);
  if (!opened && how != 'copy') throw StateError('Could not open ${tk2ViaName(how)}');
  return opened ? how : null;
}

/// Phone or email of an owner on a house being set up.
({String phone, String email}) tk2OwnerContact(PropertyOnboarding item, int owner) {
  final c = item.ownerContactAt(owner);
  return item.ownerChannelAt(owner) == 'email' ? (phone: '', email: c) : (phone: c.startsWith('+') ? c : '+91$c', email: '');
}
