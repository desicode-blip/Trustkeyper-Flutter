import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';
import 'package:qr_flutter/qr_flutter.dart';
import 'package:zxing2/qrcode.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/account/presentation/account_screens.dart' show AccountHeader;
import 'tk2_manage_screens.dart' show Tk2ConfidentialPanel;
import '../features/payments/presentation/broker_payout_card.dart' show BrokerPayoutCard;
import 'tk2_store.dart';
import 'tk2_widgets.dart';

// Profile → "Bank for my money": where TrustKeyper sends the broker's money
// (visit fees, brokerage). Built from the main TrustKeyper app's bank step
// (Bank: account no. + IFSC, or UPI ID) plus a UPI QR photo, which is read on
// the phone and kept as the UPI ID inside it.
//
// Saved in the broker's private profile (store.account['payout']):
//   {primary: id, methods: [{id, type: bank|upi, ...}]}
// bankName / bankAccountLast4 are kept in step for the main app's profile row.
// Nothing is verified here: a penny-drop / UPI check runs before the first payout.

const _h2 = TextStyle(fontSize: 18, height: 24 / 18, fontWeight: FontWeight.w600, color: AppColors.heading);
const _body = TextStyle(fontSize: 15.5, height: 22 / 15.5, color: AppColors.body);
const _muted = TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted);

/// Most ways to receive money one broker can keep.
const tk2MaxPayoutMethods = 4;

// ------------------------------------------------------------------ data

/// One way to receive money: a bank account or a UPI ID.
class Tk2PayoutMethod {
  const Tk2PayoutMethod(this.data);
  final Map<String, dynamic> data;

  String get id => data['id'] as String? ?? '';
  bool get isBank => data['type'] == 'bank';
  String _s(String k) => data[k] as String? ?? '';

  // Bank
  String get holder => _s('holder');
  String get number => _s('accountNumber');
  String get ifsc => _s('ifsc');
  String get bank => _s('bank');
  String get branch => _s('branch');
  String get accountType => _s('accountType');
  String get last4 => number.length >= 4 ? number.substring(number.length - 4) : number;

  // UPI
  String get upiId => _s('upiId');
  String get upiName => _s('name');
  bool get fromQr => data['fromQr'] == true;

  String get title => isBank ? (bank.isEmpty ? 'Bank account' : bank) : 'UPI';
  String get line => isBank ? '${accountType == 'current' ? 'Current' : 'Savings'} · •••• $last4' : upiId;
  String get summary => isBank ? '${bank.isEmpty ? 'Bank' : bank} · ending $last4' : 'UPI · $upiId';
}

/// The broker's saved ways, primary first.
class Tk2Payout {
  Tk2Payout(this.primary, this.methods);
  final String primary;
  final List<Tk2PayoutMethod> methods;

  /// The open live workspace. UPI IDs and bank accounts saved here are for
  /// money paid straight to the broker. Razorpay's own bank check for visit
  /// fees is separate and never reads them.
  static Tk2Store? live;

  /// The live broker has at least one way to be paid.
  static bool get saved => live != null && Tk2Payout.of(live!.account).methods.isNotEmpty;

  Tk2PayoutMethod? get upi => methods.where((m) => !m.isBank).firstOrNull;

  factory Tk2Payout.of(Map<String, dynamic> account) {
    final raw = account['payout'];
    final map = raw is Map ? Map<String, dynamic>.from(raw) : const <String, dynamic>{};
    final list = [
      for (final m in (map['methods'] as List? ?? const []))
        if (m is Map) Tk2PayoutMethod(Map<String, dynamic>.from(m)),
    ];
    var primary = map['primary'] as String? ?? '';
    if (list.isNotEmpty && !list.any((m) => m.id == primary)) primary = list.first.id;
    list.sort((a, b) => (a.id == primary ? 0 : 1) - (b.id == primary ? 0 : 1));
    return Tk2Payout(primary, list);
  }

  Tk2PayoutMethod? get main => methods.isEmpty ? null : methods.first;

  /// Profile row line under "Bank for my money".
  String get summary => main == null ? 'Not added yet · bank, UPI ID or QR' : main!.summary;

  /// What goes into store.account.
  Map<String, dynamic> json() {
    final p = main;
    final bank = methods.where((m) => m.isBank).firstOrNull;
    return {
      'payout': {
        'primary': primary,
        'methods': [for (final m in methods) m.data],
      },
      // The main app's profile fields, from the primary bank (if any).
      'bankName': bank?.bank ?? '',
      'bankAccountLast4': bank?.last4 ?? '',
      'bankVerified': false,
      'payoutSummary': p?.summary ?? '',
    };
  }

  Tk2Payout put(Tk2PayoutMethod m, {bool makePrimary = false}) {
    final list = [...methods];
    final i = list.indexWhere((x) => x.id == m.id);
    if (i >= 0) {
      list[i] = m;
    } else {
      list.add(m);
    }
    return Tk2Payout(makePrimary || primary.isEmpty ? m.id : primary, list);
  }

  Tk2Payout remove(String id) {
    final list = methods.where((m) => m.id != id).toList();
    return Tk2Payout(primary == id ? (list.isEmpty ? '' : list.first.id) : primary, list);
  }

  Tk2Payout withPrimary(String id) => Tk2Payout(id, methods);

  /// Another saved way with the same account / UPI ID (not [exceptId]).
  Tk2PayoutMethod? duplicate(Map<String, dynamic> d, String exceptId) => methods.where((m) {
    if (m.id == exceptId || m.data['type'] != d['type']) return false;
    return m.isBank ? m.number == d['accountNumber'] && m.ifsc == d['ifsc'] : m.upiId == d['upiId'];
  }).firstOrNull;
}

Future<void> tk2SavePayout(Tk2Store store, Tk2Payout p) => store.saveAccount(p.json());

// ------------------------------------------------------------------ checks

final _ifscPattern = RegExp(r'^[A-Z]{4}0[A-Z0-9]{6}$');
final _upiPattern = RegExp(r'^[a-z0-9][a-z0-9._-]{1,255}@[a-z][a-z0-9.-]{1,63}$');

/// Red message for an account number, or null.
String? tk2AccountNumberError(String n) {
  if (n.isEmpty) return 'Type your account number';
  if (!RegExp(r'^\d{9,18}$').hasMatch(n)) return 'Account numbers have 9 to 18 digits';
  if (RegExp(r'^0+$').hasMatch(n)) return 'This is not a real account number';
  return null;
}

