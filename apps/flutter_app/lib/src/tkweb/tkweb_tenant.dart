import 'dart:async';

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/data/private_documents.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import '../features/broker/presentation/private_documents_screen.dart';
import '../features/document_requests/data/document_request_repository.dart';
import '../features/document_requests/presentation/recipient_document_layout.dart';
import '../tk2/tk2_cloud.dart';
import '../tk2/tk2_customer.dart';
import '../tk2/tk2_deal.dart';
import '../tk2/tk2_designs.dart';
import '../tk2/tk2_store.dart';
import '../tk2/tk2_widgets.dart';
import 'tenant_visits.dart';
import 'tkweb_auth.dart';
import 'tkweb_deal.dart';
import 'tkweb_gate_pass.dart';
import 'tkweb_session.dart';

/// Tenant steps on the web's own screens, in order (index = step number in
/// the session). After the token the deal page takes over ([TkwDeal]); it
/// comes back here for documents and details.
const tkwTenantSteps = ['visit', 'block', 'docs', 'details'];

/// Token for old links that don't carry the broker's amount.
const tkwToken = 15000;

Route<void> _route(Widget page, [String? name]) => MaterialPageRoute<void>(
  builder: (_) => page,
  settings: RouteSettings(name: name),
);

bool get _tenantSignedIn => TkwSession.instance.signedIn && Tk2Cloud.hasPhoneSession;

class MyVisitsAction extends StatelessWidget {
  const MyVisitsAction({super.key});

  @override
  Widget build(BuildContext context) => TextButton.icon(
    icon: const Icon(Icons.event_available_outlined, size: 19),
    label: const Text('My visits'),
    onPressed: () => Navigator.of(context).push(_route(const MyVisitsPage(), 'my-visits')),
  );
}

class MyVisitsPage extends StatelessWidget {
  const MyVisitsPage({super.key});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: TkwSession.instance,
    builder: (context, _) {
      if (!_tenantSignedIn) {
        return TkwSignUp(
          allowEmail: false,
          subtitle: 'Use the same phone number you booked with to see your visits.',
          onDone: () => Navigator.of(context).popUntil((r) => r.isFirst || r.settings.name == 'my-visits'),
        );
      }
      final sync = Tk2Store.instance.sync!;
      return Scaffold(
        appBar: AppBar(
          title: const Text('My visits'),
          actions: [IconButton(tooltip: 'Refresh visits', onPressed: sync.startTenant, icon: const Icon(Icons.refresh))],
        ),
        body: ValueListenableBuilder(
          valueListenable: sync.tenantVisits,
          builder: (context, state, _) => !state.hasData
              ? _visitLoading(state.hasError)
              : TenantVisitList(
                  visits: tenantHistory(state.data!, Tk2Cloud.uid),
                  onOpen: (v) => _openReceipt(context, v),
                ),
        ),
      );
    },
  );
}

Widget _visitLoading(bool failed) => Center(
  child: Padding(
    padding: const EdgeInsets.all(24),
    child: Column(mainAxisSize: MainAxisSize.min, children: [
      if (!failed) const CircularProgressIndicator(),
      const SizedBox(height: 12),
      Text(failed ? 'Could not check your bookings. Try again before paying.' : 'Checking your visits…', textAlign: TextAlign.center),
      if (failed) TextButton(onPressed: Tk2Store.instance.sync!.startTenant, child: const Text('Try again')),
    ]),
  ),
);

void _openReceipt(BuildContext context, Tk2Visit visit) {
  if (!_tenantSignedIn || visit.customerUid != Tk2Cloud.uid) return;
  Navigator.of(context).push(_route(TkwStep(listingId: visit.listingId, index: 0, receipt: visit)));
}

/// The property link: the same customer page the broker previews in the app.
class TkwProperty extends StatelessWidget {
  const TkwProperty({required this.listingId, super.key});
  final String listingId;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([TkwSession.instance, Tk2Store.instance.sync?.tenantVisits, Tk2Store.instance]),
    builder: (context, _) {
      final trip = TkwSession.instance.trips[listingId];
      final step = Tk2Cloud.on || TkwSession.instance.bookAgain(listingId) ? null : trip?['step'] as int?;
      final state = Tk2Store.instance.sync?.tenantVisits.value;
      final mine = tenantHistory(state?.data ?? const [], _tenantSignedIn ? Tk2Cloud.uid : null);
      final active = activeBooking(mine, listingId);
      final checking = _tenantSignedIn && state?.hasData != true;
      final current = Tk2Store.instance.dealFor(listingId);
      final deal = !Tk2Cloud.on || current != null && TkwSession.instance.signedIn && TkwSession.instance.roleIn(current) == DealRole.tenant ? current : null;
      return Tk2CustomerPage(
        store: Tk2Store.instance,
        id: listingId,
        preview: false,
        visitsAction: Tk2Cloud.on ? const MyVisitsAction() : null,
        bookLabel: active != null ? 'View booked visit' : checking ? 'Check my visits' : deal != null ? 'See your move-in' : (step == null ? null : 'See your visit'),
        onBook: () => active != null
            ? _openReceipt(context, active)
            : checking
            ? Navigator.of(context).push(_route(const MyVisitsPage(), 'my-visits'))
            : deal != null
            ? Navigator.of(context).push(_route(TkwDeal(dealId: deal.id, role: DealRole.tenant), 'deal'))
            : step == null
            ? tkwStartBooking(context, listingId)
            : Navigator.of(context).push(_route(TkwStep(listingId: listingId, index: step.clamp(0, 1)))),
      );
    },
  );
}

