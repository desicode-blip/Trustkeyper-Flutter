import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import '../../../tk2/tk2_cloud.dart';
import '../../../tk2/tk2_store.dart';
import '../../broker/data/bank_push.dart';
import '../../broker/data/private_documents.dart';
import '../data/live_visit_gateway.dart';
import '../data/visit_site.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:url_launcher/url_launcher.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../../tk2/tk2_payout.dart' show Tk2Payout;
import 'broker_bank_summary.dart';
import 'broker_payout_card.dart';

class LiveVisitScreen extends StatefulWidget {
  const LiveVisitScreen({
    super.key,
    required this.listingId,
    this.embedded = false,
    this.bankOnly = false,
    this.historyOnly = false,
    this.editBank = false,
    this.legalName,
    this.email,
    this.session,
  });
  final LiveVisitGateway? session;
  final bool embedded;
  final bool bankOnly;
  final bool historyOnly;
  final bool editBank;
  final String? legalName, email;
  final String listingId;
  @override
  State<LiveVisitScreen> createState() => _LiveVisitState();
}

class _LiveVisitState extends State<LiveVisitScreen>
    with WidgetsBindingObserver {
  BankPush? bankPush;
  BankPushStatus? pushStatus;

  Future<void> preparePush() async {
    if (!widget.bankOnly || gateway == null || !BankPush.supported) return;
    final push = bankPush ??= BankPush(gateway!.uid)
      ..onAlert = showBankAlert
      ..onStatus = updatePush;
    final status = await push.prepare().timeout(
      const Duration(seconds: 15),
      onTimeout: () => BankPushStatus.unavailable,
    );
    updatePush(status);
  }

  void updatePush(BankPushStatus value) {
    if (mounted) setState(() => pushStatus = value);
  }

  void showBankAlert() {
    if (!mounted || busy || bank?['state'] == 'verified') return;
    unawaited(
      run(() async {
        final saved = await gateway!.payoutStatus(savedOnly: true);
        if (saved['state'] == 'verified') {
          bank = saved;
          bankRevision++;
          showTop();
        }
      }),
    );
  }

  bool anotherBooking = false;
  final scroll = ScrollController();

  void showTop() {
    if (mounted && scroll.hasClients) scroll.jumpTo(0);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed &&
        widget.bankOnly &&
        !busy &&
        bankPush != null &&
        bank?['state'] != 'verified') {
      unawaited(preparePush());
    }
    if (state == AppLifecycleState.resumed &&
        !busy &&
        !widget.bankOnly &&
        gateway != null &&
        receipt == null &&
        broker &&
        bank?['state'] == 'verified') {
      run(history);
    }
  }

  final phone = TextEditingController(text: '+91'),
      pin = TextEditingController(),
      title = TextEditingController(),
      fee = TextEditingController(),
      name = TextEditingController(),
      code = TextEditingController();
  bool sent = false, busy = false, pending = false;
  String? notice;
  LiveRow? listing, receipt, bank;
  List<LiveRow> visits = [], saved = [];
  DateTime? time;
  late bool broker = widget.listingId.isEmpty;
  late String id = broker ? LiveVisitGateway.newId() : widget.listingId;
  LiveVisitGateway? gateway;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    if (widget.session != null ||
        previousSite ||
        LiveVisitGateway.auth.currentUser != null) {
      run(startVisit);
    }
  }

  bool get previousSite =>
      kIsWeb &&
      Uri.base.host == previousVisitHost &&
      widget.listingId.isNotEmpty;

  Future<void> openCurrentSite() async {
    if (!await launchUrl(
      visitLink(widget.listingId),
      webOnlyWindowName: '_self',
    )) {
      throw const DocumentFailure('Reopen your visit link to continue.');
    }
  }

  Future<void> startVisit() async {
    if (previousSite) {
      // A pending checkout belongs to this origin and this user. Keep its
      // recovery controls available before starting any new checkout.
      final prefs = await SharedPreferences.getInstance();
      if (!prefs.getKeys().any(
        (key) => key.startsWith('tk_live_visit_pending_'),
      )) {
        return openCurrentSite();
      }
    }
    if (widget.session != null || LiveVisitGateway.auth.currentUser != null) {
      await load();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    bankPush?.dispose();
    scroll.dispose();
    for (final c in [phone, pin, title, fee, name, code]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> run(Future<void> Function() action) async {
    if (busy) return;
    setState(() {
      busy = true;
      notice = null;
    });
    try {
      await action();
    } on DocumentFailure catch (e) {
      notice = e.message;
    } catch (_) {
      notice = 'Could not confirm the result. Refresh before trying again.';
    } finally {
      if (mounted) {
        setState(() => busy = false);
        if (notice != null) {
          ScaffoldMessenger.of(context)
            ..hideCurrentSnackBar()
            ..showSnackBar(SnackBar(content: Text(notice!)));
        }
      }
    }
  }

  Future<void> load() async {
    gateway =
        widget.session ??
        LiveVisitGateway(LiveVisitGateway.auth.currentUser!.uid);
    if (widget.bankOnly) {
      await checkBank();
      if (mounted && (bank?['state'] != 'verified' || widget.editBank)) {
        unawaited(preparePush());
      }
      return;
    }
    final outstanding = await gateway!.pending();
    pending = outstanding != null;
    if (pending &&
        widget.listingId.isNotEmpty &&
        outstanding?['listingId'] == id) {
      try {
        await recoverPayment();
        if (receipt != null) return;
      } on DocumentFailure {
        // Keep recovery actions available even when the link has since closed.
        notice = 'Checking the earlier payment. Do not pay again if debited.';
      }
    }
    if (previousSite && !pending) return openCurrentSite();
    if (widget.listingId.isNotEmpty) {
      try {
        listing = await gateway!.call('listing', {'listingId': id});
      } on DocumentFailure {
        await history();
        rethrow;
      }
      broker = listing!['isBroker'] == true;
      title.text = listing!['title'] as String;
      fee.text = listing!['fee'].toString();
    }
    if (broker) {
      await checkBank();
    } else {
      await history();
    }
  }

  int bankRevision = 0;

  Widget bankCard() => BrokerPayoutCard(
    key: ValueKey((
      gateway!.uid,
      // A refused submission keeps what was typed, to check and correct.
      bank?['state'] == 'correction' ? 'new' : bank?['state'],
      bank?['canEdit'],
      bankRevision,
    )),
    busy: busy,
    startEditing: widget.editBank && bankRevision == 0,
    legalName: widget.legalName,
    email: widget.email,
    upiStore: Tk2Payout.live?.recordOwner == gateway!.uid
        ? Tk2Payout.live
        : null,
    changeBank: (data) => run(() async {
      try {
        if (pushStatus == null || pushStatus == BankPushStatus.unavailable) {
          await preparePush();
        }
        if (!mounted) return;
        bank = await gateway!.call('change_bank', data);
        bankRevision++;
      } on DocumentFailure {
        // A timeout can follow an accepted update. Never resubmit automatically.
        await checkBank();
        rethrow;
      }
    }),
    status: bank,
    refresh: () => run(checkBank),
    register: (value) => run(() async {
      bank = await gateway!.registerBroker(
        value,
        existing: bank?['state'] == 'addRole',
      );
    }),
    submit: (data) => run(() async {
      try {
        if (pushStatus == null || pushStatus == BankPushStatus.unavailable) {
          await preparePush();
        }
        if (!mounted) return;
        bank = await gateway!.call('onboard', data);
        bankRevision++;
      } on DocumentFailure {
        try {
          await checkBank();
        } catch (_) {
          bank = {'state': 'error'};
        }
        // An error response can follow a successful provider registration.
        // Prefer the server's current status over a stale submission error.
        if (!const {
          'pending',
          'verified',
          'review',
          'rejected',
          'sending',
          'unconfirmed',
        }.contains(bank?['state'])) {
          rethrow;
        }
      }
    }),
  );

  Future<void> checkBank() async {
    try {
      bank = await gateway!.payoutStatus();
    } catch (_) {
      bank = {'state': 'error'};
      rethrow;
    }
    if (!widget.bankOnly && bank?['state'] == 'verified') {
      await history();
      if (!widget.historyOnly) await loadListings();
    } else {
      saved = [];
      visits = [];
    }
  }

  Future<void> loadListings() async {
    final rows = await gateway!.call('my_listings');
    saved = (rows['listings'] as List)
        .map((e) => LiveRow.from(e as Map))
        .toList();
  }

  void selectListing(LiveRow? row) {
    listing = row;
    id = row?['listingId'] as String? ?? LiveVisitGateway.newId();
    title.text = row?['title'] as String? ?? '';
    fee.text = row?['fee']?.toString() ?? '';
  }

  Future<void> switchRole(bool showBroker) async {
    setState(() {
      broker = showBroker;
      visits = [];
      anotherBooking = false;
      bank = null;
      selectListing(null);
    });
    if (broker) {
      await checkBank();
    } else {
      await history();
    }
  }

  Future<void> history() async {
    final result = await gateway!.call('history', {'broker': broker});
    visits =
        (result['visits'] as List).map((e) => LiveRow.from(e as Map)).toList()
          ..sort((a, b) => (b['at'] as int).compareTo(a['at'] as int));
  }

  Future<void> signIn() async {
    if (!sent && !RegExp(r'^\+[1-9][0-9]{7,14}$').hasMatch(phone.text.trim())) {
      throw const DocumentFailure(
        'Include the country code, for example +91, followed by your mobile number.',
      );
    }
    final error = sent
        ? await Tk2Cloud.verifyCode(pin.text.trim())
        : await Tk2Cloud.sendCode(
            phone.text.trim(),
            webAuth: LiveVisitGateway.auth,
          );
    if (error != null) throw DocumentFailure(error);
    if (LiveVisitGateway.auth.currentUser != null) {
      await load();
    } else {
      sent = true;
    }
  }

  Future<void> closeListing() async {
    if (listing == null || widget.historyOnly) return;
    if (!await confirmClose(
      'Close this listing?',
      'This stops new bookings. Confirmed visits stay available.',
      'Close listing',
    )) {
      return;
    }
    await gateway!.call('publish', {
      'listingId': id,
      'title': title.text,
      'fee': int.parse(fee.text),
      'active': false,
    });
    notice = 'Listing closed. Existing visit receipts are still available.';
    selectListing(null);
    showTop();
    await loadListings();
    await history();
  }

  String date(int value) => DateFormat(
    'd MMM, h:mm a',
  ).format(DateTime.fromMillisecondsSinceEpoch(value));
  Future<void> pick() async {
    final now = DateTime.now();
    final day = await showDatePicker(
      context: context,
      initialDate: now,
      firstDate: now,
      lastDate: now.add(const Duration(days: 365)),
    );
    if (!mounted || day == null) return;
    final at = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(now.add(const Duration(hours: 2))),
    );
    if (at != null && mounted) {
      setState(
        () => time = DateTime(day.year, day.month, day.day, at.hour, at.minute),
      );
    }
  }

  Future<void> book() async {
    if (name.text.trim().length < 2 ||
        time == null ||
        time!.isBefore(DateTime.now().add(const Duration(hours: 1)))) {
      throw const DocumentFailure(
        'Enter your name and pick a time at least one hour ahead.',
      );
    }
    pending = true;
    anotherBooking = false;
    try {
      receipt = await gateway!.book(
        id,
        name.text.trim(),
        time!,
        listing!['fee'] * 100 as int,
      );
    } finally {
      pending = await gateway!.pending() != null;
      showTop();
    }
  }

  Future<void> recoverPayment() async {
    receipt = await gateway!.recover();
    pending = false;
    showTop();
  }

  Future<bool> confirmClose(
    String title,
    String message,
    String action,
  ) async =>
      await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          title: Text(title),
          content: Text(message),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(c, false),
              child: const Text('Go back'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(c, true),
              child: Text(action),
            ),
          ],
        ),
      ) ??
      false;

  Future<void> open(String ref) async {
    receipt = await gateway!.call('receipt', {'visitId': ref});
    code.clear();
    showTop();
  }

  Future<void> change(String action, String warning) async {
    if (action == 'complete' &&
        !RegExp(r'^[0-9]{4}$').hasMatch(code.text.trim())) {
      throw const DocumentFailure(
        'Enter the four-digit visit code from the tenant’s receipt.',
      );
    }
    final ref = receipt!['id'] as String;
    final yes = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Confirm visit update'),
        content: Text(warning),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(c, false),
            child: const Text('Go back'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(c, true),
            child: const Text('Confirm'),
          ),
        ],
      ),
    );
    if (yes != true) return;
    if (action == 'complete') {
      final result = await gateway!.call('complete', {
        'visitId': ref,
        'code': code.text.trim(),
      });
      if (result['result'] != 'done') {
        throw DocumentFailure(switch (result['result']) {
          'locked' => 'Too many attempts. Wait 15 minutes.',
          'window' => 'Visit confirmation is outside the allowed time.',
          _ => 'Check the four-digit visit code.',
        });
      }
    } else {
      await gateway!.call('cancel', {'visitId': ref, 'status': action});
    }
    await open(ref);
  }

  Widget button(
    String label,
    Future<void> Function() fn, {
    bool primary = false,
  }) => primary
      ? FilledButton(onPressed: busy ? null : () => run(fn), child: Text(label))
      : OutlinedButton(
          onPressed: busy ? null : () => run(fn),
          child: Text(label),
        );
  Widget input(
    String label,
    TextEditingController controller, {
    bool digits = false,
  }) => TextField(
    enabled: !busy,
    controller: controller,
    keyboardType: digits ? TextInputType.number : TextInputType.text,
    inputFormatters: digits
        ? [
            FilteringTextInputFormatter.digitsOnly,
            if (controller == code) LengthLimitingTextInputFormatter(4),
          ]
        : null,
    decoration: InputDecoration(
      labelText: label,
      border: const OutlineInputBorder(),
    ),
  );
  List<Widget> details(LiveRow row) {
    final owner = row['isBroker'] == true, amount = row['amountPaise'] as int;
    final share = Tk2Store.moneyPaise(
      row['brokerEntitlementPaise'] as int? ?? 0,
    );
    final refund = Tk2Store.moneyPaise(row['refundAmountPaise'] as int? ?? 0);
    return [
      if ((row['listingTitle'] as String? ?? '').isNotEmpty)
        Text(
          row['listingTitle'] as String,
          style: Theme.of(context).textTheme.headlineSmall,
        ),
      Text(
        '${date(row['at'] as int)} · ${Tk2Store.moneyPaise(amount)}',
        style: Theme.of(context).textTheme.titleLarge,
      ),
      Text('Visit · ${row['status']}   Payment · ${row['paymentStatus']}'),
      if (row['status'] == 'cancelled')
        const Text(
          'This visit is cancelled. There is no visit code or property agent payout.',
        ),
      if (row['refundStatus'] != 'not_required')
        Text('Refund · $refund · ${row['refundStatus']}'),
      if (owner && row['status'] != 'booked')
        Text('Your share · $share · ${row['settlementStatus']}'),
      if (owner && row['penaltyVisitOwed'] == true)
        const Text('Your next completed paid visit earns ₹0.'),
      if (row['brokerAbsence'] == 'reported')
        const Text('Property agent absence is under review.'),
      if (row['status'] == 'booked' && row['brokerAbsence'] != 'reported') ...[
        if (owner) ...[
          const Text(
            'After the visit, ask the tenant for the four-digit code on their booking receipt. Never use a login OTP.',
          ),
          input('Tenant’s visit code', code, digits: true),
          button(
            'Confirm visit',
            () => change(
              'complete',
              'Confirm only after the visit. This releases any eligible property agent share and ends cancellations.',
            ),
            primary: true,
          ),
          button(
            'Cancel as agent',
            () => change(
              'cancelled',
              amount == 0
                  ? 'Cancel this free visit?'
                  : 'The tenant gets the full fee back. You earn ₹0 on your next completed paid visit.',
            ),
          ),
          button(
            'Tenant did not arrive',
            () => change(
              'noShow',
              'Wait at least 15 minutes. The tenant gets 10% back, you earn 50%, and TrustKeyper retains 40%.',
            ),
          ),
        ] else ...[
          if (RegExp(r'^\d{4}$').hasMatch(row['code']?.toString() ?? '')) ...[
            SelectableText(
              'Visit code   ${row['code']}',
              style: Theme.of(context).textTheme.headlineMedium,
            ),
            const Text(
              'Share this code with your property agent only after the visit.',
            ),
          ] else
            const Text(
              'Visit code unavailable. Tap Check status. Do not pay again.',
            ),
          button(
            'Cancel visit',
            () => change(
              'customerCancelled',
              amount == 0
                  ? 'Cancel this free visit?'
                  : 'You will get only ${Tk2Store.moneyPaise(amount ~/ 10)} back.',
            ),
          ),
          if (amount > 0)
            button(
              'Report missing agent',
              () => change(
                'reportBrokerAbsent',
                'Report after 15 minutes. A confirmed property agent absence qualifies for a full refund.',
              ),
            ),
        ],
      ],
      button('Check status', () => open(row['id'] as String)),
      button('Back to visits', () async {
        receipt = null;
        code.clear();
        if (listing == null && widget.listingId.isNotEmpty) {
          await load();
        } else {
          await history();
        }
        showTop();
      }),
    ];
  }

  Widget booking(LiveRow visit) {
    final ref = visit['visitId'] as String;
    final title = visit['title'] as String?;
    final review = visit['underReview'] == true;
    final label = review
        ? 'Under review'
        : broker
        ? 'Enter visit code'
        : 'View visit code';
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              title == null || title.isEmpty ? 'Booked visit' : title,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 4),
            Text('${date(visit['at'] as int)} · ₹${visit['fee']} · Booked'),
            const SizedBox(height: 10),
            button(label, () => open(ref), primary: !review),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final linked = listing != null;
    final price = listing?['fee'] as int? ?? 0;
    final url = linked ? visitLink(id).toString() : '';
    final booked = visits.where((v) => v['status'] == 'booked').toList();
    final existing = booked.any((v) => v['listingId'] == id);
    final past = visits.where((v) => v['status'] != 'booked');
    final items = <Widget>[
      Column(
        children: [
          if (busy) const LinearProgressIndicator(),
          if (notice != null)
            Text(notice!, style: Theme.of(context).textTheme.titleMedium),
        ],
      ),
      if (gateway == null) ...[
        const Text('Verify your phone to manage or book a visit.'),
        if (!sent)
          input('Phone with country code', phone)
        else
          input('Six-digit login code', pin, digits: true),
        button(
          sent ? 'Verify and continue' : 'Send code',
          signIn,
          primary: true,
        ),
        if (sent)
          button('Change number', () async {
            sent = false;
            pin.clear();
          }),
      ] else if (widget.bankOnly ||
          (broker && bank?['state'] != 'verified')) ...[
        if (widget.bankOnly && bank?['state'] != 'verified' && bankPush != null)
          Text(switch (pushStatus) {
            BankPushStatus.enabled =>
              'We’ll notify this phone when your payout bank is verified. You can close the app after submitting.',
            BankPushStatus.denied =>
              'To receive bank verification alerts, allow TrustKeyper notifications in your phone settings.',
            BankPushStatus.muted =>
              'Payment notifications are muted on this phone.',
            BankPushStatus.unavailable =>
              'Phone alerts are unavailable. You can still submit and check verification in Payments.',
            null => 'Setting up bank verification alerts…',
          }),
        bankCard(),
        if (widget.bankOnly &&
            widget.embedded &&
            !busy &&
            (BankStatus(bank ?? const {}).verified ||
                BankStatus(bank ?? const {}).waiting))
          FilledButton(
            onPressed: () => Navigator.of(context).maybePop(),
            child: const Text('Done'),
          ),
        if (!widget.embedded && widget.listingId.isEmpty)
          button('My bookings', () => switchRole(false)),
      ] else if (receipt != null)
        ...details(receipt!)
      else ...[
        if (widget.listingId.isEmpty && !widget.embedded)
          SegmentedButton<bool>(
            segments: const [
              ButtonSegment(value: true, label: Text('Agent')),
              ButtonSegment(value: false, label: Text('My bookings')),
            ],
            selected: {broker},
            onSelectionChanged: busy
                ? null
                : (values) => run(() => switchRole(values.single)),
          ),
        if (pending) ...[
          const Text(
            'An earlier checkout is still open. Check it before paying again.',
          ),
          button('Check earlier payment', recoverPayment, primary: true),
          button('Close unfinished checkout', () async {
            if (!await confirmClose(
              'Close unfinished checkout?',
              'Only close if no money was debited or is pending. A late payment will be refunded and will not generate a visit code.',
              'Close unpaid checkout',
            )) {
              return;
            }
            receipt = await gateway!.recover(abandon: true);
            pending = false;
            if (receipt == null) {
              notice = 'Checkout closed. Late captures are refunded in full.';
            }
          }),
        ],
        if (broker || booked.isNotEmpty) ...[
          Text('Booked visits', style: Theme.of(context).textTheme.titleLarge),
          if (broker && booked.isEmpty)
            const Text(
              'No upcoming visits. Open Properties to share an available home with a tenant. Once they book, refresh here to enter their visit code.',
            ),
          if (broker && linked && !existing && booked.isNotEmpty)
            const Text(
              'Waiting for a booking on this link. Refresh after the tenant books.',
            ),
          button('Refresh my visits', history),
          for (final v in booked) booking(v),
        ],
        if (broker) ...[
          if (!widget.embedded) bankCard(),
          if (saved.isNotEmpty)
            ExpansionTile(
              title: const Text('My active visit links'),
              children: [
                for (final row in saved)
                  ListTile(
                    title: Text(row['title'] as String),
                    subtitle: Text('₹${row['fee']}'),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: busy
                        ? null
                        : () => setState(() => selectListing(row)),
                  ),
              ],
            ),
          if (linked && !widget.historyOnly) ...[
            Text(title.text, style: Theme.of(context).textTheme.titleLarge),
            Text('Visit fee · ₹${fee.text}'),
            SelectableText(url),
            button('Copy tenant link', () async {
              await Clipboard.setData(ClipboardData(text: url));
              notice = 'Link copied.';
            }),
            button('Close this listing', closeListing),
          ],
        ] else if (previousSite && !pending) ...[
          button('Continue on trustkeyper.com', openCurrentSite, primary: true),
        ] else if (linked && existing && !anotherBooking) ...[
          if (!pending)
            button('Book another visit', () async {
              anotherBooking = true;
              time = null;
            }),
        ] else if (linked) ...[
          Text(title.text, style: Theme.of(context).textTheme.headlineSmall),
          input('Your name', name),
          const Text(
            'Book at least one hour ahead, between 7 am and 11 pm India time.',
          ),
          button(
            time == null
                ? 'Choose a day and time'
                : date(time!.millisecondsSinceEpoch),
            pick,
          ),
          if (price > 0)
            Text(
              'Real payment. If you cancel or miss the visit, you get ${Tk2Store.moneyPaise(price * 10)} back. The property agent earns 50% and TrustKeyper retains 40%. An agent cancellation returns the full fee.',
            ),
          if (!pending)
            button(
              price == 0 ? 'Book free visit' : 'Pay ₹$price and book',
              book,
              primary: true,
            ),
        ],
        if (!broker && booked.isEmpty) button('Refresh my visits', history),
        if (past.isNotEmpty) ...[
          const Divider(),
          Text('Other visits', style: Theme.of(context).textTheme.titleMedium),
        ],
        for (final v in past)
          ListTile(
            title: Text(date(v['at'] as int)),
            subtitle: Text(
              [
                if ((v['title'] ?? '') != '') v['title'],
                v['status'],
                '₹${v['fee']}',
              ].join(' · '),
            ),
            trailing: const Icon(Icons.chevron_right),
            onTap: busy ? null : () => run(() => open(v['visitId'] as String)),
          ),
      ],
    ];
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.bankOnly ? 'Get paid' : 'TrustKeyper · Visits'),
        actions: [
          if (gateway != null && !widget.embedded)
            IconButton(
              tooltip: 'Sign out',
              icon: const Icon(Icons.logout),
              onPressed: busy
                  ? null
                  : () => run(() async {
                      await LiveVisitGateway.auth.signOut();
                      gateway = null;
                      bank = null;
                      listing = null;
                      receipt = null;
                      visits = [];
                      saved = [];
                      sent = pending = anotherBooking = false;
                      pin.clear();
                      phone.text = '+91';
                      title.clear();
                      fee.clear();
                      code.clear();
                      name.clear();
                      time = null;
                      broker = widget.listingId.isEmpty;
                      id = broker ? LiveVisitGateway.newId() : widget.listingId;
                    }),
            ),
        ],
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 560),
            child: ListView.separated(
              controller: scroll,
              padding: const EdgeInsets.all(22),
              itemCount: items.length,
              separatorBuilder: (_, _) => const SizedBox(height: 14),
              itemBuilder: (_, i) => items[i],
            ),
          ),
        ),
      ),
    );
  }
}
