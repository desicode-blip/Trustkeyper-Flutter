import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../core/theme/app_colors.dart';
import '../features/broker/presentation/broker_onboarding.dart';
import 'tk2_cloud.dart';
import 'tk2_invite.dart';
import 'tk2_store.dart';
import 'tk2_tenant.dart';
import 'tk2_widgets.dart';

typedef Tk2To = ({String name, String phone, String email});

/// Send one home. Without [to] it opens the common share sheet (your
/// tenants first, then Copy link, then the apps). With [to] (a tenant's
/// page) it asks only which app, then opens it with the message written.
Future<void> showTk2Send(BuildContext context, Tk2Store store, Tk2Listing l, {Tk2To? to}) async {
  if (to == null) return showTk2Share(context, store, l);
  await tk2SendHomes(context, store, [l], to);
}

/// The first time a house an owner filled in is shared, the agent goes through
/// it, ending in "Save and share". Returns [homes] as they are after that, or
/// null when the agent stopped. Every other share passes straight through.
Future<List<Tk2Listing>?> tk2ReviewFirst(BuildContext context, Tk2Store store, List<Tk2Listing> homes) async {
  for (final l in homes) {
    if (!store.needsReview(store.listing(l.id) ?? l)) continue;
    final share = await context.push<bool>('/listing/${l.id}?review=1');
    if (share != true || !context.mounted) return null;
  }
  return [for (final l in homes) store.listing(l.id) ?? l];
}

/// Your tenants who are looking, for the share sheet: ones this home suits
/// first, ones it was already sent to last.
List<Tk2SharePerson> tk2PeopleFor(Tk2Store store, Tk2Listing l) {
  final rows = <(int, Tk2SharePerson)>[];
  for (final t in store.tenants) {
    if (!t.looking || t.phone.isEmpty) continue;
    final sent = t.shared.contains(l.id);
    final suits = tk2MatchHomes(t, store).any((m) => m.listing.id == l.id);
    rows.add((
      sent ? 2 : (suits ? 0 : 1),
      (name: t.name, phone: t.phone, email: t.email, tag: sent ? 'Already sent' : (suits ? 'Suits this home' : '')),
    ));
  }
  rows.sort((a, b) => a.$1.compareTo(b.$1));
  return [for (final r in rows) r.$2];
}

/// Property share: 1 your tenants in the app, 2 Copy link, 3 WhatsApp,
/// WhatsApp Business, Text message, Email, Gmail.
Future<void> showTk2Share(BuildContext context, Tk2Store store, Tk2Listing listing) async {
  final checked = await tk2ReviewFirst(context, store, [listing]);
  if (checked == null || !context.mounted) return;
  final l = checked.single;
  if (!await tk2ReadyToShare(context, store, [l]) || !context.mounted) return;
  final text = store.shareText(l);
  final pick = await tk2ShareSheet(
    context,
    title: 'Share this property',
    sub: 'Customers open the link, see the house and book a visit.',
    preview: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        tk2MessagePreview(text),
        if (l.sample)
          const Padding(
            padding: EdgeInsets.only(top: 8),
            child: Text('This is the example. Add your own property to share real details.', style: TextStyle(fontSize: 14, color: AppColors.warning)),
          ),
      ],
    ),
    people: tk2PeopleFor(store, l),
    peopleTitle: 'Send to your tenants',
    order: const ['people', 'copy', 'apps'],
  );
  if (pick == null || !context.mounted) return;
  final person = pick.person;
  if (person != null) {
    await tk2SendHomes(context, store, [l], (name: person.name, phone: person.phone, email: person.email));
    return;
  }
  final opened = await tk2OpenVia(context, pick.via, text: text, subject: l.publicTitle);
  if (!opened && context.mounted) await tk2OpenVia(context, 'copy', text: text);
}

/// Send [homes] to one person in one message: ask which app (with their
/// number and email), open it with the message written, and remember the
/// homes as sent to them. Returns false when nothing went out.
Future<bool> tk2SendHomes(BuildContext context, Tk2Store store, List<Tk2Listing> homes, Tk2To to) async {
  if (homes.isEmpty) return false;
  final checked = await tk2ReviewFirst(context, store, homes);
  if (checked == null || !context.mounted) return false;
  homes = checked;
  if (!await tk2ReadyToShare(context, store, homes) || !context.mounted) return false;
  if (!await tk2SureToSendAgain(context, store, homes, to) || !context.mounted) return false;
  final first = to.name.trim().split(' ').first;
  final via = await tk2PickVia(context, title: 'Send to ${first.isEmpty ? to.phone : first}', phone: to.phone, email: to.email);
  if (via == null || !context.mounted) return false;
  final text = homes.length == 1
      ? store.shareText(homes.single, toName: to.name, toPhone: to.phone.isNotEmpty ? to.phone : to.email)
      : store.shareManyText(homes, tenantName: to.name, tenantPhone: to.phone.isNotEmpty ? to.phone : to.email);
  var opened = false;
  try {
    opened = await tk2OpenVia(context, via, phone: to.phone, email: to.email, text: text, subject: homes.length == 1 ? homes.single.publicTitle : 'Homes for you');
  } catch (_) {}
  if (!opened) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(behavior: SnackBarBehavior.floating, content: Text('${tk2ViaName(via)} did not open. Try another way.')));
    }
    return false;
  }
  for (final l in homes) {
    await store.sendListing(
      l.id,
      name: to.name,
      phone: to.phone,
      email: to.email,
      whatsapp: via.startsWith('whatsapp'),
      sms: via == 'sms',
      byEmail: via == 'email' || via == 'gmail',
    );
  }
  if (context.mounted && via != 'copy') {
    final who = first.isEmpty ? to.phone : first;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(behavior: SnackBarBehavior.floating, content: Text(homes.length == 1 ? 'Marked as sent to $who' : '${homes.length} homes marked as sent to $who')),
    );
  }
  return true;
}