/// Day and time → (sign up) → pay.
void tkwStartBooking(BuildContext context, String listingId) {
  final nav = Navigator.of(context);
  nav.push(
    _route(
      Tk2BookVisit(
        store: Tk2Store.instance,
        id: listingId,
        onPicked: (at) {
          if (TkwSession.instance.signedIn && (!Tk2Cloud.on || Tk2Cloud.hasPhoneSession)) {
            nav.push(_route(TkwPay(listingId: listingId, at: at)));
            return;
          }
          nav.push(
            _route(
              TkwSignUp(
                allowEmail: false,
                subtitle: 'Your name and phone, so the property agent can call you about the visit.',
                onDone: () {
                  // Back from paying goes to the time screen, not to the code.
                  nav.popUntil((r) => r.settings.name == 'book');
                  nav.push(_route(TkwPay(listingId: listingId, at: at)));
                },
              ),
            ),
          );
        },
      ),
      'book',
    ),
  );
}

/// Pay the visit fee (test payment) and book.
class TkwPay extends StatefulWidget {
  const TkwPay({required this.listingId, required this.at, super.key});
  final String listingId;
  final DateTime at;

  @override
  State<TkwPay> createState() => _TkwPayState();
}

class _TkwPayState extends State<TkwPay> {
  bool paying = false;
  String? error;

  Future<void> _pay({bool recover = false}) async {
    if (paying) return;
    if (Tk2Cloud.on && !recover) {
      final rows = Tk2Store.instance.sync?.tenantVisits.value.data;
      if (!_tenantSignedIn || rows == null) {
        setState(() {});
        return;
      }
      final existing = activeBooking(tenantHistory(rows, Tk2Cloud.uid), widget.listingId);
      if (existing != null) {
        _openReceipt(context, existing);
        return;
      }
    }
    setState(() {
      paying = true;
      error = null;
    });
    final s = TkwSession.instance;
    final Tk2Visit visit;
    try {
      visit = recover
          ? await Tk2Store.instance.recoverVisitPayment(widget.listingId)
          : await Tk2Store.instance.bookVisit(listingId: widget.listingId, name: s.name, phone: s.contact, at: widget.at);
    } catch (failure) {
      if (!mounted) return;
      setState(() {
        paying = false;
        error = failure is DocumentFailure ? failure.message : 'The booking is not confirmed. Check payment status before paying again.';
      });
      return;
    }
    s.trips[widget.listingId] = {'step': 0, 'visitId': visit.id, 'bookedAt': DateTime.now().millisecondsSinceEpoch, if (s.openedLink > 0) 'link': s.openedLink};
    try {
      await s.save();
      await Tk2Store.instance.acknowledgeVisitPayment(widget.listingId, visit.id);
    } catch (_) {
      if (mounted) {
        setState(() {
          paying = false;
          error = 'Your booking exists, but could not be saved on this device. Check payment status to reopen it.';
        });
      }
      return;
    }
    if (!mounted) return;
    final nav = Navigator.of(context);
    nav.popUntil((r) => r.isFirst);
    nav.push(_route(TkwStep(listingId: widget.listingId, index: 0)));
  }

  @override
  Widget build(BuildContext context) {
    if (Tk2Cloud.on && !paying) {
      return ValueListenableBuilder(
        valueListenable: Tk2Store.instance.sync!.tenantVisits,
        builder: (context, state, _) {
          if (!_tenantSignedIn) return const MyVisitsPage();
          if (!state.hasData) return Scaffold(appBar: AppBar(), body: _visitLoading(state.hasError));
          final active = activeBooking(tenantHistory(state.data!, Tk2Cloud.uid), widget.listingId);
          if (active != null) {
            return OnbPage(
              title: 'Visit already booked',
              onBack: () => Navigator.of(context).maybePop(),
              footer: [
                PrimaryButton(label: 'View booked visit', onPressed: () => _openReceipt(context, active)),
              ],
              children: [
                const OnbBanner('You already have a visit for this property. No new booking or payment is needed.',
                    kind: 'info', icon: Icons.event_available_outlined),
                const MyVisitsAction(),
              ],
            );
          }
          return _checkout(context);
        },
      );
    }
    return _checkout(context);
  }

