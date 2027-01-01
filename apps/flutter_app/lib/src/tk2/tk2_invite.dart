import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../features/broker/data/property_onboarding.dart';
import '../features/broker/presentation/broker_onboarding.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import 'tk2_send.dart';
import 'tk2_widgets.dart';

/// Ways a message can go out from the phone.
/// 'whatsapp' · 'whatsapp-business' · 'sms' · 'email' (Mail app) · 'gmail' · 'copy' (any other app).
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
      // The normal WhatsApp app directly. "whatsapp-consumer" is only the
      // regular app (WhatsApp Business also answers "whatsapp"), else wa.me.
      // No number = WhatsApp opens its chat list to pick someone.
      final to = full.isEmpty ? '' : 'phone=$full&';
      for (final scheme in ['whatsapp-consumer', 'whatsapp']) {
        final app = Uri.parse('$scheme://send?${to}text=$body');
        try {
          if (await canLaunchUrl(app) && await launchUrl(app, mode: LaunchMode.externalApplication)) return true;
        } catch (_) {}
      }
      return launchUrl(Uri.parse('https://wa.me/$full?text=$body'), mode: LaunchMode.externalApplication);
    case 'whatsapp-business':
      final app = Uri.parse('whatsapp-smb://send?${full.isEmpty ? '' : 'phone=$full&'}text=$body');
      try {
        return await launchUrl(app, mode: LaunchMode.externalApplication);
      } catch (_) {
        return false;
      }
    case 'sms':
      // iOS reads "sms:number&body=", Android "sms:number?body=".
      return launchUrl(Uri.parse('sms:${full.isEmpty ? '' : '+$full'}${defaultTargetPlatform == TargetPlatform.iOS ? '&' : '?'}body=$body'), mode: LaunchMode.externalApplication);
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

/// True when WhatsApp Business is on this phone (iPhone; Android picks the
/// app itself when wa.me opens).
Future<bool> tk2HasWhatsAppBusiness() async {
  if (kIsWeb || defaultTargetPlatform != TargetPlatform.iOS) return false;
  try {
    return await canLaunchUrl(Uri.parse('whatsapp-smb://'));
  } catch (_) {
    return false;
  }
}

/// "Where should we send it?" – asked every time a link goes out.
/// Shows WhatsApp and Text message when there is a number, Email and Gmail
/// when there is an email, and Copy link always. [current] is marked
/// "Used last time". Returns the pick, or null when closed.
Future<String?> tk2PickVia(BuildContext context, {required String title, String phone = '', String email = '', String? current, bool whatsappOnly = false}) async {
  final pick = await tk2ShareSheet(
    context,
    title: title,
    phone: phone,
    email: email,
    current: current,
    order: whatsappOnly ? const ['whatsapp'] : const ['apps', 'copy'],
  );
  return pick?.via;
}

/// Someone already in the app who can get the message (a tenant).
/// [tag] is a short note under the name, e.g. "Suits this home".
typedef Tk2SharePerson = ({String name, String phone, String email, String tag});

/// What was picked on the common share sheet: a person in the app
/// (via is '' then; ask the app next) or a way to send.
typedef Tk2ShareChoice = ({String via, Tk2SharePerson? person});