/// Visits this person already has to [listingId], newest first. Cancelled ones don't count.
List<Tk2Visit> tk2EarlierVisits(Tk2Store store, String listingId, String phone) {
  // Last 10 digits: the same number with or without its country code.
  String key(String p) {
    final d = p.replaceAll(RegExp(r'\D'), '');
    return d.length > 10 ? d.substring(d.length - 10) : d;
  }

  final who = key(phone);
  if (who.length < 6) return const [];
  const counts = {VisitStatus.booked, VisitStatus.done, VisitStatus.noShow};
  return [
    for (final v in store.visits)
      if (v.listingId == listingId && counts.contains(v.status) && key(v.customerPhone) == who) v,
  ]..sort((a, b) => b.at.compareTo(a.at));
}

/// Small warning when the person already has visits to a home being sent
/// again: how many, on which dates. True to send (also when there are none).
Future<bool> tk2SureToSendAgain(BuildContext context, Tk2Store store, List<Tk2Listing> homes, Tk2To to) async {
  final before = [
    for (final l in homes)
      if (tk2EarlierVisits(store, l.id, to.phone) case final seen when seen.isNotEmpty) (home: l, visits: seen),
  ];
  if (before.isEmpty) return true;
  final name = to.name.trim().isEmpty ? to.phone : to.name.trim().split(' ').first;
  String line(Tk2Visit v) {
    final at = DateTime.fromMillisecondsSinceEpoch(v.at);
    final how = switch (v.status) {
      VisitStatus.done => 'visited',
      VisitStatus.noShow => 'did not come',
      _ => at.isAfter(DateTime.now()) ? 'booked, still to come' : 'booked',
    };
    return '• ${tk2Day(at, now: DateTime(2000))} ${at.year}, ${tk2Time(at)} – $how';
  }

  String block(({Tk2Listing home, List<Tk2Visit> visits}) b) {
    final n = b.visits.length;
    return [
      if (homes.length == 1) '$name already has $n ${n == 1 ? 'visit' : 'visits'} for this property:' else '${b.home.publicTitle}: $n ${n == 1 ? 'visit' : 'visits'}',
      for (final v in b.visits.take(5)) line(v),
      if (n > 5) '• and ${n - 5} more',
    ].join('\n');
  }

  final sure = await showDialog<bool>(
    context: context,
    builder: (d) => AlertDialog(
      key: const ValueKey('send-again'),
      scrollable: true,
      title: const Text('Send again?'),
      content: Text(
        [
          if (homes.length > 1) '$name already has visits for:',
          for (final b in before) block(b),
          'The new link lets $name book a new visit. Are you sure?',
        ].join('\n\n'),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('No')),
        TextButton(key: const ValueKey('send-again-yes'), onPressed: () => Navigator.pop(d, true), child: const Text('Yes, send')),
      ],
    ),
  );
  return sure ?? false;
}

/// A link only works for the tenant when the house is active and saved on
/// the server. Checks both (saving it now if needed) and says what is wrong.
Future<bool> tk2ReadyToShare(BuildContext context, Tk2Store store, List<Tk2Listing> homes) async {
  final messenger = ScaffoldMessenger.of(context);
  void say(String text) => messenger.showSnackBar(SnackBar(behavior: SnackBarBehavior.floating, content: Text(text)));
  if (Tk2Cloud.live && homes.any((l) => l.sample || l.rent <= 0)) {
    say('Finish adding your own property and rent before sharing.');
    return false;
  }
  final off = homes.where((l) => !l.sample && !store.isActive(l.id)).toList();
  if (off.isNotEmpty) {
    say(off.length == 1 ? 'This property is not active. Turn on Active at the top of its page to share it.' : 'Some of these properties are not active. Turn them on to share.');
    return false;
  }
  // Tenants book and pay on the link, so the money needs somewhere to go.
  if (homes.any((l) => !l.sample)) {
    if (!await tenantLinkReady(context, reason: 'Before you send a property to a tenant, finish these steps.')) return false;
  }
  final sync = store.sync;
  if (sync == null) return true;
  for (final l in homes) {
    if (l.sample) continue;
    if (!await sync.ensureOnline(l.id)) {
      say('Could not put this property online. Check your internet and try again.');
      return false;
    }
  }
  return true;
}

/// Sheet heading with an optional Back (shared by Share and the owner invite).
Widget tk2SheetTitle(String title, String sub, {VoidCallback? onBack}) => Padding(
  padding: const EdgeInsets.only(bottom: 16),
  child: Row(
    children: [
      if (onBack != null) ...[IconButton(onPressed: onBack, icon: const Icon(Icons.chevron_left), tooltip: 'Back'), const SizedBox(width: 4)],
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.heading),
            ),
            const SizedBox(height: 4),
            Text(
              sub,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 15, color: AppColors.muted),
            ),
          ],
        ),
      ),
    ],
  ),
);

/// One tappable row in a bottom sheet.
Widget tk2SheetRow({Key? key, required Widget leading, required String title, String? sub, Widget? trailing, required VoidCallback onTap, bool on = false}) => Padding(
  key: key,
  padding: const EdgeInsets.only(bottom: 10),
  child: Material(
    color: on ? AppColors.primarySoft : Colors.white,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(16),
      side: BorderSide(color: on ? AppColors.primary : AppColors.border, width: on ? 1.6 : 1),
    ),
    child: InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(
          children: [
            leading,
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
                  ),
                  if (sub != null)
                    Text(
                      sub,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 14, color: AppColors.muted),
                    ),
                ],
              ),
            ),
            ?trailing,
          ],
        ),
      ),
    ),
  ),
);