String? tk2IfscError(String v) {
  if (v.isEmpty) return 'Type the IFSC code';
  if (v.length != 11) return 'IFSC has 11 letters and numbers – you have ${v.length}';
  if (!_ifscPattern.hasMatch(v)) return '5th letter is always 0 (zero), like HDFC0001234';
  return null;
}

String? tk2UpiError(String v) {
  if (v.isEmpty) return 'Type your UPI ID';
  if (!v.contains('@')) return 'UPI ID has @ in it – like 98xxxxxx10@ybl or name@okhdfcbank';
  if (!_upiPattern.hasMatch(v)) return 'Check the UPI ID – only letters, numbers, dot, - and _ before @';
  return null;
}

String? tk2HolderError(String v) {
  if (v.trim().length < 3) return 'Type the name exactly as it is on the account';
  if (!RegExp(r"^[A-Za-z .&'()-]+$").hasMatch(v.trim())) return 'Only letters, as written in the bank';
  return null;
}

/// Whether a name on the account looks like the broker's own (shares a word).
bool tk2SameName(String a, String b) {
  Set<String> words(String s) => s.toLowerCase().split(RegExp(r'[^a-z]+')).where((w) => w.length > 2).toSet();
  final x = words(a), y = words(b);
  return x.isEmpty || y.isEmpty || x.intersection(y).isNotEmpty;
}

/// Bank and branch for an IFSC (Razorpay's public IFSC directory).
/// null = no such IFSC; throws when the lookup could not run (offline).
Future<({String bank, String branch, String city})?> tk2LookupIfsc(String ifsc, {http.Client? client}) async {
  final c = client ?? http.Client();
  try {
    final r = await c.get(Uri.parse('https://ifsc.razorpay.com/$ifsc')).timeout(const Duration(seconds: 8));
    if (r.statusCode == 404) return null;
    if (r.statusCode != 200) throw StateError('IFSC lookup ${r.statusCode}');
    final j = jsonDecode(r.body) as Map<String, dynamic>;
    String s(String k) => (j[k] as String? ?? '').trim();
    return (bank: s('BANK'), branch: s('BRANCH'), city: s('CITY'));
  } finally {
    if (client == null) c.close();
  }
}

/// What a UPI QR holds.
typedef Tk2UpiQr = ({String upiId, String name, bool fixedAmount});

/// Reads "upi://pay?pa=…&pn=…" (any case). null when it isn't a UPI QR.
Tk2UpiQr? tk2ParseUpiQr(String text) {
  final t = text.trim();
  if (!t.toLowerCase().startsWith('upi://')) return null;
  final q = t.indexOf('?');
  if (q < 0) return null;
  final params = <String, String>{};
  for (final part in t.substring(q + 1).split('&')) {
    final eq = part.indexOf('=');
    if (eq <= 0) continue;
    String v = part.substring(eq + 1);
    try {
      v = Uri.decodeQueryComponent(v);
    } catch (_) {}
    params[part.substring(0, eq).toLowerCase()] = v.trim();
  }
  final pa = (params['pa'] ?? '').toLowerCase();
  if (tk2UpiError(pa) != null) return null;
  final am = double.tryParse(params['am'] ?? '') ?? 0;
  return (upiId: pa, name: params['pn'] ?? '', fixedAmount: am > 0);
}

/// Text inside a QR photo, or null when no QR could be read. Runs off the
/// main thread; tries the photo as is, smaller, and with colours flipped.
Future<String?> tk2ReadQr(Uint8List bytes) => compute(_readQr, bytes);

String? _readQr(Uint8List bytes) {
  img.Image? decoded;
  try {
    decoded = img.decodeImage(bytes);
  } catch (_) {
    decoded = null;
  }
  if (decoded == null) return null;
  var base = img.bakeOrientation(decoded);
  if (base.width > 1600 || base.height > 1600) {
    base = base.width >= base.height ? img.copyResize(base, width: 1600) : img.copyResize(base, height: 1600);
  }
  final tries = <img.Image>[base];
  if (base.width > 800) tries.add(img.copyResize(base, width: 800));
  tries.add(img.invert(base.clone()));
  for (final image in tries) {
    final rgb = image.convert(numChannels: 3);
    final pixels = Int32List(rgb.width * rgb.height);
    var i = 0;
    for (final p in rgb) {
      pixels[i++] = 0xFF000000 | (p.r.toInt() << 16) | (p.g.toInt() << 8) | p.b.toInt();
    }
    final source = RGBLuminanceSource(rgb.width, rgb.height, pixels);
    for (final binarizer in [HybridBinarizer(source), GlobalHistogramBinarizer(source)]) {
      try {
        return QRCodeReader().decode(BinaryBitmap(binarizer), hints: DecodeHints()..put(DecodeHintType.tryHarder)).text;
      } catch (_) {}
    }
  }
  return null;
}

String _newId() => DateTime.now().microsecondsSinceEpoch.toRadixString(36);

void _toast(BuildContext context, String text) => ScaffoldMessenger.of(context)
  ..hideCurrentSnackBar()
  ..showSnackBar(SnackBar(content: Text(text)));

Future<bool> _confirm(BuildContext context, String title, String body, String yes, {bool danger = false}) async =>
    await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
        title: Text(title),
        content: Text(body, style: _body),
        actions: [
          TextButton(onPressed: () => Navigator.of(d).pop(false), child: const Text('Cancel')),
          TextButton(
            onPressed: () => Navigator.of(d).pop(true),
            child: Text(
              yes,
              style: TextStyle(color: danger ? AppColors.error : AppColors.primary, fontWeight: FontWeight.w700),
            ),
          ),
        ],
      ),
    ) ??
    false;

// ------------------------------------------------------------------ main page

/// Profile → Bank for my money.
class Tk2PayoutScreen extends StatelessWidget {
  const Tk2PayoutScreen({required this.store, super.key});
  final Tk2Store store;

  Future<void> _add(BuildContext context, String how) async {
    final p = Tk2Payout.of(store.account);
    if (p.methods.length >= tk2MaxPayoutMethods) {
      _toast(context, 'You can keep up to $tk2MaxPayoutMethods. Remove one to add another.');
      return;
    }
    switch (how) {
      case 'bank':
        await _open(context, Tk2BankForm(store: store));
      case 'upi':
        await _open(context, Tk2UpiForm(store: store));
      case 'qr':
        await tk2AddFromQr(context, store);
    }
  }

