import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/primary_button.dart';
import '../../broker/presentation/onboarding_widgets.dart';
import '../data/direct_rent.dart';
import '../data/rent_plan.dart';
import '../data/upi_launch.dart';
import 'payee_form.dart';
import 'rent_flow.dart';

/// Rent for one person: what a tenant has to pay, and what an owner gets.
/// The same page in the owner/tenant web app and in the main app.
class RentScreen extends StatefulWidget {
  const RentScreen({
    this.gateway,
    this.launcher = const UpiLauncher(),
    super.key,
  });
  final RentGateway? gateway;
  final UpiLauncher launcher;

  @override
  State<RentScreen> createState() => _RentScreenState();
}

class _RentScreenState extends State<RentScreen> with WidgetsBindingObserver {
  late final RentGateway gateway = widget.gateway ?? FirebaseRentGateway();
  RentData? home;
  String? error, side;
  bool busy = false;
  int version = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    load();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && !busy) load();
  }

  Future<void> load() async {
    final mine = ++version;
    try {
      final found = await gateway.call('Home');
      if (!mounted || mine != version) return;
      setState(() {
        home = found;
        error = null;
        side ??= found.flag('isTenant') || !found.flag('isOwner')
            ? 'tenant'
            : 'owner';
      });
    } catch (failure) {
      if (mounted && mine == version) {
        setState(() => error = failure.toString());
      }
    }
  }

  Future<void> run(String action, Map<String, dynamic> data) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    String? failed;
    try {
      await gateway.call(action, data);
    } catch (failure) {
      failed = failure.toString();
    }
    await load();
    if (mounted) {
      setState(() {
        busy = false;
        error = failed ?? error;
      });
      if (failed != null) {
        ScaffoldMessenger.of(context)
          ..hideCurrentSnackBar()
          ..showSnackBar(SnackBar(content: Text(failed)));
      }
    }
  }

  Future<void> pay(RentData invoice) async {
    await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        builder: (_) => RentPayFlow(
          gateway: gateway,
          home: home!,
          month: invoice,
          launcher: widget.launcher,
        ),
      ),
    );
    await load();
  }

  Future<void> changePayee() async {
    final saved = await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        builder: (_) => PayeeForm(
          onSave: (details) => gateway.call('ProposePayee', details),
        ),
      ),
    );
    if (saved == true) await load();
  }

  @override
  Widget build(BuildContext context) {
    final data = home;
    final both = data != null && data.flag('isTenant') && data.flag('isOwner');
    final rows = [
      for (final row in data?.rows('invoices') ?? <RentData>[])
        if (row.text('role') == side) row,
    ];
    return OnbPage(
      title: 'Rent',
      subtitle: side == 'owner'
          ? 'Tenants pay you directly.'
          : 'Your money goes straight to the right account.',
      showBack: Navigator.of(context).canPop(),
      onBack: () => Navigator.of(context).maybePop(),
      children: [
        if (busy || data == null && error == null)
          const Padding(
            padding: EdgeInsets.only(bottom: 14),
            child: LinearProgressIndicator(),
          ),
        if (error != null) ...[
          OnbBanner(error!, kind: 'need', icon: Icons.error_outline),
          TextButton(onPressed: load, child: const Text('Try again')),
        ],
        if (data != null) ...[
          if (!data.flag('enabled')) ...[
            const OnbBanner(
              'Paying the owner directly is not switched on yet.',
              kind: 'wait',
              icon: Icons.info_outline,
            ),
            const SizedBox(height: 14),
          ],
          if (both) ...[
            RentChoice(
              options: const {'tenant': 'I pay rent', 'owner': 'I get rent'},
              value: side!,
              onPick: (value) => setState(() => side = value),
            ),
            const SizedBox(height: 18),
          ],
          if (side == 'owner') ..._owner(data, rows) else ..._tenant(data, rows),
        ],
      ],
    );
  }

  Widget _heading(String text) => Padding(
    padding: const EdgeInsets.only(top: 22, bottom: 10),
    child: Text(
      text,
      style: const TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.w600,
        color: AppColors.heading,
      ),
    ),
  );

  List<Widget> _tenant(RentData data, List<RentData> invoices) {
    final rows = rentMonths(invoices);
    final open = rows.where((row) => row.text('state') != 'paid').toList()
      ..sort((a, b) => a.text('dueDate').compareTo(b.text('dueDate')));
    final paid = rows.where((row) => row.text('state') == 'paid').toList();
    return [
      if (rows.isEmpty)
        const OnbCentered(
          icon: Icons.home_outlined,
          title: 'No rent here yet',
          message:
              'Your rent shows here after TrustKeyper adds your house. Use the phone number in your rent agreement.',
        )
      else if (open.isEmpty)
        const OnbBanner(
          'All rent is paid.',
          kind: 'ok',
          icon: Icons.check_circle_outline,
        ),
      for (final row in open)
        Padding(
          padding: const EdgeInsets.only(bottom: 14),
          child: _due(data, row),
        ),
      if (paid.isNotEmpty) ...[
        _heading('Paid rent'),
        for (final row in paid) _historyRow(row),
      ],
    ];
  }

  Widget _due(RentData data, RentData row) {
    final (label, tone) = rentState(row);
    final to = row.child('payTo');
    final parts = row.amount('together');
    final started =
        row.text('state') == 'payment_initiated' ||
        parts > 1 &&
            row.rows('attempts').any((a) => a.text('state') == 'initiated');
    final canPay =
        data.flag('enabled') &&
        row.flag('payeeReady') &&
        (row.amount('leftPaise') > 0 || started);
    return OnbCard(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Align(
            alignment: Alignment.centerLeft,
            child: OnbPill(label, tone),
          ),
          const SizedBox(height: 8),
          Text(
            rentMoney(row.amount('amountPaise')),
            style: const TextStyle(
              fontSize: 30,
              fontWeight: FontWeight.w700,
              color: AppColors.heading,
            ),
          ),
          Text(
            '${rentMonth(row.text('month'))} · due ${rentDay(row.text('dueDate'))}\n${row.text('title')}',
            style: const TextStyle(
              fontSize: 15.5,
              height: 22 / 15.5,
              color: AppColors.muted,
            ),
          ),
          if (to.text('name').isNotEmpty)
            Text(
              'Goes to ${to.text('name')} · ${to.text('summary')}',
              style: const TextStyle(fontSize: 15.5, height: 22 / 15.5),
            ),
          if (parts > 1)
            const Text(
              'One total. We take you through each payment.',
              style: TextStyle(fontSize: 15.5, height: 22 / 15.5),
            ),
          if (row.amount('leftPaise') > 0 &&
              row.amount('leftPaise') != row.amount('amountPaise'))
            Text('${rentMoney(row.amount('leftPaise'))} left to pay'),
          if (row.text('lastResult').isNotEmpty) ...[
            const SizedBox(height: 10),
            OnbBanner(
              row.text('lastResult') == 'failed'
                  ? 'The last payment failed. If money left your bank, wait before you pay again.'
                  : 'The last payment was cancelled.',
            ),
          ],
          const SizedBox(height: 14),
          if (canPay)
            PrimaryButton(
              label: started
                  ? 'Did the payment go through?'
                  : parts > 1
                  ? 'Pay ${rentMoney(row.amount('leftPaise'))}'
                  : to.text('type') == 'bank'
                  ? 'Pay by bank transfer'
                  : 'Pay Rent via UPI',
              icon: Icons.chevron_right,
              onPressed: busy ? null : () => pay(row),
            )
          else if (!row.flag('payeeReady'))
            const OnbBanner(
              "The owner's payment details are being checked. Please wait before you pay.",
              kind: 'wait',
              icon: Icons.hourglass_top,
            )
          else if (row.text('state') == 'disputed')
            const OnbBanner(
              'The owner did not find this money. TrustKeyper is checking. Do not pay again.',
              kind: 'need',
              icon: Icons.support_agent,
            ),
          TextButton(
            onPressed: () => showRentDetails(context, row, onLate: _late),
            child: const Text('See payments'),
          ),
        ],
      ),
    );
  }

  /// A payment marked failed that arrived after all.
  Future<void> _late(RentData attempt) =>
      run('Report', {'attemptId': attempt.text('id'), 'outcome': 'paid'});

  Widget _historyRow(RentData row) => OnbRow(
    icon: row.text('state') == 'paid' ? Icons.check : Icons.schedule,
    tone: rentState(row).$2,
    title:
        '${rentMonth(row.text('month'))} · ${rentMoney(row.amount('amountPaise'))}',
    subtitle: '${row.text('title')}\n${rentState(row).$1}',
    onTap: () => showRentDetails(context, row),
  );

  List<Widget> _owner(RentData data, List<RentData> rows) {
    final waiting = [
      for (final row in rows)
        for (final attempt in row.rows('attempts'))
          if (['awaiting', 'disputed'].contains(attempt.text('state')))
            (row, attempt),
    ];
    final payees = data
        .rows('payees')
        .where((row) => row.text('state') != 'refused')
        .toList();
    return [
      for (final (row, attempt) in waiting)
        Padding(
          padding: const EdgeInsets.only(bottom: 14),
          child: _confirmCard(row, attempt),
        ),
      if (waiting.isEmpty && rows.isNotEmpty)
        const OnbBanner(
          'Nothing to confirm right now.',
          kind: 'ok',
          icon: Icons.check_circle_outline,
        ),
      _heading('Where your rent comes'),
      if (payees.isEmpty)
        const OnbBanner(
          'Add your UPI ID or bank account, so tenants can pay you.',
          kind: 'wait',
          icon: Icons.account_balance_outlined,
        ),
      for (final payee in payees)
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: _payeeCard(data, payee),
        ),
      const SizedBox(height: 4),
      OutlinedButton.icon(
        onPressed: busy || !data.flag('enabled') ? null : changePayee,
        icon: const Icon(Icons.add),
        label: Text(payees.isEmpty ? 'Add details' : 'Send new details'),
        style: OutlinedButton.styleFrom(
          minimumSize: const Size.fromHeight(50),
          shape: const StadiumBorder(),
        ),
      ),
      _heading('Rent by month'),
      if (rows.isEmpty)
        const Text(
          'Your rent shows here after TrustKeyper adds your house.',
          style: TextStyle(fontSize: 15.5, color: AppColors.muted),
        ),
      for (final row in rows) _historyRow(row),
    ];
  }

  Widget _payeeCard(RentData data, RentData payee) {
    final used = [
      for (final house in data.rows('homes'))
        if (house.words('payees').contains(payee.text('id'))) house.text('title'),
    ];
    final (label, tone) = switch (payee.text('state')) {
      'active' => (used.isEmpty ? 'Checked · not used yet' : 'In use', 'ok'),
      'stopped' => ('Stopped', 'need'),
      _ => ('TrustKeyper is checking', 'wait'),
    };
    return RentLockPanel(
      children: [
        Align(alignment: Alignment.centerLeft, child: OnbPill(label, tone)),
        const SizedBox(height: 8),
        Text(
          '${payee.text('name')}\n${payee.text('upiId').isEmpty ? payee.text('summary') : payee.text('upiId')}',
          style: const TextStyle(
            fontSize: 17,
            height: 24 / 17,
            fontWeight: FontWeight.w600,
            color: AppColors.heading,
          ),
        ),
        if (used.isNotEmpty) Text('For ${used.join(', ')}'),
        if (payee.text('state') != 'stopped' &&
            payee.text('ownerAnswer') != 'yes') ...[
          const SizedBox(height: 10),
          const Text('Is this correct?', style: TextStyle(fontSize: 16)),
          const SizedBox(height: 8),
          Wrap(
            spacing: 10,
            runSpacing: 8,
            children: [
              FilledButton(
                onPressed: busy
                    ? null
                    : () => run('AnswerPayee', {
                        'payeeId': payee.text('id'),
                        'correct': true,
                      }),
                child: const Text('Yes, correct'),
              ),
              _stopButton(payee),
            ],
          ),
        ] else if (payee.text('state') != 'stopped')
          Align(alignment: Alignment.centerLeft, child: _stopButton(payee)),
      ],
    );
  }

  Widget _stopButton(RentData payee) => TextButton(
    onPressed: busy
        ? null
        : () async {
            final note = await askRentText(
              context,
              'Stop these details?',
              'Tenants cannot pay to them until TrustKeyper checks again.',
              'What is wrong?',
            );
            if (note != null) {
              await run('AnswerPayee', {
                'payeeId': payee.text('id'),
                'correct': false,
                'note': note,
              });
            }
          },
    style: TextButton.styleFrom(foregroundColor: AppColors.error),
    child: const Text('This is wrong'),
  );

  Widget _confirmCard(RentData row, RentData attempt) {
    final disputed = attempt.text('state') == 'disputed';
    final amount = attempt.amount('amountPaise');
    Future<void> confirm(int paise) => run('Confirm', {
      'attemptId': attempt.text('id'),
      'received': true,
      'amountPaise': paise,
    });
    return OnbCard(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Did you get ${rentMoney(amount)}?',
            style: const TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.w700,
              color: AppColors.heading,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            '${attempt.text('payerName')} says it was paid on ${rentTime(attempt.amount('reportedAtMs'))} for ${rentMonth(row.text('month'))}, ${row.text('title')}.\nLook for it in ${attempt.text('payTo')}\'s account${attempt.text('bankReference').isEmpty ? '' : ', reference ${attempt.text('bankReference')}'}.',
            style: const TextStyle(
              fontSize: 15.5,
              height: 22 / 15.5,
              color: AppColors.muted,
            ),
          ),
          if (disputed) ...[
            const SizedBox(height: 10),
            const OnbBanner(
              'You said it has not come. TrustKeyper is checking with the tenant.',
              kind: 'wait',
              icon: Icons.support_agent,
            ),
          ],
          const SizedBox(height: 14),
          PrimaryButton(
            label: 'Yes, received',
            onPressed: busy ? null : () => confirm(amount),
          ),
          const SizedBox(height: 8),
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            children: [
              if (!disputed)
                TextButton(
                  onPressed: busy
                      ? null
                      : () => run('Confirm', {
                          'attemptId': attempt.text('id'),
                          'received': false,
                        }),
                  child: const Text('Not received'),
                ),
              TextButton(
                onPressed: busy
                    ? null
                    : () async {
                        final typed = await askRentText(
                          context,
                          'How much came?',
                          'Write the exact amount in your bank account.',
                          'Amount in rupees',
                          number: true,
                        );
                        final paise = typed == null ? null : rentPaise(typed);
                        if (paise != null) await confirm(paise);
                      },
                child: const Text('A different amount came'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Asks for a few words, or an amount. Null when cancelled.
Future<String?> askRentText(
  BuildContext context,
  String title,
  String info,
  String label, {
  bool number = false,
}) => showDialog<String>(
  context: context,
  builder: (_) => _Ask(title, info, label, number),
);

class _Ask extends StatefulWidget {
  const _Ask(this.title, this.info, this.label, this.number);
  final String title, info, label;
  final bool number;
  @override
  State<_Ask> createState() => _AskState();
}

class _AskState extends State<_Ask> {
  String value = '';
  @override
  Widget build(BuildContext context) => AlertDialog(
    backgroundColor: Colors.white,
    scrollable: true,
    title: Text(widget.title),
    content: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(widget.info),
        const SizedBox(height: 12),
        TextField(
          autofocus: true,
          keyboardType: widget.number
              ? const TextInputType.numberWithOptions(decimal: true)
              : null,
          decoration: InputDecoration(labelText: widget.label),
          onChanged: (text) => setState(() => value = text.trim()),
        ),
      ],
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Cancel'),
      ),
      TextButton(
        onPressed: (widget.number ? rentPaise(value) == null : value.length < 3)
            ? null
            : () => Navigator.pop(context, value),
        child: const Text('Send'),
      ),
    ],
  );
}

/// Every payment of one rent month: how, when, reference and who confirmed.
Future<void> showRentDetails(
  BuildContext context,
  RentData invoice, {
  Future<void> Function(RentData attempt)? onLate,
}) => showModalBottomSheet<void>(
  context: context,
  isScrollControlled: true,
  backgroundColor: Colors.white,
  builder: (sheet) => SafeArea(
    child: ConstrainedBox(
      constraints: BoxConstraints(
        maxHeight: MediaQuery.sizeOf(context).height * .8,
      ),
      child: ListView(
        shrinkWrap: true,
        padding: const EdgeInsets.all(24),
        children: [
          Text(
            '${rentMonth(invoice.text('month'))} · ${rentMoney(invoice.amount('amountPaise'))}',
            style: const TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.w700,
              color: AppColors.heading,
            ),
          ),
          Text(invoice.text('title')),
          const SizedBox(height: 14),
          if (invoice.rows('attempts').isEmpty) const Text('No payment yet.'),
          for (final row in invoice.rows('attempts')) ...[
            OnbCard(
              child: Column(
                children: [
                  OnbKeyValue(
                    'Amount',
                    rentMoney(
                      row.text('state') == 'confirmed'
                          ? row.amount('receivedPaise')
                          : row.amount('amountPaise'),
                    ),
                  ),
                  OnbKeyValue('Status', rentAttemptState(row).$1),
                  OnbKeyValue('Paid with', rentMethod(row)),
                  OnbKeyValue('Started', rentTime(row.amount('createdAtMs'))),
                  if (row.amount('confirmedAtMs') > 0)
                    OnbKeyValue(
                      'Confirmed',
                      rentTime(row.amount('confirmedAtMs')),
                    ),
                  if (row.text('bankReference').isNotEmpty)
                    OnbKeyValue('Bank reference', row.text('bankReference')),
                  OnbKeyValue('Goes to', row.text('payTo')),
                  OnbKeyValue(
                    'Our reference',
                    row.text('reference'),
                    last: true,
                  ),
                ],
              ),
            ),
            if (onLate != null &&
                ['failed', 'cancelled'].contains(row.text('state')))
              TextButton(
                onPressed: () {
                  Navigator.pop(sheet);
                  onLate(row);
                },
                child: const Text('This payment did go through'),
              ),
            const SizedBox(height: 12),
          ],
          const Text(
            'Payments are confirmed by whoever gets the money, not by a bank.',
            style: TextStyle(fontSize: 14, color: AppColors.muted),
          ),
        ],
      ),
    ),
  ),
);