  Widget _checkout(BuildContext context) {
    final l = Tk2Store.instance.listing(widget.listingId)!;
    return OnbPage(
      title: 'Pay and book',
      subtitle: l.publicTitle,
      onBack: () => Navigator.of(context).maybePop(),
      footer: [
        PrimaryButton(
          label: l.visitFee == 0 ? 'Book free visit' : 'Pay ${Tk2Store.money(l.visitFee)}${Tk2Cloud.on && !Tk2Cloud.live ? ' · test' : ''}',
          icon: Icons.lock_outline,
          iconBeforeLabel: true,
          loading: paying,
          onPressed: paying ? null : () => _pay(),
        ),
        if (Tk2Cloud.on) TextButton.icon(
          onPressed: paying ? null : () => _pay(recover: true),
          icon: const Icon(Icons.refresh),
          label: const Text('Check payment status'),
        ),
        if (Tk2Cloud.on && error != null) TextButton(
          onPressed: paying ? null : () async {
            setState(() => paying = true);
            try {
              await Tk2Store.instance.abandonVisitPayment(widget.listingId);
              if (mounted) setState(() => error = 'Pending checkout cancelled. Any late capture will be refunded in full. You can choose another visit time.');
            } catch (failure) {
              if (mounted) setState(() => error = failure is DocumentFailure ? failure.message : 'Could not cancel checkout. Check payment status.');
            } finally {
              if (mounted) setState(() => paying = false);
            }
          },
          child: const Text('Cancel pending checkout'),
        ),
      ],
      children: [
        if (Tk2Cloud.on && !paying) const Align(alignment: Alignment.centerRight, child: MyVisitsAction()),
        if (Tk2Cloud.on && !Tk2Cloud.live && l.visitFee == 1)
          const OnbBanner('₹1 Test booking. No real money moves. The property agent share is too small for a Route transfer.', kind: 'wait', icon: Icons.info_outline),
        if (l.visitFee > 0) ...[
          const SizedBox(height: 10),
          OnbBanner('If you cancel at any time or miss the visit, you get only ${Tk2Store.moneyPaise(l.visitFee * 10)} (10%) back. The property agent gets ${Tk2Store.moneyPaise(l.visitFee * 50)} (50%) and TrustKeyper keeps ${Tk2Store.moneyPaise(l.visitFee * 40)} (40%).', kind: 'wait', icon: Icons.info_outline),
          const SizedBox(height: 12),
        ],
        // When · where · fee, each with its icon.
        OnbCard(
          child: Column(
            children: [
              _fact(Icons.event_outlined, 'When', '${tk2Day(widget.at)}, ${tk2Time(widget.at)}'),
              const Divider(height: 1, color: AppColors.border),
              _fact(
                Icons.location_on_outlined,
                'Where',
                tk2PublicAddress(l),
                action: TextButton.icon(
                  onPressed: () => launchUrl(
                    Uri.https('www.google.com', '/maps/search/', {'api': '1', 'query': tk2PublicAddress(l)}),
                    mode: LaunchMode.externalApplication,
                  ),
                  style: TextButton.styleFrom(padding: EdgeInsets.zero, minimumSize: const Size(0, 32), tapTargetSize: MaterialTapTargetSize.shrinkWrap),
                  icon: const Icon(Icons.map_outlined, size: 18),
                  label: const Text('Open in Google Maps'),
                ),
              ),
              const Divider(height: 1, color: AppColors.border),
              _fact(Icons.confirmation_number_outlined, 'Visit fee', l.visitFee == 0 ? 'Free' : Tk2Store.money(l.visitFee)),
            ],
          ),
        ),
        const SizedBox(height: 22),
        const Text('Good to know', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading)),
        const SizedBox(height: 6),
        if (l.visitFee > 0) ...[
          _rule(Icons.verified_user_outlined, Tk2Cloud.live ? 'Pay with Razorpay. Your booking is confirmed after payment is captured.' : Tk2Cloud.on ? 'Secure Razorpay test checkout. Your visit is booked only after the server confirms capture.' : 'Your payment is safe with us.'),
          _rule(Icons.replay, 'If the property agent cancels, the full visit fee is requested back. A refund is complete only when the provider confirms it.'),
          _rule(Icons.lock_outline, 'Share your code only after the visit. Once confirmed, the visit cannot be cancelled.'),
        ],
        _rule(Icons.directions_walk, 'Wait 15 minutes before reporting a missing property agent. A confirmed agent no-show gives you a full refund.'),
        const SizedBox(height: 12),
        if (!Tk2Cloud.live) OnbBanner(Tk2Cloud.on ? 'RAZORPAY TEST MODE · Use test payment details. No real money or property agent payout moves.' : 'Demo build: test payment. No money moves.', kind: 'wait', icon: Icons.science_outlined),
        if (error != null) OnbBanner(error!, kind: 'need', icon: Icons.error_outline),
      ],
    );
  }
}

/// One line of the booking summary: icon, small label, the value.
Widget _fact(IconData icon, String label, String value, {Widget? action}) => Padding(
  padding: const EdgeInsets.symmetric(vertical: 12),
  child: Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      _Badge(icon),
      const SizedBox(width: 14),
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: const TextStyle(fontSize: 13.5, color: AppColors.muted)),
            const SizedBox(height: 2),
            Text(value, style: const TextStyle(fontSize: 16.5, height: 22 / 16.5, fontWeight: FontWeight.w600, color: AppColors.heading)),
            ?action,
          ],
        ),
      ),
    ],
  ),
);

Widget _rule(IconData icon, String text) => Padding(
  padding: const EdgeInsets.symmetric(vertical: 7),
  child: Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Icon(icon, size: 20, color: AppColors.primaryDark),
      const SizedBox(width: 12),
      Expanded(
        child: Text(
          text,
          style: const TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.body),
        ),
      ),
    ],
  ),
);

/// One step of the tenant journey after booking. Back goes one step back and
/// shows that step as done.
class TkwStep extends StatefulWidget {
  const TkwStep({required this.listingId, required this.index, this.receipt, super.key});
  final Tk2Visit? receipt;
  final String listingId;
  final int index;

  @override
  State<TkwStep> createState() => _TkwStepState();
}

class _TkwStepState extends State<TkwStep> {
  final s = TkwSession.instance;
  late final Map<String, dynamic> trip = widget.receipt == null
      ? s.trip(widget.listingId)
      : {'visitId': widget.receipt!.id, 'step': 0};
  ({Tk2Listing listing, String name, String phone})? _property;
  late final email = TextEditingController(text: trip['email'] as String? ?? '');
  late final address = TextEditingController(text: trip['address'] as String? ?? '');
  late final work = TextEditingController(text: trip['work'] as String? ?? '');
  late final people = TextEditingController(text: trip['people'] as String? ?? '');
  final sign = TextEditingController();
  final Set<String> bad = {};
  bool busy = false;

  String get key => tkwTenantSteps[widget.index];
  bool get done => (trip['step'] as int? ?? 0) > widget.index;
  Tk2Listing get l => Tk2Store.instance.listing(widget.listingId)!;

  @override
  void initState() {
    super.initState();
    if (key == 'visit') Tk2Store.instance.addListener(_visitUpdated);
    if (widget.receipt != null) unawaited(_loadProperty());
  }

  Future<void> _loadProperty() async {
    try {
      final result = await Tk2Store.instance.sync?.visitProperty(widget.listingId);
      if (mounted) setState(() => _property = result);
    } catch (_) {
      // A removed listing must not hide the tenant's receipt or refund.
    }
  }