  static Future<void> _open(BuildContext context, Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));

  Future<void> _edit(BuildContext context, Tk2PayoutMethod m) =>
      _open(context, m.isBank ? Tk2BankForm(store: store, editing: m) : Tk2UpiForm(store: store, editing: m));

  Future<void> _remove(BuildContext context, Tk2PayoutMethod m) async {
    final p = Tk2Payout.of(store.account);
    final isMain = p.primary == m.id;
    final next = p.remove(m.id);
    final ok = await _confirm(
      context,
      'Remove ${m.isBank ? 'this bank account' : 'this UPI ID'}?',
      next.methods.isEmpty
          ? 'This removes your last saved preference. It does not change a linked Razorpay account.'
          : isMain
          ? 'Money will go to ${next.main!.summary} from now on.'
          : '${m.summary} will be removed.',
      'Remove',
      danger: true,
    );
    if (!ok) return;
    await tk2SavePayout(store, next);
    if (context.mounted) _toast(context, 'Removed');
  }

  Future<void> _makeMain(BuildContext context, Tk2PayoutMethod m) async {
    await tk2SavePayout(store, Tk2Payout.of(store.account).withPrimary(m.id));
    if (context.mounted) _toast(context, 'Money will go to ${m.summary}');
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final p = Tk2Payout.of(store.account);
      return Scaffold(
        backgroundColor: Colors.white,
        body: SafeArea(
          child: Column(
            children: [
              const AccountHeader('Bank for my money'),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(24, 0, 24, 32),
                  children: [
                    Text(
                      Tk2Payout.live == store
                          ? tk2UpiLater
                          : 'These are saved preferences. Razorpay requires separate account verification. Test payments never reach your bank.',
                      style: _body,
                    ),
                    const SizedBox(height: 18),
                    Tk2ConfidentialPanel(
                      others: 'tenants or owners',
                      children: [
                        if (p.methods.isEmpty)
                          _Choices(onPick: (how) => _add(context, how))
                        else ...[
                          for (final m in p.methods) ...[
                            _MethodCard(
                              method: m,
                              main: m.id == p.primary,
                              onEdit: () => _edit(context, m),
                              onRemove: () => _remove(context, m),
                              onMakeMain: () => _makeMain(context, m),
                            ),
                            const SizedBox(height: 12),
                          ],
                        ],
                      ],
                    ),
                    if (p.methods.isNotEmpty && p.methods.length < tk2MaxPayoutMethods) ...[
                      const SizedBox(height: 24),
                      const Text('Add another way', style: _h2),
                      const SizedBox(height: 12),
                      _Choices(compact: true, onPick: (how) => _add(context, how)),
                    ],
                    const SizedBox(height: 22),
                    if (Tk2Payout.live != store)
                      const _Note(
                        Icons.verified_user_outlined,
                        'Not verified yet. Before your first payout, TrustKeyper checks the account is open and in your name.',
                      ),
                    const SizedBox(height: 10),
                    const _Note(Icons.badge_outlined, 'Use an account in your own name or your business name, so payouts don\'t fail.'),
                  ],
                ),
              ),
            ],
          ),
        ),
        // Below the messages, so "UPI ID added" never covers it.
        bottomNavigationBar: Tk2Payout.live != store
            ? null
            : SafeArea(
                minimum: const EdgeInsets.fromLTRB(24, 8, 24, 16),
                child: PrimaryButton(label: 'Done', onPressed: () => Navigator.of(context).pop()),
              ),
      );
    },
  );
}

class _Note extends StatelessWidget {
  const _Note(this.icon, this.text);
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Icon(icon, size: 18, color: AppColors.muted),
      const SizedBox(width: 10),
      Expanded(child: Text(text, style: _muted)),
    ],
  );
}

/// Bank account · UPI ID · Upload QR (the main app's Bank / UPI tiles).
class _Choices extends StatelessWidget {
  const _Choices({required this.onPick, this.compact = false});
  final ValueChanged<String> onPick;
  final bool compact;

  Widget _tile(String how, IconData icon, String title, String sub, {bool wide = false, bool best = false}) => InkWell(
    key: ValueKey('payout-$how'),
    onTap: () => onPick(how),
    borderRadius: BorderRadius.circular(20),
    child: Container(
      constraints: BoxConstraints(minHeight: wide ? 0 : (compact ? 118 : 142)),
      padding: EdgeInsets.symmetric(horizontal: 14, vertical: wide ? 16 : 10),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: best && !compact ? AppColors.primary : AppColors.border, width: best && !compact ? 2 : 1),
        borderRadius: BorderRadius.circular(20),
      ),
      child: wide
          ? Row(
              children: [
                CircleAvatar(
                  radius: 26,
                  backgroundColor: best && !compact ? AppColors.primary : AppColors.surfaceMuted,
                  child: Icon(icon, color: best && !compact ? Colors.white : AppColors.primaryDark, size: 26),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading),
                      ),
                      const SizedBox(height: 3),
                      Text(sub, style: const TextStyle(fontSize: 14, color: AppColors.muted)),
                    ],
                  ),
                ),
                if (best && !compact) const Tk2Pill('Best', kind: 'info', icon: Icons.check),
              ],
            )
          : Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                CircleAvatar(
                  radius: compact ? 22 : 26,
                  backgroundColor: AppColors.surfaceMuted,
                  child: Icon(icon, color: AppColors.primaryDark, size: compact ? 22 : 26),
                ),
                const SizedBox(height: 10),
                Text(
                  title,
                  style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading),
                ),
                const SizedBox(height: 4),
                Text(
                  sub,
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 13.5, color: AppColors.muted),
                ),
              ],
            ),
    ),
  );

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      _tile('bank', Icons.account_balance_outlined, 'Bank account', 'Account number + IFSC · best for big amounts', wide: true, best: true),
      const SizedBox(height: 12),
      IntrinsicHeight(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(child: _tile('upi', Icons.alternate_email, 'UPI ID', 'Like name@okhdfcbank')),
            const SizedBox(width: 12),
            Expanded(child: _tile('qr', Icons.qr_code_scanner, 'UPI QR', 'Photo of your QR')),
          ],
        ),
      ),
    ],
  );
}

class _MethodCard extends StatelessWidget {
  const _MethodCard({required this.method, required this.main, required this.onEdit, required this.onRemove, required this.onMakeMain});
  final Tk2PayoutMethod method;
  final bool main;
  final VoidCallback onEdit, onRemove, onMakeMain;