/// A row that leads to [RentScreen]. It stays hidden unless direct rent is
/// switched on and this person has a house, so nothing changes for others.
class RentEntry extends StatefulWidget {
  const RentEntry({
    this.gateway,
    this.launcher = const UpiLauncher(),
    super.key,
  });
  final RentGateway? gateway;
  final UpiLauncher launcher;

  @override
  State<RentEntry> createState() => _RentEntryState();
}

class _RentEntryState extends State<RentEntry> {
  RentGateway? gateway;
  RentData? home;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      gateway = widget.gateway ?? (FirebaseRentGateway.available ? FirebaseRentGateway() : null);
      final found = await gateway?.call('Home');
      if (mounted) setState(() => home = found);
    } catch (_) {
      // Not signed in, or the server does not have this yet: show nothing.
    }
  }

  @override
  Widget build(BuildContext context) {
    final data = home;
    if (data == null ||
        !data.flag('enabled') ||
        !data.flag('isTenant') && !data.flag('isOwner')) {
      return const SizedBox.shrink();
    }
    final rows = data.rows('invoices');
    final confirm = rows
        .where((row) => row.text('role') == 'owner' && row.amount('awaitingPaise') > 0)
        .length;
    final due = rows
        .where((row) => row.text('role') == 'tenant' && row.amount('leftPaise') > 0)
        .fold(0, (sum, row) => sum + row.amount('leftPaise'));
    Future<void> open(Widget page) async {
      await Navigator.of(context).push<void>(
        MaterialPageRoute(builder: (_) => page),
      );
      await load();
    }

    final next =
        rentMonths(rows.where((row) => row.text('role') == 'tenant'))
            .where(
              (row) =>
                  row.text('role') == 'tenant' &&
                  row.flag('payeeReady') &&
                  row.amount('leftPaise') > 0,
            )
            .toList()
          ..sort((a, b) => a.text('dueDate').compareTo(b.text('dueDate')));
    if (confirm == 0 && next.isNotEmpty) {
      final row = next.first, to = row.child('payTo');
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 12),
        child: OnbCard(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '${rentMoney(row.amount('leftPaise'))} rent to pay',
                style: const TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.w700,
                  color: AppColors.heading,
                ),
              ),
              Text(
                '${rentMonth(row.text('month'))} · due ${rentDay(row.text('dueDate'))}\n${row.text('title')}${to.text('name').isEmpty ? '' : '\nGoes to ${to.text('name')}'}',
              ),
              const SizedBox(height: 12),
              PrimaryButton(
                label: row.amount('together') > 1
                    ? 'Pay ${rentMoney(row.amount('leftPaise'))}'
                    : to.text('type') == 'bank'
                    ? 'Pay by bank transfer'
                    : 'Pay Rent via UPI',
                icon: Icons.chevron_right,
                onPressed: () => open(
                  RentPayFlow(
                    gateway: gateway!,
                    home: data,
                    month: row,
                    launcher: widget.launcher,
                  ),
                ),
              ),
              TextButton(
                onPressed: () => open(
                  RentScreen(gateway: gateway, launcher: widget.launcher),
                ),
                child: const Text('All rent and history'),
              ),
            ],
          ),
        ),
      );
    }
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: OnbRow(
        icon: Icons.currency_rupee,
        tone: confirm > 0 || due > 0 ? 'need' : 'info',
        title: 'Rent',
        subtitle: confirm > 0
            ? '$confirm ${confirm == 1 ? 'payment' : 'payments'} to confirm'
            : due > 0
            ? '${rentMoney(due)} to pay'
            : 'Payments and history',
        onTap: () =>
            open(RentScreen(gateway: gateway, launcher: widget.launcher)),
      ),
    );
  }
}