  void _visitUpdated() => setState(() {});

  @override
  void dispose() {
    if (key == 'visit') Tk2Store.instance.removeListener(_visitUpdated);
    for (final c in [email, address, work, people, sign]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _complete() async {
    if (done && key == 'visit') return _goNext();
    // After the visit: ask if they liked it before blocking.
    if (key == 'visit') {
      if (Tk2Cloud.on) return;
      await Navigator.of(context).push(_route(TkwLiked(listingId: widget.listingId, index: widget.index)));
      if (mounted) setState(() {});
      return;
    }
    final nav = Navigator.of(context);
    final store = Tk2Store.instance;
    if (key == 'details') {
      bad
        ..clear()
        ..addAll({if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]{2,}$').hasMatch(email.text.trim())) 'email', if (address.text.trim().length < 8) 'address'});
      if (bad.isNotEmpty) return setState(() {});
      final details = {'email': email.text.trim(), 'address': address.text.trim(), 'work': work.text.trim(), 'people': people.text.trim()};
      trip.addAll(details);
      await s.save();
      // Documents and details go to the deal; the broker checks them next.
      final deal = store.dealFor(widget.listingId);
      if (deal != null) {
        deal.t.addAll({'docsAt': DateTime.now().millisecondsSinceEpoch, 'docs': trip['docs'] is Map ? trip['docs'] : const {'Documents': 'Received'}, 'details': details});
        await store.saveDeal(deal, DealRole.tenant);
      }
      nav.popUntil((r) => r.settings.name == 'deal' || r.isFirst);
      return;
    }
    // Block: pay the token (test payment), then the deal page takes over.
    if (Tk2Cloud.on) return;
    setState(() => busy = true);
    await Future<void>.delayed(const Duration(milliseconds: 900));
    trip['step'] = widget.index + 1;
    await s.save();
    final deal = await store.startDeal(l, tenantName: s.name, tenantPhone: s.contact, paid: true, tenantUid: Tk2Cloud.uid ?? '');
    if (deal.t['tokenPaid'] != true) {
      deal.t.addAll({'tokenPaid': true, 'tokenAt': DateTime.now().millisecondsSinceEpoch});
      await store.saveDeal(deal, DealRole.tenant);
    }
    s.roles[deal.id] = 'tenant';
    await s.save();
    if (!mounted) return;
    nav.popUntil((r) => r.isFirst);
    nav.push(_route(TkwDeal(dealId: deal.id, role: DealRole.tenant), 'deal'));
  }

  void _goNext() => Navigator.of(context).push(_route(TkwStep(listingId: widget.listingId, index: widget.index + 1)));

  Future<void> _cancelVisit() async {
    final booking = _visit;
    if (busy || booking == null || booking.underReview || !booking.upcoming) return;
    final inTime = booking.inRefundWindow(DateTime.now());
    final sure = await onbConfirm(
      context,
      title: 'Cancel this visit?',
      message: booking.fee == 0 ? 'This booking is free.' : booking.grossPolicy
          ? 'You get only ${Tk2Store.moneyPaise(booking.earlyRefundPaise)} (10%) back. The property agent gets ${Tk2Store.moneyPaise(booking.fee * 50)} (50%) and TrustKeyper keeps ${Tk2Store.moneyPaise(booking.fee * 40)} (40%). This cannot be undone. If the agent did not arrive, report it instead.'
          : inTime ? 'Expected refund is ${Tk2Store.moneyPaise(booking.earlyRefundPaise)} under your original booking terms. The server confirms the final amount.'
          : 'The refund window has closed. Cancelling now gives you no refund.',
      yes: 'Cancel visit',
      no: 'Keep visit',
      danger: true,
    );
    if (!sure || !mounted) return;
    final visitId = trip['visitId'] as String?;
    if (busy || visitId != booking.id || _visit?.upcoming != true) return;
    setState(() => busy = true);
    try {
      if (!await Tk2Store.instance.customerCancel(booking.id)) return;
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Check the latest booking and refund status before trying again.')));
      return;
    } finally {
      if (mounted) setState(() => busy = false);
    }
    // A server snapshot can arrive after the callable completes. Avoid displaying
    // a stale booking as a confirmed cancellation while waiting for that snapshot.
    if (!Tk2Cloud.on) trip['cancelled'] = true;
    if (!Tk2Cloud.on) trip['refundPaise'] = inTime ? booking.earlyRefundPaise : 0;
    if (widget.receipt == null) await s.save();
    if (mounted) setState(() {});
  }

  Future<void> _reportMissingBroker(Tk2Visit visit) async {
    if (DateTime.now().millisecondsSinceEpoch < visit.at + const Duration(minutes: 15).inMilliseconds) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Wait until 15 minutes after the scheduled start to report a no-show.')));
      return;
    }
    final confirmed = await onbConfirm(context, title: 'Agent did not arrive?',
      message: 'Only report this if you waited 15 minutes. Support will review the visit before issuing a full refund.',
      yes: 'Report no-show', no: 'Go back');
    if (!confirmed || !mounted || busy || _visit?.upcoming != true) return;
    setState(() => busy = true);
    try {
      await Tk2Store.instance.closeVisit(visit.id, 'reportBrokerAbsent');
      if (mounted) setState(() {});
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('Report unavailable. Wait 15 minutes after the start time and check your booking.')));
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Uri _calendar(DateTime at) {
    String f(DateTime d) => '${d.toUtc().toIso8601String().replaceAll(RegExp(r'[-:]'), '').split('.').first}Z';
    return Uri.https('calendar.google.com', '/calendar/render', {
      'action': 'TEMPLATE',
      'text': 'House visit · $_heading',
      'dates': '${f(at)}/${f(at.add(const Duration(hours: 1)))}',
      'details': 'Booked on TrustKeyper. Open My visits for your visit code.',
      'location': _listing?.area ?? '',
    });
  }

  Tk2Listing? get _listing => widget.receipt == null ? l : _property?.listing;
  String get _heading => _listing?.publicTitle ?? visitHeading(widget.receipt!);
  Tk2Visit? get _visit => Tk2Store.instance.visits.where((v) =>
      v.id == trip['visitId'] && v.listingId == widget.listingId &&
      (widget.receipt == null || v.customerUid == Tk2Cloud.uid && _tenantSignedIn)).firstOrNull;

  @override
  Widget build(BuildContext context) {
    if (widget.receipt != null && _visit == null) {
      return Scaffold(appBar: AppBar(title: const Text('My visits')),
        body: const Center(child: Text('Reopen My visits to check this booking.')));
    }
    if (key == 'docs') {
      return TkwTenantDocs(
        listing: l,
        trip: trip,
        onExit: () => Navigator.of(context).maybePop(),
        onSent: () async {
          await s.save();
          if (mounted) _goNext();
        },
      );
    }
    final (title, action, children) = switch (key) {
      'visit' => _visitStep(),
      'block' => ('Block this house', 'Pay ${Tk2Store.money(l.tokenOr(tkwToken))} and block', _blockStep()),
      _ => ('Your details for rental agreement', 'Send my details', _detailsStep()),
    };
    return OnbPage(
      title: title,
      step: key == 'details' ? 'Step 2 of 2' : null,
      subtitle: _heading,
      onBack: () => Navigator.of(context).maybePop(),
      footer: [
        if (action.isNotEmpty) PrimaryButton(label: done && key == 'visit' ? 'Continue' : action, icon: Icons.chevron_right, loading: busy, onPressed: busy || (Tk2Cloud.on && key == 'block') ? null : _complete),
      ],
      children: [
        if (Tk2Cloud.on && key == 'visit' && widget.receipt == null)
          const Align(alignment: Alignment.centerRight, child: MyVisitsAction()),
        ...children,
      ],
    );
  }

  (String, String, List<Widget>) _visitStep() {
    final v = _visit;
    if (v == null && Tk2Cloud.on && trip['cancelled'] != true) {
      return ('Your visit', '', [const OnbBanner('Loading your booking…', kind: 'info', icon: Icons.event_outlined)]);
    }
    if (trip['cancelled'] == true || v == null || (!v.upcoming && v.status != VisitStatus.done)) {
      final refund = v?.customerRefundPaise ?? trip['refundPaise'] as int? ?? ((trip['refund'] as int? ?? 0) * 100);
      return (
        'Visit cancelled',
        '',
        [
          OnbCentered(
            icon: Icons.event_busy_outlined,
            title: 'Visit cancelled',
            message: Tk2Cloud.on ? (v?.paymentMode == 'test' || v?.paymentMode == 'live'
                ? '${v!.status == VisitStatus.noShow ? 'The property agent marked you absent.' : v.automaticRefund ? 'Checkout closed before the booking could be confirmed.' : v.status == VisitStatus.cancelled ? 'The property agent cancelled or was confirmed absent.' : 'You cancelled this visit.'} ${switch (v.refundStatus) {
                  'pending' => v.pendingRefundMessage,
                  'failed' => 'The ${Tk2Store.moneyPaise(v.refundAmountPaise)} refund failed. Contact support.',
                  'processed' => 'Refund processed · ${Tk2Store.moneyPaise(v.refundAmountPaise)}.',
                  _ => 'No refund recorded.',
                }}${v.paymentMode == 'test' ? ' Test only. No real money moves.' : ''}'
                : 'This booking has ended.') : refund > 0
                ? '${Tk2Store.moneyPaise(refund)} is refunded in this demo.'
                : 'No refund is due for this visit.',
          ),
          const SizedBox(height: 24),
          if (Tk2Cloud.on && v?.refundStatus == 'pending') OnbSecondaryButton(
            label: 'Check refund status',
            onPressed: () async {
              try {
                await Tk2Store.instance.closeVisit(v!.id, v.status);
                if (mounted) setState(() {});
              } catch (_) {
                if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Refund is not confirmed yet. Check again later.')));
              }
            },
          ),
          if (widget.receipt == null) OnbSecondaryButton(
            label: 'Book another time',
            onPressed: () async {
              final nav = Navigator.of(context);
              s.trips.remove(widget.listingId);
              await s.save();
              nav.popUntil((r) => r.isFirst);
            },
          ),
        ],
      );
    }
    final at = DateTime.fromMillisecondsSinceEpoch(v.at);
    final store = Tk2Store.instance;
    final listing = _listing;
    final address = listing == null ? '' : tk2PublicAddress(listing);
    final brokerName = widget.receipt == null ? store.brokerName : _property?.name ?? '';
    final brokerPhone = widget.receipt == null ? store.brokerPhone : _property?.phone ?? '';
    return (
      'Your visit',
      Tk2Cloud.on ? '' : 'I visited the place',
      [
        // 1. Status
        Center(child: OnbPill(v.status == VisitStatus.done || done ? 'Visit done' : 'Visit booked', 'ok', icon: Icons.check_circle_outline)),
        const SizedBox(height: 14),
        // 2. When
        _block(
          'When',
          Row(
            children: [
              const _Badge(Icons.event_outlined),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Full date first ("Tue 3 Nov"), then time and "Tomorrow" when it helps.
                    Text(
                      tk2Day(at, now: DateTime(2000)),
                      style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.heading),
                    ),
                    Text(
                      [tk2Time(at), if (tk2Day(at) != tk2Day(at, now: DateTime(2000))) tk2Day(at)].join(' · '),
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: AppColors.primaryDark),
                    ),
                  ],
                ),
              ),
            ],
          ),
          action: !v.upcoming ? null : ('Add to Google Calendar', Icons.calendar_month_outlined, () => launchUrl(_calendar(at), mode: LaunchMode.externalApplication)),
        ),
        if (Tk2Cloud.isPrivateFile(v.gatePass) && v.gatePass.startsWith('tk2/visits/${v.id}/'))
          OnbRow(
            icon: Icons.badge_outlined,
            title: 'Gate pass',
            subtitle: 'View or save',
            onTap: () => Navigator.of(context).push(_route(TkwGatePass(path: v.gatePass))),
          ),
        // 3. Where
        if (address.isNotEmpty) _block(
          'Where',
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const _Badge(Icons.location_on_outlined),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      address,
                      style: const TextStyle(fontSize: 17, height: 23 / 17, fontWeight: FontWeight.w600, color: AppColors.heading),
                    ),
                    const SizedBox(height: 4),
                    const Text('The property agent meets you at the gate.', style: TextStyle(fontSize: 13.5, color: AppColors.muted)),
                  ],
                ),
              ),
            ],
          ),
          action: (
            'Open in Google Maps',
            Icons.map_outlined,
            () => launchUrl(Uri.https('www.google.com', '/maps/search/', {'api': '1', 'query': address}), mode: LaunchMode.externalApplication),
          ),
        ),
        // 4. Who
        if (brokerName.isNotEmpty || brokerPhone.isNotEmpty) _block(
          'Your agent',
          Row(
            children: [
              CircleAvatar(
                radius: 22,
                backgroundColor: AppColors.primarySoft,
                child: Text(
                  tk2Initials(brokerName.isEmpty ? 'Agent' : brokerName),
                  style: const TextStyle(fontWeight: FontWeight.w700, color: AppColors.primaryDark),
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      brokerName.isEmpty ? 'Your agent' : brokerName,
                      style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading),
                    ),
                    Text(brokerPhone.isEmpty ? 'Shows you the house' : brokerPhone, style: const TextStyle(fontSize: 15, color: AppColors.muted)),
                  ],
                ),
              ),
            ],
          ),
          action: brokerPhone.isEmpty
              ? null
              : (
                  'Call ${brokerName.isEmpty ? 'agent' : brokerName.split(' ').first}',
                  Icons.call_outlined,
                  () => launchUrl(Uri.parse('tel:${brokerPhone.replaceAll(RegExp(r'[^0-9+]'), '')}')),
                ),
        ),
        // Show the code only while confirmation is available.
        if (!done && v.upcoming && !v.underReview) Container(
          padding: const EdgeInsets.symmetric(vertical: 18, horizontal: 16),
          decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(20)),
          child: Column(
            children: [
              const Text('Your visit code', style: TextStyle(fontSize: 15, color: AppColors.primaryDark)),
              const SizedBox(height: 4),
              Text(
                v.code.isEmpty ? 'Code unavailable' : v.code.split('').join(' '),
                style: TextStyle(fontSize: v.code.isEmpty ? 16 : 34, fontWeight: FontWeight.w800, letterSpacing: v.code.isEmpty ? 0 : 4, color: AppColors.primaryDark),
              ),
              const SizedBox(height: 4),
              if (v.code.isEmpty && Tk2Cloud.on)
                TextButton(onPressed: Tk2Store.instance.sync?.startTenant, child: const Text('Refresh visit code'))
              else const Text(
                'Tell this to the property agent after you see the house.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 14, color: AppColors.primaryDark),
              ),
            ],
          ),
        ),
        const SizedBox(height: 18),
        // Booked from an earlier link to the same home and still to come.
        for (final other in store.visits)
          if (!Tk2Cloud.on && other.listingId == widget.listingId && other.id != v.id && other.upcoming && other.at > DateTime.now().millisecondsSinceEpoch)
            OnbRow(
              key: ValueKey('other-visit-${other.id}'),
              icon: Icons.event_outlined,
              title: 'Also booked: ${tk2Day(DateTime.fromMillisecondsSinceEpoch(other.at))}, ${tk2Time(DateTime.fromMillisecondsSinceEpoch(other.at))}',
              subtitle: other.code.isEmpty ? null : 'Visit code ${other.code}',
              chevron: false,
            ),
        if (Tk2Cloud.on)
          OnbBanner(v.fee == 0 ? 'Free visit' : 'Visit fee · ${Tk2Store.money(v.fee)}', kind: 'info', icon: Icons.receipt_long_outlined),
        if (v.upcoming) ...[
          // 6. Good to know
          const Text(
            'Good to know',
            style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading),
          ),
          const SizedBox(height: 4),
          if (!Tk2Cloud.on) _rule(Icons.phone_in_talk_outlined, 'We call you and the property agent 1 hour before the visit.'),
          _rule(Icons.badge_outlined, Tk2Cloud.on ? 'If the property agent adds a gate pass, it appears here.' : 'Gated society? The property agent sends your gate pass on WhatsApp before the visit.'),
          _rule(Icons.directions_walk, 'Please be on time. We wait 15 minutes.'),
        ],
        if (!done && v.upcoming) ...[
          const SizedBox(height: 8),
          if (v.underReview)
            const OnbBanner('Your property agent no-show report is under review. A confirmed absence receives a full refund.', kind: 'wait', icon: Icons.schedule)
          else if (v.brokerAbsence == 'rejected')
            const OnbBanner('Support closed your report without a refund. Your visit remains booked.', kind: 'wait', icon: Icons.info_outline)
          else if (v.grossPolicy && v.paymentMode == 'test' && v.brokerAbsence.isEmpty)
            TextButton(onPressed: busy ? null : () => _reportMissingBroker(v), child: const Text('Report agent no-show')),
          if (!v.underReview)
          Align(
            alignment: Alignment.centerRight,
            child: OutlinedButton(
              onPressed: busy ? null : _cancelVisit,
              style: OutlinedButton.styleFrom(
                foregroundColor: AppColors.error,
                side: const BorderSide(color: AppColors.border),
                shape: const StadiumBorder(),
                minimumSize: const Size(0, 34),
                padding: const EdgeInsets.symmetric(horizontal: 14),
                visualDensity: VisualDensity.compact,
                textStyle: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
              ),
              child: const Text('Cancel visit'),
            ),
          ),
          const SizedBox(height: 10),
          if (!Tk2Cloud.on) const OnbBanner('Demo build: after the visit the property agent types your code. Tap below to move ahead.', kind: 'wait', icon: Icons.science_outlined),
        ],
      ],
    );
  }

  /// A titled white card with an optional action row at the bottom.
  Widget _block(String label, Widget body, {(String, IconData, VoidCallback)? action}) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: Container(
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label.toUpperCase(),
                  style: const TextStyle(fontSize: 12.5, letterSpacing: 0.8, fontWeight: FontWeight.w600, color: AppColors.muted),
                ),
                const SizedBox(height: 10),
                body,
              ],
            ),
          ),
          if (action != null) ...[
            const Divider(height: 1, color: AppColors.border),
            InkWell(
              onTap: action.$3,
              borderRadius: const BorderRadius.vertical(bottom: Radius.circular(20)),
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 13),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(action.$2, size: 20, color: AppColors.primaryDark),
                    const SizedBox(width: 8),
                    Flexible(child: Text(
                      action.$1,
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w600, color: AppColors.primaryDark),
                    )),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    ),
  );

  List<Widget> _blockStep() => [
    const Text(
      'Pay a token amount and the house is kept for you. No one else can take it.',
      style: TextStyle(fontSize: 16, height: 23 / 16, color: AppColors.body),
    ),
    const SizedBox(height: 18),
    OnbCard(child: Column(children: [OnbKeyValue('House', l.publicTitle), OnbKeyValue('Token amount', Tk2Store.money(l.tokenOr(tkwToken)), last: true)])),
    const SizedBox(height: 16),
    const Tk2NextSteps(done: 2),
    const SizedBox(height: 12),
    const OnbBanner('Demo build: test payment. No money moves.', kind: 'wait', icon: Icons.science_outlined),
  ];

  List<Widget> _detailsStep() => [
    const Text(
      'A few more details for the agreement. The owner is asked for theirs at the same time.',
      style: TextStyle(fontSize: 15.5, height: 22 / 15.5, color: AppColors.muted),
    ),
    const SizedBox(height: 16),
    OnbTextField(
      label: 'Email *',
      controller: email,
      keyboard: TextInputType.emailAddress,
      error: bad.contains('email') ? 'Type a valid email' : null,
      onChanged: (_) => setState(() => bad.remove('email')),
    ),
    const SizedBox(height: 12),
    OnbTextField(
      label: 'Current address *',
      controller: address,
      maxLines: 3,
      capitalization: TextCapitalization.words,
      error: bad.contains('address') ? 'Type your current address' : null,
      onChanged: (_) => setState(() => bad.remove('address')),
    ),
    const SizedBox(height: 12),
    OnbTextField(label: 'Work: company or what you do', controller: work, capitalization: TextCapitalization.words),
    const SizedBox(height: 12),
    OnbTextField(label: 'How many people will live here', controller: people, keyboard: TextInputType.number),
  ];
}