  @override
  Widget build(BuildContext context) {
    final m = method;
    return Container(
      key: ValueKey('payout-card-${m.id}'),
      padding: const EdgeInsets.fromLTRB(16, 14, 6, 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: main ? AppColors.primary : AppColors.border, width: main ? 1.6 : 1),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              CircleAvatar(
                radius: 22,
                backgroundColor: AppColors.primarySoft,
                child: Icon(m.isBank ? Icons.account_balance_outlined : (m.fromQr ? Icons.qr_code_2 : Icons.alternate_email), color: AppColors.primaryDark),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      m.title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      m.line,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 15.5, color: AppColors.body, letterSpacing: .2),
                    ),
                    if (m.isBank) Text('${m.holder}${m.ifsc.isEmpty ? '' : ' · ${m.ifsc}'}', maxLines: 1, overflow: TextOverflow.ellipsis, style: _muted),
                    if (!m.isBank && m.upiName.isNotEmpty) Text(m.upiName, maxLines: 1, overflow: TextOverflow.ellipsis, style: _muted),
                  ],
                ),
              ),
              PopupMenuButton<String>(
                key: ValueKey('payout-menu-${m.id}'),
                color: Colors.white,
                surfaceTintColor: Colors.transparent,
                icon: const Icon(Icons.more_vert, color: AppColors.muted),
                onSelected: (v) => switch (v) {
                  'edit' => onEdit(),
                  'main' => onMakeMain(),
                  'qr' => _showQr(context, m),
                  _ => onRemove(),
                },
                itemBuilder: (_) => [
                  const PopupMenuItem(value: 'edit', child: Text('Edit')),
                  if (!main) const PopupMenuItem(value: 'main', child: Text('Make it my main')),
                  if (!m.isBank) const PopupMenuItem(value: 'qr', child: Text('Show my QR')),
                  const PopupMenuItem(
                    value: 'remove',
                    child: Text('Remove', style: TextStyle(color: AppColors.error)),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 6,
            children: [
              if (main) const Tk2Pill('Main · money comes here', kind: 'info', icon: Icons.star_rounded),
              const Tk2Pill('Not verified yet', kind: 'wait'),
              if (m.fromQr) const Tk2Pill('From your QR', icon: Icons.qr_code_2),
            ],
          ),
        ],
      ),
    );
  }
}

/// The broker's own UPI QR, made from the saved UPI ID (to show a customer).
void _showQr(BuildContext context, Tk2PayoutMethod m) => showModalBottomSheet<void>(
  context: context,
  backgroundColor: Colors.white,
  showDragHandle: true,
  builder: (sheet) => SafeArea(
    child: Padding(
      padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(m.upiName.isEmpty ? 'Scan to pay' : m.upiName, style: _h2),
          const SizedBox(height: 4),
          Text(m.upiId, style: _muted),
          const SizedBox(height: 16),
          QrImageView(
            data: Uri(scheme: 'upi', host: 'pay', queryParameters: {'pa': m.upiId, if (m.upiName.isNotEmpty) 'pn': m.upiName, 'cu': 'INR'}).toString(),
            size: 220,
          ),
          const SizedBox(height: 12),
          const Text('Any UPI app can scan this.', style: _muted),
        ],
      ),
    ),
  ),
);

// ------------------------------------------------------------------ QR upload

/// What came out of a QR photo: a UPI ID, or why there is none.
typedef Tk2QrPick = ({Tk2UpiQr? qr, String? title, String? help});

/// Asks for a photo of a UPI QR and reads it. Null when nothing was picked.
Future<Tk2QrPick?> tk2PickUpiQr(BuildContext context) async {
  final source = await showModalBottomSheet<ImageSource>(
    context: context,
    backgroundColor: Colors.white,
    showDragHandle: true,
    builder: (sheet) => SafeArea(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(24, 0, 24, 8),
            child: Text('Use the QR from GPay, PhonePe, Paytm or your bank app – or the printed one at your office.', style: _muted),
          ),
          ListTile(
            leading: const Icon(Icons.photo_library_outlined),
            title: const Text('Screenshot or photo from gallery'),
            onTap: () => Navigator.of(sheet).pop(ImageSource.gallery),
          ),
          ListTile(
            leading: const Icon(Icons.photo_camera_outlined),
            title: const Text('Take a photo of the QR'),
            onTap: () => Navigator.of(sheet).pop(ImageSource.camera),
          ),
          const SizedBox(height: 8),
        ],
      ),
    ),
  );
  if (source == null || !context.mounted) return null;
  XFile? file;
  try {
    file = await ImagePicker().pickImage(source: source, maxWidth: 2000, imageQuality: 95);
  } catch (_) {
    if (context.mounted) _toast(context, 'Could not open ${source == ImageSource.camera ? 'the camera' : 'your photos'}. Allow it in Settings.');
    return null;
  }
  if (file == null || !context.mounted) return null;
  final nav = Navigator.of(context);
  showDialog<void>(
    context: context,
    barrierDismissible: false,
    builder: (_) => const Center(child: CircularProgressIndicator()),
  );
  String? text;
  try {
    text = await tk2ReadQr(await file.readAsBytes());
  } catch (_) {
    text = null;
  }
  nav.pop();
  return tk2QrPick(text);
}

Tk2QrPick tk2QrPick(String? text) {
  final qr = text == null ? null : tk2ParseUpiQr(text);
  if (qr != null) return (qr: qr, title: null, help: null);
  return text == null
      ? (
          qr: null,
          title: 'Could not read the QR',
          help:
              'Make sure the whole QR is in the photo, sharp and not cut. A screenshot from your UPI app works best.',
        )
      : (
          qr: null,
          title: 'This is not a UPI QR',
          help:
              'This QR does not have a UPI ID in it. Use the QR from your UPI app ("Receive money" or "My QR").',
        );
}

/// Photo of a UPI QR → its UPI ID → the UPI form, filled in to check.
Future<void> tk2AddFromQr(BuildContext context, Tk2Store store) async {
  final pick = await tk2PickUpiQr(context);
  if (pick == null || !context.mounted) return;
  if (pick.qr == null) {
    final retry = await _confirm(context, pick.title!, pick.help!, 'Try again');
    if (retry && context.mounted) return tk2AddFromQr(context, store);
    return;
  }
  await Navigator.of(context).push(
    MaterialPageRoute<void>(
      builder: (_) => Tk2UpiForm(store: store, fromQr: pick.qr),
    ),
  );
}

// ------------------------------------------------------------------ forms

