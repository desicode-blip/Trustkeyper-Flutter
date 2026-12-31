import 'dart:convert';

import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../tk2/tk2_invite.dart';
import '../../payments/data/live_visit_gateway.dart';
import '../../payments/data/visit_site.dart';
import '../data/broker_property_repository.dart';
import '../data/private_documents.dart';
import 'broker_access_gate.dart';
import 'broker_onboarding.dart';

class PropertyVisitButton extends StatelessWidget {
  const PropertyVisitButton({
    required this.source,
    required this.suggestion,
    super.key,
  });
  factory PropertyVisitButton.saved(BrokerProperty home) => PropertyVisitButton(
    source: 'property/${home.id}',
    suggestion: [
      home.rooms,
      home.area,
      home.city,
    ].map((v) => v.trim()).where((v) => v.isNotEmpty).join(' · '),
  );
  final String source, suggestion;
  @override
  Widget build(BuildContext context) {
    if (BrokerAccess.of(context) == null) {
      return const SizedBox.shrink();
    }
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 10),
      child: OutlinedButton.icon(
        icon: const Icon(Icons.ios_share),
        label: const Text('Share with tenant'),
        onPressed: () async {
          // Tenants pay for the visit, so the money needs somewhere to go.
          final ready = await tenantLinkReady(
            context,
            sendAnyway: false,
            reason:
                'Tenants book and pay for visits on this link. To receive that money, finish these steps.',
          );
          if (!ready || !context.mounted) return;
          final uid = LiveVisitGateway.auth.currentUser?.uid;
          if (uid == null) return;
          Navigator.of(context).push(
            MaterialPageRoute<void>(
              builder: (_) => PropertyVisitShare(
                gateway: LiveVisitGateway(uid),
                source: source,
                suggestion: suggestion,
              ),
            ),
          );
        },
      ),
    );
  }
}

/// The public URL never contains a raw property ID, owner name or flat number.
/// A new random suffix keeps previously closed links closed.
String propertyVisitPrefix(String uid, String source) =>
    'pv_${sha256.convert(utf8.encode(jsonEncode([uid, source]))).toString().substring(0, 32)}_';

class PropertyVisitShare extends StatefulWidget {
  const PropertyVisitShare({
    required this.gateway,
    required this.source,
    required this.suggestion,
    super.key,
  });
  final LiveVisitGateway gateway;
  final String source, suggestion;
  @override
  State<PropertyVisitShare> createState() => _PropertyVisitShareState();
}

class _PropertyVisitShareState extends State<PropertyVisitShare> {
  final title = TextEditingController(), fee = TextEditingController();
  late final prefix = propertyVisitPrefix(widget.gateway.uid, widget.source);
  late String id = prefix + LiveVisitGateway.newId();
  bool busy = false, loaded = false, active = false, editing = false;
  String? error;
  @override
  void initState() {
    super.initState();
    run(load);
  }

  @override
  void dispose() {
    title.dispose();
    fee.dispose();
    super.dispose();
  }