class _Badge extends StatelessWidget {
  const _Badge(this.icon);
  final IconData icon;

  @override
  Widget build(BuildContext context) => Container(
    width: 44,
    height: 44,
    decoration: BoxDecoration(color: AppColors.primarySoft, borderRadius: BorderRadius.circular(14)),
    child: Icon(icon, color: AppColors.primaryDark),
  );
}

/// After the visit: did you like it? Yes → block the house. No → we tell the broker.
class TkwLiked extends StatefulWidget {
  const TkwLiked({required this.listingId, required this.index, super.key});
  final String listingId;

  /// Index of the visit step.
  final int index;

  @override
  State<TkwLiked> createState() => _TkwLikedState();
}

class _TkwLikedState extends State<TkwLiked> {
  bool? liked;
  bool showError = false;

  Future<void> _next() async {
    if (liked == null) return setState(() => showError = true);
    final s = TkwSession.instance;
    final trip = s.trip(widget.listingId);
    trip['liked'] = liked;
    if (liked!) trip['step'] = widget.index + 1;
    await s.save();
    if (!mounted) return;
    await Navigator.of(context).push(_route(liked! ? TkwStep(listingId: widget.listingId, index: widget.index + 1) : TkwNotLiked(listingId: widget.listingId)));
  }

  Widget _option(bool value, IconData icon, String title, String sub) {
    final on = liked == value;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Material(
        color: on ? AppColors.primarySoft : Colors.white,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
          side: BorderSide(color: on ? AppColors.primary : (showError ? AppColors.error : AppColors.border), width: on ? 1.6 : 1),
        ),
        child: InkWell(
          borderRadius: BorderRadius.circular(18),
          onTap: () => setState(() {
            liked = value;
            showError = false;
          }),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Icon(icon, size: 28, color: AppColors.primaryDark),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600, color: AppColors.heading),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        sub,
                        style: const TextStyle(fontSize: 14.5, height: 20 / 14.5, color: AppColors.muted),
                      ),
                    ],
                  ),
                ),
                if (on) const Icon(Icons.check_circle, color: AppColors.primary),
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l = Tk2Store.instance.listing(widget.listingId)!;
    return OnbPage(
      title: 'Did you like it?',
      subtitle: l.publicTitle,
      onBack: () => Navigator.of(context).maybePop(),
      footer: [PrimaryButton(label: 'Continue', icon: Icons.chevron_right, onPressed: _next)],
      children: [
        _option(true, Icons.thumb_up_alt_outlined, 'Yes, I like it', 'Block it with a token so no one else takes it.'),
        _option(false, Icons.thumb_down_alt_outlined, 'No, not for me', 'We will ask the property agent to show you other houses.'),
        if (showError) const Text('Pick one', style: TextStyle(fontSize: 14, color: AppColors.error)),
      ],
    );
  }
}

