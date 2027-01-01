import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/theme/app_colors.dart';
import '../core/widgets/primary_button.dart';
import '../features/broker/presentation/onboarding_widgets.dart';
import 'tk2_listing.dart';
import 'tk2_deal.dart';
import 'tk2_deal_page.dart';
import 'tk2_store.dart';
import 'tk2_widgets.dart';

class FreeVisitBanner extends StatelessWidget {
  const FreeVisitBanner({required this.count, super.key});
  final int count;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 12),
    child: OnbBanner(count == 1
        ? 'One free visit due. You earn ₹0 on your next completed paid visit, then 95% again. The tenant pays as usual.'
        : '$count free visits due. You earn ₹0 on each of the next $count completed paid visits, then 95% again. Tenants pay as usual.',
        kind: 'wait', icon: Icons.info_outline),
  );
}

/// All visits: money held / yours at the top, upcoming then past.
class Tk2Visits extends StatelessWidget {
  const Tk2Visits({required this.store, required this.onShare, super.key});
  final Tk2Store store;
  final VoidCallback onShare;

  @override
  Widget build(BuildContext context) {
    final upcoming = store.upcoming;
    final past = store.past;
    return SafeArea(
      bottom: false,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
        children: [
          const Tk2Appear(child: Tk2Title('Visits')),
          const SizedBox(height: 16),
          Tk2Appear(
            index: 1,
            child: Row(
              children: [
                _money(
                  Tk2Store.money(store.heldTotal),
                  'Held for you',
                  'Yours after the visit',
                  AppColors.warningSoft,
                  AppColors.warning,
                  Icons.lock_clock_outlined,
                ),
                const SizedBox(width: 10),
                _money(
                  Tk2Store.moneyPaise(store.releasedTotalPaise),
                  'Yours',
                  'From visits done',
                  AppColors.successSoft,
                  AppColors.success,
                  Icons.account_balance_wallet_outlined,
                ),
              ],
            ),
          ),
          const SizedBox(height: 26),
          if (store.freeVisitsDue > 0) FreeVisitBanner(count: store.freeVisitsDue),
          if (upcoming.isEmpty && past.isEmpty)
            Tk2Appear(
              index: 2,
              child: Container(
                padding: const EdgeInsets.all(24),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(22),
                  border: Border.all(color: AppColors.border),
                ),
                child: Column(
                  children: [
                    const Icon(Icons.event_available_outlined, size: 44, color: AppColors.primaryDark),
                    const SizedBox(height: 12),
                    const Text(
                      'No visits yet',
                      style: TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: AppColors.heading),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'Share a property. When a customer books, the visit shows here.',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 15, height: 21 / 15, color: AppColors.muted),
                    ),
                    const SizedBox(height: 16),
                    TextButton(
                      onPressed: onShare,
                      child: const Text('Go to properties', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                    ),
                  ],
                ),
              ),
            ),
          if (upcoming.isNotEmpty) ...[
            _heading('Coming up'),
            for (var i = 0; i < upcoming.length; i++)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Tk2Appear(
                  key: ValueKey(upcoming[i].id),
                  index: i + 2,
                  child: Tk2VisitRow(visit: upcoming[i], store: store, showProperty: true, onTap: () => showTk2Visit(context, store, upcoming[i])),
                ),
              ),
          ],
          if (past.isNotEmpty) ...[
            const SizedBox(height: 14),
            _heading('Earlier'),
            for (final v in past)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Tk2VisitRow(visit: v, store: store, showProperty: true, onTap: () => showTk2Visit(context, store, v)),
              ),
          ],
        ],
      ),
    );
  }

  Widget _heading(String t) => Padding(
    padding: const EdgeInsets.only(left: 4, bottom: 10),
    child: Text(
      t,
      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: AppColors.heading),
    ),
  );

  Widget _money(String value, String label, String note, Color bg, Color fg, IconData icon) => Expanded(
    child: Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: bg, borderRadius: BorderRadius.circular(20)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: fg),
          const SizedBox(height: 10),
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: fg),
          ),
          Text(
            label,
            style: TextStyle(fontSize: 14.5, fontWeight: FontWeight.w600, color: fg),
          ),
          Text(
            note,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(fontSize: 12.5, color: fg.withValues(alpha: 0.8)),
          ),
        ],
      ),
    ),
  );
}

/// One visit: call the customer, mark it done with their code, or close it.
Future<void> showTk2Visit(BuildContext context, Tk2Store store, Tk2Visit visit) => showModalBottomSheet<void>(
  context: context,
  isScrollControlled: true,
  showDragHandle: true,
  backgroundColor: Colors.white,
  builder: (sheet) => ListenableBuilder(
    listenable: store,
    builder: (_, _) => _VisitSheet(store: store, visit: store.visits.where((v) => v.id == visit.id).firstOrNull ?? visit, outer: context),
  ),
);