/// Asks before leaving a form with typed changes.
class _LeaveGuard extends StatelessWidget {
  const _LeaveGuard({required this.dirty, required this.child});
  final bool Function() dirty;
  final Widget child;

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: false,
    onPopInvokedWithResult: (didPop, _) async {
      if (didPop) return;
      final nav = Navigator.of(context);
      if (!dirty() || await _confirm(context, 'Leave without saving?', 'What you typed here will be lost.', 'Leave', danger: true)) {
        nav.pop();
      }
    },
    child: child,
  );
}

/// Add or edit a bank account.
class Tk2BankForm extends StatefulWidget {
  const Tk2BankForm({required this.store, this.editing, this.lookup = tk2LookupIfsc, super.key});
  final Tk2Store store;
  final Tk2PayoutMethod? editing;
  final Future<({String bank, String branch, String city})?> Function(String ifsc) lookup;

  @override
  State<Tk2BankForm> createState() => _Tk2BankFormState();
}

class _Tk2BankFormState extends State<Tk2BankForm> {
  late final e = widget.editing;
  late final holder = TextEditingController(text: e?.holder ?? widget.store.brokerName);
  late final number = TextEditingController(text: e?.number ?? '');
  late final again = TextEditingController(text: e?.number ?? '');
  late final ifsc = TextEditingController(text: e?.ifsc ?? '');
  late final bank = TextEditingController(text: e?.bank ?? '');
  late String type = e?.accountType.isNotEmpty == true ? e!.accountType : 'savings';
  late bool makeMain = Tk2Payout.of(widget.store.account).methods.isEmpty;
  late final String _start = _snapshot();

  /// IFSC lookup: idle · busy · found · missing · offline
  late String lookup = e != null && e!.bank.isNotEmpty ? 'found' : 'idle';
  late String branch = e?.branch ?? '';
  String _looked = '';
  bool showNumber = false, saving = false;
  Map<String, String?> errors = {};

  String _snapshot() => [holder.text, number.text, again.text, ifsc.text, bank.text, type].join('|');

  @override
  void initState() {
    super.initState();
    _looked = e?.ifsc ?? '';
  }