/// Did not like the house: the broker is told and sends more options.
class TkwNotLiked extends StatelessWidget {
  const TkwNotLiked({required this.listingId, super.key});
  final String listingId;

  @override
  Widget build(BuildContext context) {
    final store = Tk2Store.instance;
    final name = store.brokerName.isEmpty ? 'The agent' : store.brokerName;
    return OnbPage(
      title: 'Thanks for telling us',
      onBack: () => Navigator.of(context).maybePop(),
      footer: [PrimaryButton(label: 'Done', onPressed: () => Navigator.of(context).popUntil((r) => r.isFirst))],
      children: [
        OnbCentered(
          icon: Icons.mark_chat_read_outlined,
          title: 'We told $name',
          message: 'We have let $name know this house was not right for you. He will send you more houses. Call him now, or wait for his message.',
        ),
        if (store.brokerPhone.isNotEmpty) ...[
          const SizedBox(height: 24),
          OnbSecondaryButton(
            label: 'Call ${name.split(' ').first}',
            onPressed: () => launchUrl(Uri.parse('tel:${store.brokerPhone.replaceAll(RegExp(r'[^0-9+]'), '')}')),
          ),
        ],
      ],
    );
  }
}

/// Documents for the rent agreement: the main app's tenant document screen
/// (Aadhaar front and back, PAN, bank, LinkedIn), already signed in.
/// Demo build: files stay on this device; the backend uploads them later.
class TkwTenantDocs extends StatefulWidget {
  const TkwTenantDocs({required this.listing, required this.trip, required this.onExit, required this.onSent, super.key});
  final Tk2Listing listing;
  final Map<String, dynamic> trip;
  final VoidCallback onExit;
  final Future<void> Function() onSent;