class _VisitSheet extends StatefulWidget {
  const _VisitSheet({required this.store, required this.visit, required this.outer});
  final Tk2Store store;
  final Tk2Visit visit;
  final BuildContext outer;

  @override
  State<_VisitSheet> createState() => _VisitSheetState();
}

class _VisitSheetState extends State<_VisitSheet> {
  bool askCode = false;
  bool saving = false;
  final code = TextEditingController();
  String? error;

  @override
  void dispose() {
    code.dispose();
    super.dispose();
  }

  void _toast(String text) {
    if (!widget.outer.mounted) return;
    ScaffoldMessenger.of(widget.outer).showSnackBar(SnackBar(behavior: SnackBarBehavior.floating, content: Text(text)));
  }

  Future<void> _confirm() async {
    if (saving || !widget.visit.upcoming || widget.visit.underReview) return;
    final String? why;
    setState(() => saving = true);
    try {
      why = await widget.store.confirmVisit(widget.visit.id, code.text);
    } catch (_) {
      if (mounted) setState(() => error = 'Could not confirm the visit. Try again.');
      return;
    } finally {
      if (mounted) setState(() => saving = false);
    }
    if (!mounted) return;
    if (why != null) {
      setState(
        () => error = switch (why) {
          'window' => 'The code works from 24 hours before to 24 hours after the visit time.',
          'locked' => 'Too many attempts. Check the code with the customer and try again in 15 minutes.',
          _ => 'That code is not right. Ask the customer again.',
        },
      );
      return;
    }
    Navigator.pop(context);
    _toast(widget.store.sync == null ? 'Visit confirmed. Check your share in Payments.' : 'Visit confirmed');
  }

  /// Gate pass: photo or screenshot from the society app.
  Future<void> _gatePass() async {
    try {
      final file = await ImagePicker().pickImage(source: ImageSource.gallery, imageQuality: 80);
      if (file == null) return;
      await widget.store.addGatePass(widget.visit.id, file.path);
      if (!mounted) return;
      setState(() {});
      _toast(widget.store.sync == null ? 'Gate pass saved' : 'Gate pass available in the tenant’s booking');
    } catch (_) {
      _toast('Could not save the gate pass. Try again.');
    }
  }

  Future<void> _close(String status) async {
    if (saving || !widget.visit.upcoming) return;
    final cancel = status == VisitStatus.cancelled;
    if (!cancel && DateTime.now().millisecondsSinceEpoch < widget.visit.at + const Duration(minutes: 15).inMilliseconds) {
      _toast('Wait until 15 minutes after the scheduled start to mark a no-show.');
      return;
    }
    final sure = await showDialog<bool>(
      context: context,
      builder: (d) => AlertDialog(
        title: Text(cancel ? 'Cancel this visit?' : 'Customer did not come?'),
        content: Text(
          widget.visit.grossPolicy && widget.visit.fee > 0
              ? cancel
                  ? 'The tenant gets the full ${Tk2Store.money(widget.visit.fee)} back. You earn ₹0 now and owe one more free visit. ${widget.store.freeVisitsDue == 0 ? 'On your next completed paid visit' : 'On each of your next ${widget.store.freeVisitsDue + 1} completed paid visits'}, the tenant pays as usual and TrustKeyper keeps 100%. You earn ₹0, then return to 95%.'
                  : 'Only confirm if the tenant did not arrive. They get ${Tk2Store.moneyPaise(widget.visit.fee * 10)} (10%) back. You get ${Tk2Store.moneyPaise(widget.visit.fee * 50)} (50%) and TrustKeyper keeps 40%. This cannot be undone.'
              : widget.store.sync != null ? 'This will close the staging booking.' : cancel
              ? '${widget.visit.customerName} gets ${Tk2Store.money(widget.visit.fee)} back.'
              : 'You get ${Tk2Store.moneyPaise(widget.visit.fee * 50)} for your time.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(d, false), child: const Text('Go back')),
          TextButton(
            onPressed: () => Navigator.pop(d, true),
            style: TextButton.styleFrom(foregroundColor: AppColors.error),
            child: Text(cancel ? 'Cancel visit' : 'Yes, did not come'),
          ),
        ],
      ),
    );
    if (sure != true || !mounted || saving || !widget.visit.upcoming) return;
    setState(() => saving = true);
    try {
      await widget.store.closeVisit(widget.visit.id, status);
    } catch (_) {
      if (mounted) setState(() => saving = false);
      _toast('Could not update the visit. Check its status before retrying.');
      return;
    }
    if (!mounted) return;
    Navigator.pop(context);
    _toast(
      widget.store.sync != null ? (cancel ? 'Visit cancelled' : 'Visit marked as no-show') : cancel
          ? 'Visit cancelled. ${Tk2Store.money(widget.visit.fee)} goes back to the customer.'
          : '${Tk2Store.moneyPaise(widget.visit.fee * 50)} is yours for your time.',
    );
  }