  Future<void> run(Future<void> Function() fn) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await fn();
    } on DocumentFailure catch (e) {
      error = e.message;
    } catch (_) {
      error = 'Could not confirm the result. Check your connection and reload.';
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> load() async {
    final result = await widget.gateway.call('my_listings');
    if (!mounted) return;
    final matches = (result['listings'] as List).whereType<Map>().where(
      (v) => v['listingId'].toString().startsWith(prefix),
    );
    if (matches.length > 1) {
      throw const DocumentFailure(
        'Multiple links found. Review active links in My visits before sharing.',
      );
    }
    final row = matches.firstOrNull;
    active = row != null;
    id = row == null
        ? prefix + LiveVisitGateway.newId()
        : row['listingId'] as String;
    title.text = row?['title'] as String? ?? widget.suggestion;
    fee.text = row?['fee']?.toString() ?? '';
    editing = !active;
    loaded = true;
  }

  Future<void> publish() async {
    final label = title.text.trim();
    final amount = int.tryParse(fee.text.trim());
    if (label.length < 2 || label.length > 100) {
      throw const DocumentFailure('Use 2–100 characters for the tenant title.');
    }
    if (amount == null || (amount != 0 && (amount < 10 || amount > 500))) {
      throw const DocumentFailure(
        'Choose ₹0 or a whole amount from ₹10 to ₹500.',
      );
    }
    if (active) {
      final current = await widget.gateway.call('listing', {'listingId': id});
      if (current['isBroker'] != true) {
        throw const DocumentFailure('This link is no longer available.');
      }
    }
    final res = await widget.gateway.call('publish', {
      'listingId': id,
      'title': label,
      'fee': amount,
      'active': true,
    });
    if (!mounted) return;
    if (res['listingId'] != id ||
        res['active'] != true ||
        res['fee'] != amount) {
      throw const DocumentFailure('Reload to check the published link.');
    }
    title.text = label;
    fee.text = amount.toString();
    active = true;
    editing = false;
  }

  Future<void> closeLink() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Stop new bookings?'),
        content: const Text(
          'This link will stop working. Confirmed visits and receipts stay available.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Keep open'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Close link'),
          ),
        ],
      ),
    );
    if (!mounted || confirmed != true) return;
    final res = await widget.gateway.call('publish', {
      'listingId': id,
      'fee': int.parse(fee.text),
      'title': title.text,
      'active': false,
    });
    if (!mounted) return;
    if (res['active'] != false || res['listingId'] != id) {
      throw const DocumentFailure('Reload to check whether the link closed.');
    }
    Navigator.pop(context);
  }

  Future<void> share() async {
    final url = visitLink(id);
    final choice = await tk2ShareSheet(
      context,
      title: 'Share with tenant',
      sub: title.text,
    );
    if (!mounted || choice == null) return;
    final cost = fee.text == '0' ? 'Free visit' : 'Visit fee ₹${fee.text}';
    final sent = await tk2OpenVia(
      context,
      choice.via,
      subject: 'Book a property visit',
      text:
          '${title.text}\n$cost\nChoose your visit time on TrustKeyper:\n$url',
    );
    if (!sent) {
      throw const DocumentFailure(
        'Could not open that app. Copy the link instead.',
      );
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Share with tenant')),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(22),
        children: [
          if (busy) const LinearProgressIndicator(),
          if (error != null)
            Text(
              error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          if (!loaded && !busy)
            OutlinedButton(
              onPressed: () => run(load),
              child: const Text('Reload'),
            ),
          if (loaded && editing) ...[
            Text(
              'What the tenant sees',
              style: Theme.of(context).textTheme.headlineSmall,
            ),
            const SizedBox(height: 8),
            const Text(
              'Share only the rooms and locality. Leave out the flat number, owner details and key instructions.',
            ),
            const SizedBox(height: 20),
            TextField(
              controller: title,
              enabled: !busy,
              maxLength: 100,
              decoration: const InputDecoration(
                labelText: 'Public property title',
                hintText: '2 BHK · Indiranagar',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: fee,
              onChanged: (_) => setState(() {}),
              enabled: !busy,
              keyboardType: TextInputType.number,
              inputFormatters: [
                FilteringTextInputFormatter.digitsOnly,
                LengthLimitingTextInputFormatter(3),
              ],
              decoration: const InputDecoration(
                labelText: 'Visit fee in ₹',
                helperText: '₹0 for free or ₹10–₹500 for a paid visit',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 18),
            const Text(
              'Only share an available property. Anyone with the link can sign in and book.',
            ),
            if (fee.text != '0')
              const Text(
                'For paid visits you earn 95% after code confirmation. If the tenant cancels or misses the visit, they get 10% back and you earn 50%. If you cancel, they get a full refund and your next completed paid visit earns ₹0.',
              ),
            if (active)
              const Text(
                'Changes apply to new bookings through the same link.',
              ),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: busy ? null : () => run(publish),
              child: Text(active ? 'Update visit link' : 'Create visit link'),
            ),
            if (active)
              TextButton(
                onPressed: busy ? null : () => run(load),
                child: const Text('Discard changes'),
              ),
          ] else if (loaded) ...[
            const Icon(
              Icons.check_circle_outline,
              color: Colors.green,
              size: 48,
            ),
            const SizedBox(height: 14),
            Text(title.text, style: Theme.of(context).textTheme.headlineSmall),
            Text(
              fee.text == '0' ? 'Free visit' : 'Visit fee ₹${fee.text}',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 14),
            const Text(
              'The tenant opens the link, signs in and chooses a time. After booking, open Home → My visits to confirm their code.',
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: busy ? null : () => run(share),
              icon: const Icon(Icons.ios_share),
              label: const Text('Share with tenant'),
            ),
            OutlinedButton(
              onPressed: busy
                  ? null
                  : () => run(() async {
                      await Clipboard.setData(
                        ClipboardData(text: visitLink(id).toString()),
                      );
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('Tenant link copied.')),
                        );
                      }
                    }),
              child: const Text('Copy tenant link'),
            ),
            TextButton(
              onPressed: busy ? null : () => setState(() => editing = true),
              child: const Text('Edit title or fee'),
            ),
            TextButton(
              onPressed: busy ? null : () => run(closeLink),
              child: const Text('Close visit link'),
            ),
          ],
        ],
      ),
    ),
  );
}