/// The one share sheet used everywhere (owner links, tenant links, property
/// share, photo links). Every option is there; only the order changes:
/// [order] lists 'people' (people already in the app), 'copy' (Copy link),
/// 'apps' (WhatsApp, WhatsApp Business, Text message, Email, Gmail) and
/// 'whatsapp' (only the two WhatsApp apps). Without [phone] or [email] the
/// apps open with nobody chosen yet, so the broker picks the chat there.
Future<Tk2ShareChoice?> tk2ShareSheet(
  BuildContext context, {
  required String title,
  String? sub,
  String phone = '',
  String email = '',
  String? current,
  Widget? preview,
  List<Tk2SharePerson> people = const [],
  String peopleTitle = 'Your tenants',
  List<String> order = const ['apps', 'copy'],
}) async {
  final business = await tk2HasWhatsAppBusiness();
  if (!context.mounted) return null;
  final full = tk2FullNumber(phone);
  final hasPhone = full.length >= 10;
  final hasEmail = email.contains('@');
  final anyone = !hasPhone && !hasEmail;
  final shown = hasPhone ? '+${full.length == 12 ? '${full.substring(0, 2)} ${full.substring(2, 7)} ${full.substring(7)}' : full}' : email;
  return showModalBottomSheet<Tk2ShareChoice>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    backgroundColor: Colors.white,
    builder: (sheet) {
      void pick(String how) => Navigator.of(sheet).pop((via: how, person: null));
      String? last(String via) => current == via ? 'Used last time' : null;
      Widget label(String text) => Padding(
        padding: const EdgeInsets.only(left: 2, top: 6, bottom: 8),
        child: Text(
          text.toUpperCase(),
          style: const TextStyle(fontSize: 12.5, letterSpacing: 0.8, fontWeight: FontWeight.w600, color: AppColors.muted),
        ),
      );
      Widget icon(IconData i) => Icon(i, size: 28, color: AppColors.primaryDark);
      final whatsapp = [
        if (hasPhone || anyone)
          tk2SheetRow(key: const ValueKey('via-whatsapp'), leading: tk2WhatsAppLogo(size: 28), title: 'WhatsApp', sub: last('whatsapp'), onTap: () => pick('whatsapp')),
        if ((hasPhone || anyone) && (business || current == 'whatsapp-business'))
          tk2SheetRow(
            key: const ValueKey('via-whatsapp-business'),
            leading: tk2WhatsAppLogo(size: 28),
            title: 'WhatsApp Business',
            sub: last('whatsapp-business'),
            onTap: () => pick('whatsapp-business'),
          ),
      ];
      final sections = <String, List<Widget>>{
        'people': [
          if (people.isNotEmpty) label(peopleTitle),
          for (final p in people)
            tk2SheetRow(
              key: ValueKey('share-person-${p.phone}'),
              leading: CircleAvatar(
                radius: 20,
                backgroundColor: AppColors.surfaceMuted,
                child: Text(
                  tk2Initials(p.name.isEmpty ? '?' : p.name),
                  style: const TextStyle(fontWeight: FontWeight.w700, color: AppColors.primaryDark),
                ),
              ),
              title: p.name.isEmpty ? p.phone : p.name,
              sub: [if (p.tag.isNotEmpty) p.tag, if (p.name.isNotEmpty) p.phone].join(' · '),
              trailing: const Icon(Icons.chevron_right, color: AppColors.muted),
              onTap: () => Navigator.of(sheet).pop((via: '', person: p)),
            ),
        ],
        'copy': [
          tk2SheetRow(
            key: const ValueKey('via-copy'),
            leading: icon(Icons.copy_rounded),
            title: 'Copy link',
            sub: last('copy') ?? 'Paste in any other app',
            onTap: () => pick('copy'),
          ),
        ],
        'whatsapp': whatsapp,
        'apps': [
          if (order.contains('people') && people.isNotEmpty) label('Send with an app'),
          ...whatsapp,
          if (hasPhone || anyone)
            tk2SheetRow(key: const ValueKey('via-sms'), leading: icon(Icons.sms_outlined), title: 'Text message', sub: last('sms'), onTap: () => pick('sms')),
          if (hasEmail || anyone) ...[
            tk2SheetRow(
              key: const ValueKey('via-email'),
              leading: icon(Icons.mail_outline),
              title: 'Email',
              sub: last('email') ?? (hasEmail ? 'Mail app. Pick the sending account in "From".' : 'Mail app'),
              onTap: () => pick('email'),
            ),
            tk2SheetRow(
              key: const ValueKey('via-gmail'),
              leading: icon(Icons.alternate_email),
              title: 'Gmail',
              sub: last('gmail') ?? (hasEmail ? 'Pick the sending account in "From".' : null),
              onTap: () => pick('gmail'),
            ),
          ],
        ],
      };
      return SafeArea(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxHeight: MediaQuery.of(sheet).size.height * 0.85),
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 0, 24, 16),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                tk2SheetTitle(title, sub ?? (anyone ? 'Pick who gets it in the app you choose' : hasPhone && hasEmail ? '$shown · $email' : shown)),
                if (preview != null) ...[preview, const SizedBox(height: 14)],
                for (final s in order) ...?sections[s],
              ],
            ),
          ),
        ),
      );
    },
  );
}

/// The message, as the customer will read it (green bubble).
Widget tk2MessagePreview(String text) => Container(
  padding: const EdgeInsets.all(14),
  decoration: BoxDecoration(color: const Color(0xFFE7F8EF), borderRadius: BorderRadius.circular(16)),
  child: Text(
    text,
    maxLines: 9,
    overflow: TextOverflow.ellipsis,
    style: const TextStyle(fontSize: 14.5, height: 21 / 14.5, color: AppColors.body),
  ),
);

/// An email that carries an owner's sign-up link also says what to send back
/// when the link does not open (Aman, 1 Jan 2027). Same list as the team's
/// onboarding email. Papers are not asked here: they come with the agreement.
String tk2OwnerEmail(String via, String text) => !const {'email', 'gmail'}.contains(via) || !text.contains(RegExp('#(i|owner)-'))
    ? text
    : '$text\n\nIf the link does not work, just reply to this email with:\n'
          '- Complete property address\n'
          '- Name, phone number and email of every owner\n'
          '- Expected monthly rent and security deposit\n'
          '- Date the house is available from\n'
          '- Who has the keys, with their phone number\n'
          '- Parking: how many spaces and where\n'
          '- A few photos of the house';

/// A house owner gets messages only from a broker whose onboarding is done.
Future<bool> tk2OwnerReady(BuildContext context) =>
    brokerReady(context, reason: 'To send a property to a house owner, finish these steps.');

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
  bool toOwner = true,
}) async {
  if (toOwner && !await tk2OwnerReady(context) || !context.mounted) return null;
  final first = ownerName.trim().split(' ').first;
  final how = await tk2PickVia(context, title: title ?? 'Send the invite to ${first.isEmpty ? 'the owner' : first}', phone: phone, email: email, current: current);
  if (how == null) return null;
  final text = tk2OwnerEmail(how, await message());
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