  @override
  State<TkwTenantDocs> createState() => _TkwTenantDocsState();
}

class _TkwTenantDocsState extends State<TkwTenantDocs> {
  final files = <DocumentKind, DocumentFile>{};
  final code = TextEditingController();
  Map<String, dynamic>? bank;
  Map<String, dynamic>? linkedIn;
  bool busy = false;
  String? error;

  @override
  void dispose() {
    code.dispose();
    super.dispose();
  }

  DocumentRequestInfo get _info {
    final session = TkwSession.instance;
    final store = Tk2Store.instance;
    return DocumentRequestInfo({
      'requestId': 'tkw-${widget.listing.id}',
      'type': RequestedPaper.all.name,
      'status': 'requested',
      'phone': session.contact,
      'partyName': session.name,
      'brokerName': store.brokerName.isEmpty ? 'Your agent' : store.brokerName,
      'address': widget.listing.publicTitle,
      'role': 'tenant',
      'verified': true,
      'version': 1,
      'expiresAtMs': DateTime.now().add(const Duration(days: 7)).millisecondsSinceEpoch,
    });
  }

  Future<void> _pick(DocumentKind kind, bool camera) async {
    final file = await pickPrivateDocument(camera: camera);
    if (file == null || !mounted) return;
    // Photos get the main app's review step; PDFs go straight in.
    final ok = file.contentType == 'application/pdf' || await reviewPrivateDocument(context, file, upload: true, selectionOnly: true);
    if (ok && mounted) {
      setState(() {
        files[kind] = file;
        if (kind == DocumentKind.bankProof) bank = null;
      });
    }
  }