  @override
  Widget build(BuildContext context) {
    final v = widget.visit;
    final waived = v.grossPolicy && v.fee > 0 && widget.store.freeVisitsDue > 0;
    final l = widget.store.listing(v.listingId);
    final at = DateTime.fromMillisecondsSinceEpoch(v.at);
    final early = DateTime.now().isBefore(at.subtract(const Duration(minutes: 30)));
    return SafeArea(
      child: SingleChildScrollView(
        padding: EdgeInsets.fromLTRB(24, 0, 24, 16 + MediaQuery.of(context).viewInsets.bottom),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              v.customerName,
              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: AppColors.heading),
            ),
            const SizedBox(height: 4),
            Text('${tk2Day(at)}, ${tk2Time(at)} · ${l?.name ?? ''}', style: const TextStyle(fontSize: 15, color: AppColors.muted)),
            const SizedBox(height: 14),
            Align(
              alignment: Alignment.centerLeft,
              child: switch (v.feeStatus) {
                _ when v.fee == 0 => const Tk2Pill('Free visit'),
                'released' || 'half' when v.paymentMode == 'live' => Tk2Pill(v.liveShareLabel),
                'released' || 'half' when v.paymentMode == 'test' => Tk2Pill(v.testAllocationLabel),
                'held' when v.paymentMode == 'test' => const Tk2Pill('Test capture · held', kind: 'wait'),
                'pilot' => const Tk2Pill('Pilot booking · no payment verified'),
                'released' => Tk2Pill('${Tk2Store.moneyPaise(v.brokerSharePaise)} is yours', kind: 'ok', icon: Icons.check),
                'refunded' => Tk2Pill('${v.paymentMode == 'test' ? Tk2Store.moneyPaise(v.refundAmountPaise) : Tk2Store.moneyPaise(v.customerRefundPaise)} refunded${v.paymentMode == 'test' ? ' · test' : ' to customer'}'),
                'refundPending' => Tk2Pill(v.paymentMode == 'test' ? 'Refund pending · test' : 'Refund pending', kind: 'wait'),
                'refundReview' => const Tk2Pill('Refund needs support review', kind: 'need'),
                'half' => Tk2Pill('${Tk2Store.moneyPaise(v.brokerSharePaise)} is yours · half fee', kind: 'ok', icon: Icons.check),
                'kept' => const Tk2Pill('Customer cancelled'),
                _ => Tk2Pill('${Tk2Store.money(v.fee)} held', kind: 'wait', icon: Icons.lock_clock_outlined),
              },
            ),
            if (v.paymentMode == 'test' || v.paymentMode == 'pilot') Padding(
              padding: const EdgeInsets.only(top: 12),
              child: Text(v.paymentMode == 'test' ? 'Razorpay test payment. Property agent allocations are test records; no bank payout has been sent.' : 'Pilot booking: no gateway payment is verified.', style: const TextStyle(color: AppColors.muted)),
            ),
            if (v.adjustmentLabel.isNotEmpty) Text(v.adjustmentLabel),
            if (v.grossPolicy && v.fee > 0 && v.upcoming && !v.underReview)
              OnbBanner(waived
                  ? 'Free visit if completed next. The tenant pays as usual. TrustKeyper keeps 100% and you earn ₹0 because of a previous cancellation.'
                  : 'After code confirmation, your share is ${Tk2Store.moneyPaise(v.regularSharePaise)} (95%). TrustKeyper pays Razorpay charges and GST.',
                  kind: waived ? 'wait' : 'ok', icon: Icons.info_outline),
            if (v.grossPolicy && !v.upcoming && v.customerRefundPaise > 0)
              Text('Tenant refund · ${Tk2Store.moneyPaise(v.customerRefundPaise)}${v.paymentMode != 'demo' ? ' · ${v.refundStatus}' : ''}'),
            if (v.refundStatus == 'pending') TextButton.icon(
              icon: const Icon(Icons.refresh),
              label: const Text('Check refund status'),
              onPressed: () async {
                try {
                  await widget.store.closeVisit(v.id, v.status);
                  if (!context.mounted) return;
                  Navigator.pop(context);
                  _toast('Refund status updated. Reopen the visit to see it.');
                } catch (_) {
                  _toast('Refund is not confirmed yet. Check again later.');
                }
              },
            ),
            const SizedBox(height: 18),
            if (v.customerPhone.isNotEmpty)
              SizedBox(
                height: 50,
                child: OutlinedButton.icon(
                  onPressed: () => launchUrl(Uri.parse('tel:${v.customerPhone.replaceAll(' ', '')}')).catchError((_) => false),
                  icon: const Icon(Icons.call_outlined),
                  label: Text('Call ${v.customerPhone}'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppColors.primaryDark,
                    side: const BorderSide(color: AppColors.border),
                    shape: const StadiumBorder(),
                    textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                  ),
                ),
              ),
            // After the visit: the customer wants the house → the move-in steps start.
            if (widget.store.sync == null && v.status == VisitStatus.done && l != null && !l.sample) ...[
              const SizedBox(height: 10),
              Builder(
                builder: (context) {
                  final deal = widget.store.dealFor(l.id);
                  final theirs = deal != null && deal.tenantPhone == v.customerPhone;
                  if (deal != null && !theirs) return const SizedBox();
                  return PrimaryButton(
                    label: theirs ? 'See the move-in steps' : '${v.customerName.split(' ').first} wants this house',
                    icon: Icons.chevron_right,
                    onPressed: () async {
                      final nav = Navigator.of(context);
                      final d = deal ?? await widget.store.startDeal(l, tenantName: v.customerName, tenantPhone: v.customerPhone, tenantUid: v.customerUid);
                      nav.pop();
                      nav.push(MaterialPageRoute<void>(builder: (_) => Tk2DealPage(store: widget.store, dealId: d.id, role: DealRole.broker)));
                    },
                  );
                },
              ),
              if (widget.store.dealFor(l.id) == null)
                const Padding(
                  padding: EdgeInsets.only(top: 8),
                  child: Text(
                    'They pay the token from their link. Then documents, agreement and keys follow.',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 13.5, color: AppColors.muted),
                  ),
                ),
            ],
            if (v.upcoming) ...[
              const SizedBox(height: 10),
              _GatePassRow(sent: (widget.store.visits.where((x) => x.id == v.id).firstOrNull ?? v).gatePass.isNotEmpty, onTap: _gatePass),
              const SizedBox(height: 14),
              AnimatedSize(
                duration: const Duration(milliseconds: 240),
                curve: Curves.easeOutCubic,
                child: askCode && !v.underReview
                    ? Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const Text('Ask the customer for their 4 digit visit code', style: TextStyle(fontSize: 15.5, color: AppColors.body)),
                          const SizedBox(height: 10),
                          TextField(
                            controller: code,
                            readOnly: saving,
                            autofocus: true,
                            keyboardType: TextInputType.number,
                            textAlign: TextAlign.center,
                            style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w700, letterSpacing: 10),
                            inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(4)],
                            onChanged: (t) {
                              setState(() => error = null);
                              if (t.length == 4) _confirm();
                            },
                            decoration: const InputDecoration(hintText: '• • • •'),
                          ),
                          if (error != null) ...[const SizedBox(height: 8), Text(error!, style: const TextStyle(color: AppColors.error, fontSize: 15))],
                        ],
                      )
                    : PrimaryButton(label: waived ? 'Confirm free visit · ₹0' : v.grossPolicy ? 'Confirm visit with code' : 'Visit done', onPressed: v.underReview || saving ? null : () => setState(() => askCode = true)),
              ),
              if (v.underReview) const Text('The tenant reported a property agent no-show. Support is reviewing it.'),
              if (early && !askCode)
                const Padding(
                  padding: EdgeInsets.only(top: 8),
                  child: Text(
                    'Tap this after the customer has seen the house.',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 13.5, color: AppColors.muted),
                  ),
                ),
              const SizedBox(height: 6),
              Row(
                children: [
                  Expanded(
                    child: TextButton(
                      onPressed: v.underReview || saving ? null : () => _close(VisitStatus.noShow),
                      style: TextButton.styleFrom(foregroundColor: AppColors.muted),
                      child: const Text('Did not come'),
                    ),
                  ),
                  Expanded(
                    child: TextButton(
                      onPressed: saving ? null : () => _close(VisitStatus.cancelled),
                      style: TextButton.styleFrom(foregroundColor: AppColors.error),
                      child: const Text('Cancel visit'),
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// Gate pass for gated societies: add once, we send it to the customer.
class _GatePassRow extends StatelessWidget {
  const _GatePassRow({required this.sent, required this.onTap});
  final bool sent;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Material(
    color: sent ? AppColors.successSoft : AppColors.warningSoft,
    borderRadius: BorderRadius.circular(16),
    child: InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          children: [
            Icon(sent ? Icons.check_circle_outline : Icons.badge_outlined, color: sent ? AppColors.success : AppColors.warning),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    sent ? 'Gate pass sent on WhatsApp' : 'Add gate pass',
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppColors.heading),
                  ),
                  Text(
                    sent ? 'Tap to change it' : 'Upload it here. We send it to the customer on WhatsApp.',
                    style: const TextStyle(fontSize: 13.5, color: AppColors.muted),
                  ),
                ],
              ),
            ),
            const Icon(Icons.chevron_right, color: AppColors.muted),
          ],
        ),
      ),
    ),
  );
}