  @override
  void dispose() {
    for (final c in [holder, number, again, ifsc, bank]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _lookUp() async {
    final code = ifsc.text;
    if (tk2IfscError(code) != null || code == _looked) return;
    _looked = code;
    setState(() => lookup = 'busy');
    try {
      final r = await widget.lookup(code);
      if (!mounted || ifsc.text != code) return;
      setState(() {
        if (r == null) {
          lookup = 'missing';
          errors['ifsc'] = 'No bank branch has this IFSC. Check it on your cheque book or passbook.';
        } else {
          lookup = 'found';
          bank.text = r.bank;
          branch = [r.branch, r.city].where((s) => s.isNotEmpty).toSet().join(', ');
          errors.remove('ifsc');
        }
      });
    } catch (_) {
      if (!mounted || ifsc.text != code) return;
      setState(() => lookup = 'offline');
    }
  }

  Future<void> _save() async {
    final n = number.text, code = ifsc.text;
    final errs = <String, String?>{
      'holder': tk2HolderError(holder.text),
      'number': tk2AccountNumberError(n),
      'again': again.text.isEmpty ? 'Type the account number again' : (again.text != n ? 'Does not match the number above' : null),
      'ifsc': tk2IfscError(code) ?? (lookup == 'missing' ? 'No bank branch has this IFSC. Check it on your cheque book or passbook.' : null),
      'bank': lookup != 'found' && bank.text.trim().length < 2 ? 'Type your bank\'s name' : null,
    }..removeWhere((_, v) => v == null);
    final store = widget.store;
    final data = {
      'id': e?.id ?? _newId(),
      'type': 'bank',
      'holder': holder.text.trim().replaceAll(RegExp(r'\s+'), ' '),
      'accountNumber': n,
      'ifsc': code,
      'bank': bank.text.trim(),
      'branch': lookup == 'found' ? branch : '',
      'accountType': type,
      'addedAt': e?.data['addedAt'] ?? DateTime.now().millisecondsSinceEpoch,
      'verified': false,
    };
    final p = Tk2Payout.of(store.account);
    if (errs.isEmpty && p.duplicate(data, e?.id ?? '') != null) errs['number'] = 'You have already added this account';
    setState(() => errors = errs);
    if (errs.isNotEmpty) return;
    if (!tk2SameName(data['holder'] as String, store.brokerName)) {
      final go = await _confirm(
        context,
        'Is this account yours?',
        'The name on it (${data['holder']}) is not like your name (${store.brokerName}). Payouts to someone else\'s account can fail or be held for checks.',
        'Yes, save it',
      );
      if (!go || !mounted) return;
    }
    setState(() => saving = true);
    await tk2SavePayout(store, p.put(Tk2PayoutMethod(data), makePrimary: makeMain));
    if (!mounted) return;
    Navigator.of(context).pop();
    _toast(context, e == null ? 'Bank account added' : 'Bank account updated');
  }

  void _clear(String k) {
    if (errors.containsKey(k)) setState(() => errors.remove(k));
  }

  @override
  Widget build(BuildContext context) {
    final hasOthers = Tk2Payout.of(widget.store.account).methods.any((m) => m.id != e?.id);
    final isMain = e != null && Tk2Payout.of(widget.store.account).primary == e!.id;
    return _LeaveGuard(
      dirty: () => !saving && _snapshot() != _start,
      child: Scaffold(
        backgroundColor: Colors.white,
        body: SafeArea(
          child: Column(
            children: [
              AccountHeader(e == null ? 'Add bank account' : 'Edit bank account'),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(24, 0, 24, 32),
                  children: [
                    const Text('Copy these from your cheque book, passbook or bank app.', style: _body),
                    const SizedBox(height: 18),
                    Tk2ConfidentialPanel(
                      others: 'tenants or owners',
                      children: [
                        Row(
                          children: [
                            for (final t in ['savings', 'current'])
                              Padding(
                                padding: const EdgeInsets.only(right: 10),
                                child: ChoiceChip(
                                  key: ValueKey('bank-type-$t'),
                                  backgroundColor: Colors.white,
                                  label: Text(t == 'savings' ? 'Savings' : 'Current'),
                                  selected: type == t,
                                  onSelected: (_) => setState(() => type = t),
                                ),
                              ),
                          ],
                        ),
                        const SizedBox(height: 16),
                        _field(
                          'holder',
                          holder,
                          'Name on the account',
                          helper: 'Exactly as the bank writes it',
                          caps: TextCapitalization.words,
                          formatters: [LengthLimitingTextInputFormatter(80)],
                        ),
                        _field(
                          'number',
                          number,
                          'Account number',
                          digits: true,
                          obscure: !showNumber,
                          suffix: IconButton(
                            tooltip: showNumber ? 'Hide' : 'Show',
                            onPressed: () => setState(() => showNumber = !showNumber),
                            icon: Icon(showNumber ? Icons.visibility_off_outlined : Icons.visibility_outlined),
                          ),
                        ),
                        _field(
                          'again',
                          again,
                          'Type account number again',
                          digits: true,
                          obscure: !showNumber,
                          ok: again.text.isNotEmpty && again.text == number.text && tk2AccountNumberError(number.text) == null,
                        ),
                        _field(
                          'ifsc',
                          ifsc,
                          'IFSC code',
                          helper: '11 letters and numbers, like HDFC0001234',
                          caps: TextCapitalization.characters,
                          formatters: [FilteringTextInputFormatter.allow(RegExp(r'[A-Za-z0-9]')), LengthLimitingTextInputFormatter(11), _UpperCase()],
                          onChanged: (v) {
                            if (v != _looked) {
                              setState(() {
                                if (lookup != 'idle') bank.clear();
                                lookup = 'idle';
                                branch = '';
                              });
                            }
                            if (v.length == 11) _lookUp();
                          },
                        ),
                        if (lookup == 'busy')
                          const Padding(
                            padding: EdgeInsets.only(bottom: 14),
                            child: Row(
                              children: [
                                SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                                SizedBox(width: 10),
                                Text('Finding your bank…', style: _muted),
                              ],
                            ),
                          ),
                        if (lookup == 'found')
                          Container(
                            key: const ValueKey('ifsc-found'),
                            margin: const EdgeInsets.only(bottom: 14),
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: Colors.white,
                              borderRadius: BorderRadius.circular(14),
                              border: Border.all(color: AppColors.border),
                            ),
                            child: Row(
                              children: [
                                const Icon(Icons.check_circle, color: AppColors.success),
                                const SizedBox(width: 10),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        bank.text,
                                        style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
                                      ),
                                      if (branch.isNotEmpty) Text(branch, style: _muted),
                                    ],
                                  ),
                                ),
                              ],
                            ),
                          ),
                        if (lookup == 'offline' || lookup == 'missing' || (lookup == 'idle' && errors.containsKey('bank'))) ...[
                          if (lookup == 'offline')
                            const Padding(
                              padding: EdgeInsets.only(bottom: 10),
                              child: Text('Could not look up the bank right now. Type its name.', style: _muted),
                            ),
                          _field('bank', bank, 'Bank name', caps: TextCapitalization.words, formatters: [LengthLimitingTextInputFormatter(60)]),
                        ],
                      ],
                    ),
                    if (hasOthers && !isMain) ...[
                      const SizedBox(height: 8),
                      CheckboxListTile(
                        key: const ValueKey('bank-make-main'),
                        contentPadding: EdgeInsets.zero,
                        controlAffinity: ListTileControlAffinity.leading,
                        value: makeMain,
                        onChanged: (v) => setState(() => makeMain = v ?? false),
                        title: const Text('Make this my main – money comes here', style: _body),
                      ),
                    ],
                    const SizedBox(height: 20),
                    PrimaryButton(
                      label: e == null ? 'Save bank account' : 'Save changes',
                      icon: Icons.check,
                      loading: saving,
                      onPressed: saving ? null : _save,
                    ),
                    const SizedBox(height: 14),
                    const _Note(Icons.lock_outline, 'The full number is never shown again here – only the last 4 digits.'),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _field(
    String key,
    TextEditingController c,
    String label, {
    String? helper,
    bool digits = false,
    bool obscure = false,
    bool ok = false,
    Widget? suffix,
    TextCapitalization caps = TextCapitalization.none,
    List<TextInputFormatter>? formatters,
    ValueChanged<String>? onChanged,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 14),
    child: TextField(
      key: ValueKey('bank-$key'),
      controller: c,
      obscureText: obscure,
      enableSuggestions: !digits,
      autocorrect: false,
      textCapitalization: caps,
      keyboardType: digits ? TextInputType.number : TextInputType.text,
      inputFormatters: digits ? [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(18)] : formatters,
      onChanged: (v) {
        _clear(key);
        if (key == 'number') _clear('again');
        if (key == 'number' || key == 'again') setState(() {});
        onChanged?.call(v);
      },
      decoration: InputDecoration(
        labelText: label,
        helperText: helper,
        errorText: errors[key],
        errorMaxLines: 3,
        filled: true,
        fillColor: Colors.white,
        suffixIcon: suffix ?? (ok ? const Icon(Icons.check_circle, color: AppColors.success) : null),
      ),
    ),
  );
}

class _UpperCase extends TextInputFormatter {
  @override
  TextEditingValue formatEditUpdate(TextEditingValue oldValue, TextEditingValue newValue) => newValue.copyWith(text: newValue.text.toUpperCase());
}

/// Add or edit a UPI ID (also the check step after reading a QR).
class Tk2UpiForm extends StatefulWidget {
  const Tk2UpiForm({
    required this.store,
    this.editing,
    this.fromQr,
    this.pickQr = tk2PickUpiQr,
    super.key,
  });
  final Tk2Store store;
  final Tk2PayoutMethod? editing;
  final Tk2UpiQr? fromQr;
  final Future<Tk2QrPick?> Function(BuildContext context) pickQr;

  @override
  State<Tk2UpiForm> createState() => _Tk2UpiFormState();
}

class _Tk2UpiFormState extends State<Tk2UpiForm> {
  late final e = widget.editing;
  late Tk2UpiQr? qr = widget.fromQr;
  late final upi = TextEditingController(text: qr?.upiId ?? e?.upiId ?? '');
  late final name = TextEditingController(text: qr != null && qr!.name.isNotEmpty ? qr!.name : (e?.upiName ?? widget.store.brokerName));
  late bool makeMain = Tk2Payout.of(widget.store.account).methods.isEmpty;
  late final String _start = qr != null ? '' : '${upi.text}|${name.text}';
  String? error, qrTitle, qrHelp;
  bool saving = false;

  /// The name that was confirmed although it is not like the broker's own.
  String? nameOk;
  bool get nameDiffers =>
      name.text.trim().isNotEmpty &&
      nameOk != name.text.trim() &&
      !tk2SameName(name.text, widget.store.brokerName);

  Future<void> _addQr() async {
    final pick = await widget.pickQr(context);
    if (pick == null || !mounted) return;
    setState(() {
      qr = pick.qr;
      qrTitle = pick.title;
      qrHelp = pick.help;
      if (pick.qr == null) return;
      error = null;
      upi.text = pick.qr!.upiId;
      if (pick.qr!.name.isNotEmpty) name.text = pick.qr!.name;
    });
  }

  Widget _qrTile() => qrTitle != null
      ? Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: AppColors.errorSoft,
            borderRadius: BorderRadius.circular(16),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                qrTitle!,
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                  color: AppColors.error,
                ),
              ),
              const SizedBox(height: 4),
              Text(qrHelp!, style: _muted),
              const SizedBox(height: 12),
              FilledButton.icon(
                onPressed: _addQr,
                icon: const Icon(Icons.photo_camera_outlined),
                label: const Text('Take photo again'),
              ),
            ],
          ),
        )
      : Material(
          color: qr != null ? AppColors.successSoft : Colors.white,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(
              color: qr != null ? AppColors.success : AppColors.border,
            ),
          ),
          clipBehavior: Clip.antiAlias,
          child: ListTile(
            key: const ValueKey('upi-qr'),
            onTap: _addQr,
            contentPadding: const EdgeInsets.symmetric(
              horizontal: 14,
              vertical: 6,
            ),
            leading: CircleAvatar(
              backgroundColor: qr != null
                  ? AppColors.success
                  : AppColors.primary,
              foregroundColor: Colors.white,
              child: Icon(qr != null ? Icons.check : Icons.qr_code_scanner),
            ),
            title: Text(
              qr != null ? 'QR code added' : 'UPI QR code',
              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
            ),
            subtitle: Text(
              qr != null ? 'UPI ID read from QR' : 'Take photo or upload',
              style: _muted,
            ),
            trailing: qr != null
                ? const Icon(Icons.refresh, color: AppColors.primaryDark)
                : null,
          ),
        );

  @override
  void dispose() {
    upi.dispose();
    name.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final id = upi.text.trim().toLowerCase();
    var err = tk2UpiError(id);
    final store = widget.store;
    final data = {
      'id': e?.id ?? _newId(),
      'type': 'upi',
      'upiId': id,
      'name': name.text.trim(),
      'fromQr': qr != null || (e?.fromQr == true && id == e?.upiId),
      'addedAt': e?.data['addedAt'] ?? DateTime.now().millisecondsSinceEpoch,
      'verified': false,
    };
    final p = Tk2Payout.of(store.account);
    if (err == null && p.duplicate(data, e?.id ?? '') != null) err = 'You have already added this UPI ID';
    setState(() => error = err);
    if (err != null || nameDiffers) return;
    setState(() => saving = true);
    await tk2SavePayout(store, p.put(Tk2PayoutMethod(data), makePrimary: makeMain));
    if (!mounted) return;
    Navigator.of(context).pop();
    _toast(context, e == null ? 'UPI ID added' : 'UPI ID updated');
  }

  @override
  Widget build(BuildContext context) {
    final hasOthers = Tk2Payout.of(widget.store.account).methods.any((m) => m.id != e?.id);
    final isMain = e != null && Tk2Payout.of(widget.store.account).primary == e!.id;
    return _LeaveGuard(
      dirty: () => !saving && '${upi.text}|${name.text}' != _start,
      child: Scaffold(
        backgroundColor: Colors.white,
        body: SafeArea(
          child: Column(
            children: [
              AccountHeader(qr != null ? 'Check your UPI ID' : (e == null ? 'Add UPI ID' : 'Edit UPI ID')),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(24, 0, 24, 32),
                  children: [
                    Text(
                      qr != null ? 'We read this from your QR. Check it is yours, then save.' : 'Find it in GPay, PhonePe or Paytm under your name or photo.',
                      style: _body,
                    ),
                    if (qr?.fixedAmount == true) ...[
                      const SizedBox(height: 12),
                      const _Note(Icons.info_outline, 'That QR asked for a fixed amount. We only keep your UPI ID, so any amount can come to you.'),
                    ],
                    const SizedBox(height: 18),
                    Tk2ConfidentialPanel(
                      others: 'tenants or owners',
                      children: [
                        TextField(
                          key: const ValueKey('upi-id'),
                          controller: upi,
                          autocorrect: false,
                          enableSuggestions: false,
                          keyboardType: TextInputType.emailAddress,
                          inputFormatters: [FilteringTextInputFormatter.deny(RegExp(r'\s')), LengthLimitingTextInputFormatter(100), _LowerCase()],
                          onChanged: (_) => setState(() => error = null),
                          decoration: InputDecoration(
                            labelText: 'UPI ID',
                            hintText: 'name@okhdfcbank',
                            errorText: error,
                            errorMaxLines: 3,
                            filled: true,
                            fillColor: Colors.white,
                            suffixIcon: error == null && tk2UpiError(upi.text.trim()) == null ? const Icon(Icons.check_circle, color: AppColors.success) : null,
                          ),
                        ),
                        const SizedBox(height: 14),
                        TextField(
                          key: const ValueKey('upi-name'),
                          controller: name,
                          textCapitalization: TextCapitalization.words,
                          inputFormatters: [LengthLimitingTextInputFormatter(80)],
                          onChanged: (_) => setState(() {}),
                          decoration: const InputDecoration(
                            labelText: 'Name on UPI (optional)',
                            helperText: 'Shown when someone pays you',
                            filled: true,
                            fillColor: Colors.white,
                          ),
                        ),
                        if (nameDiffers) ...[
                          const SizedBox(height: 14),
                          Tk2NameWarning(
                            text:
                                'Not the same as your name, ${widget.store.brokerName}',
                            fix: 'Change UPI',
                            keep: 'Yes, use it',
                            onFix: () => setState(() {
                              upi.clear();
                              name.text = widget.store.brokerName;
                              qr = null;
                            }),
                            onKeep: () =>
                                setState(() => nameOk = name.text.trim()),
                          ),
                        ],
                        const SizedBox(height: 14),
                        const Row(
                          children: [
                            Expanded(child: Divider()),
                            Padding(
                              padding: EdgeInsets.symmetric(horizontal: 12),
                              child: Text('or', style: _muted),
                            ),
                            Expanded(child: Divider()),
                          ],
                        ),
                        const SizedBox(height: 14),
                        _qrTile(),
                      ],
                    ),
                    if (hasOthers && !isMain) ...[
                      const SizedBox(height: 8),
                      CheckboxListTile(
                        key: const ValueKey('upi-make-main'),
                        contentPadding: EdgeInsets.zero,
                        controlAffinity: ListTileControlAffinity.leading,
                        value: makeMain,
                        onChanged: (v) => setState(() => makeMain = v ?? false),
                        title: const Text('Make this my main – money comes here', style: _body),
                      ),
                    ],
                    const SizedBox(height: 20),
                    PrimaryButton(label: e == null ? 'Save UPI ID' : 'Save changes', icon: Icons.check, loading: saving, onPressed: saving ? null : _save),
                    const SizedBox(height: 14),
                    if (Tk2Payout.live == widget.store)
                      const _Note(Icons.info_outline, tk2UpiLater)
                    else
                      const _Note(
                        Icons.info_outline,
                        'UPI has a daily limit (usually ₹1 lakh). For bigger brokerage, also add a bank account.',
                      ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Live: what a saved UPI ID or bank does today. Never says money will arrive.
const tk2UpiLater =
    'For money people pay straight to you. Visit fees come through Razorpay and need a bank account it has checked.';

/// The same, once Razorpay has a bank.
const tk2UpiSpare = 'For money people pay straight to you. Visit fees go to your bank account.';

/// Live: "Where should we send your money?" with the cheque, bank and UPI
/// choices, then the saved ways.
class Tk2DirectPayoutScreen extends StatelessWidget {
  const Tk2DirectPayoutScreen({required this.store, this.lookup = tk2LookupIfsc, super.key});
  final Tk2Store store;
  final Future<({String bank, String branch, String city})?> Function(String ifsc) lookup;

  Future<void> _save(BuildContext context, Map<String, dynamic> d) async {
    final r = await lookup(d['ifsc'] as String).then<({String bank, String branch, String city})?>((v) => v, onError: (_) => null);
    if ((d['email'] as String).isNotEmpty) await store.saveAccount({'email': d['email']});
    await tk2SavePayout(
      store,
      Tk2Payout.of(store.account).put(
        Tk2PayoutMethod({
          'id': _newId(),
          'consentAt': DateTime.now().millisecondsSinceEpoch,
          'type': 'bank',
          'holder': d['name'],
          'accountNumber': d['number'],
          'ifsc': d['ifsc'],
          'bank': r?.bank ?? '',
          'branch': r?.branch ?? '',
          'addedAt': DateTime.now().millisecondsSinceEpoch,
          'verified': false,
        }),
      ),
    );
    if (context.mounted) _toast(context, 'Bank account added');
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      if (Tk2Payout.of(store.account).methods.isNotEmpty) return Tk2PayoutScreen(store: store);
      return Scaffold(
        backgroundColor: Colors.white,
        body: SafeArea(
          child: Column(
            children: [
              const AccountHeader('Get paid'),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.fromLTRB(20, 0, 20, 32),
                  children: [
                    BrokerPayoutCard(
                      status: const {'state': 'new'},
                      busy: false,
                      direct: true,
                      legalName: store.brokerName,
                      email: store.account['email'] as String?,
                      upiStore: store,
                      lookup: lookup,
                      refresh: () {},
                      register: (_) {},
                      submit: (d) => _save(context, d),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      );
    },
  );
}

/// "Name is not the same. Is this right?" with a way to fix or keep it.
class Tk2NameWarning extends StatelessWidget {
  const Tk2NameWarning({
    required this.text,
    required this.fix,
    required this.keep,
    required this.onFix,
    required this.onKeep,
    super.key,
  });
  final String text, fix, keep;
  final VoidCallback onFix, onKeep;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(14),
    decoration: BoxDecoration(
      color: AppColors.warningSoft,
      borderRadius: BorderRadius.circular(16),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(
              Icons.warning_amber_rounded,
              color: AppColors.warning,
              size: 20,
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                text,
                style: const TextStyle(color: AppColors.warning),
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Expanded(
              child: OutlinedButton(onPressed: onFix, child: Text(fix)),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: FilledButton(
                onPressed: onKeep,
                child: Text(keep, textAlign: TextAlign.center),
              ),
            ),
          ],
        ),
      ],
    ),
  );
}

/// The live "Get paid" page's UPI row: the saved UPI ID, or a tile to add one.
class Tk2LiveUpiRow extends StatelessWidget {
  const Tk2LiveUpiRow({required this.store, this.hasBank = false, super.key});
  final bool hasBank;
  final Tk2Store store;

  static bool saved(Tk2Store store) => Tk2Payout.of(store.account).upi != null;

  static Future<void> edit(BuildContext context, Tk2Store store) =>
      Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => Tk2UpiForm(
            store: store,
            editing: Tk2Payout.of(store.account).upi,
          ),
        ),
      );

  Future<void> _remove(BuildContext context, Tk2PayoutMethod m) async {
    if (!await _confirm(
      context,
      'Remove this UPI ID?',
      '${m.summary} will be removed. Your bank account does not change.',
      'Remove',
      danger: true,
    )) {
      return;
    }
    await tk2SavePayout(store, Tk2Payout.of(store.account).remove(m.id));
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: store,
    builder: (context, _) {
      final m = Tk2Payout.of(store.account).upi;
      return Container(
        padding: const EdgeInsets.fromLTRB(16, 12, 6, 12),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: AppColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                const CircleAvatar(
                  backgroundColor: AppColors.primarySoft,
                  foregroundColor: AppColors.primaryDark,
                  child: Icon(Icons.qr_code_2),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'UPI',
                        style: TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.w600,
                          color: AppColors.heading,
                        ),
                      ),
                      Text(
                        m?.upiId ?? 'UPI ID or QR',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: _muted,
                      ),
                    ],
                  ),
                ),
                TextButton(
                  onPressed: () => edit(context, store),
                  child: Text(m == null ? 'Add' : 'Edit'),
                ),
                if (m != null)
                  IconButton(
                    tooltip: 'Remove UPI',
                    onPressed: () => _remove(context, m),
                    icon: const Icon(Icons.close, color: AppColors.muted),
                  ),
              ],
            ),
            if (m != null)
              Padding(
                padding: const EdgeInsets.fromLTRB(0, 8, 10, 0),
                child: Text(
                  hasBank ? tk2UpiSpare : tk2UpiLater,
                  style: const TextStyle(
                    fontSize: 14,
                    height: 20 / 14,
                    color: AppColors.warning,
                  ),
                ),
              ),
          ],
        ),
      );
    },
  );
}

class _LowerCase extends TextInputFormatter {
  @override
  TextEditingValue formatEditUpdate(TextEditingValue oldValue, TextEditingValue newValue) => newValue.copyWith(text: newValue.text.toLowerCase());
}