  @override
  Widget build(BuildContext context) => RecipientDocumentLayout(
    info: _info,
    loading: false,
    busy: busy,
    progress: null,
    error: error,
    otpSent: false,
    cooldown: 0,
    code: code,
    files: files,
    bankDetails: bank,
    linkedInDetails: linkedIn,
    initiallyEntered: true,
    onExit: widget.onExit,
    onRequestOtp: () async {},
    onVerify: () async {},
    onReload: () async {},
    onSignOut: () async => widget.onExit(),
    onSubmit: () async {
      setState(() {
        busy = true;
        error = null;
      });
      await Future<void>.delayed(const Duration(milliseconds: 700));
      // Names only; with the backend on, the files themselves are uploaded for the broker.
      final sent = <String, String>{};
      final deal = Tk2Store.instance.dealFor(widget.listing.id);
      try {
        if (Tk2Cloud.on && deal == null) throw StateError('A deal is required');
        for (final e in files.entries) {
          sent[tkwDocName(e.key)] = deal == null ? 'Received' : await tkwUploadDoc(deal.id, e.value);
        }
      } catch (_) {
        if (!mounted) return;
        setState(() {
          busy = false;
          error = 'We could not upload your documents. Try again.';
        });
        return;
      }
      if (bank != null) sent['Bank details'] = 'Received';
      if (linkedIn != null) sent['LinkedIn'] = '${linkedIn!['url'] ?? linkedIn!['linkedIn'] ?? 'Received'}';
      widget.trip['docs'] = sent;
      if (!mounted) return;
      setState(() => busy = false);
      await widget.onSent();
    },
    onPick: _pick,
    onRemove: (kind) async => setState(() => files.remove(kind)),
    onView: (kind) async {
      final file = files[kind];
      if (file != null) await reviewPrivateDocument(context, file, upload: false);
    },
    onBank: (value) => setState(() {
      bank = value;
      files.remove(DocumentKind.bankProof);
    }),
    onLinkedIn: (value) async => setState(() => linkedIn = value),
  );
}
