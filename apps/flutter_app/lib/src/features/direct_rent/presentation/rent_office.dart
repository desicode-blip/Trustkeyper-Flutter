import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/widgets/primary_button.dart';
import '../../broker/presentation/onboarding_widgets.dart';
import '../data/direct_rent.dart';
import 'payee_form.dart';
import 'rent_screen.dart';

const _problems = {
  'no_payee': 'No checked payment details for this owner',
  'payee_stopped': 'Payment details are stopped',
  'not_received': 'The owner says this money did not come',
  'paid_too_much': 'More money came than the rent',
  'duplicate_reference': 'The same bank reference was used twice',
  'different_amount': 'A different amount came',
  'owner_slow': 'The owner has not answered yet',
};

const _checks = {
  'upi_name': 'I saw the name in a UPI app',
  'bank_proof': 'I saw a cheque or bank statement',
  'owner_call': 'The owner confirmed on a call',
};

/// The TrustKeyper office's side of direct rent, inside the admin portal. Kept
/// apart from TrustKeyper's own fees: nothing here is TrustKeyper's money.
class RentOffice extends StatefulWidget {
  const RentOffice({required this.gateway, this.stamp, super.key});
  final RentGateway gateway;

  /// Changes when the portal refreshes, so this page refreshes too.
  final Object? stamp;

  @override
  State<RentOffice> createState() => _RentOfficeState();
}

class _RentOfficeState extends State<RentOffice> {
  RentData? data;
  String? error;
  bool busy = false;
  int version = 0;
  String view = 'rent', status = 'all', house = '', owner = '', month = '';

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void didUpdateWidget(RentOffice old) {
    super.didUpdateWidget(old);
    if (old.stamp != widget.stamp && !busy) load();
  }

  Future<void> load() async {
    final mine = ++version;
    try {
      final next = await widget.gateway.call('AdminOverview');
      if (mounted && mine == version) {
        setState(() {
          data = next;
          error = null;
        });
      }
    } catch (failure) {
      if (mounted && mine == version) {
        setState(() => error = failure.toString());
      }
    }
  }

  Future<RentData?> run(String action, Map<String, dynamic> values) async {
    if (busy) return null;
    setState(() {
      busy = true;
      error = null;
    });
    RentData? result;
    String? failed;
    try {
      result = await widget.gateway.call(action, values);
    } catch (failure) {
      failed = failure.toString();
    }
    await load();
    if (mounted) {
      setState(() {
        busy = false;
        error = failed ?? error;
      });
      say(failed ?? 'Saved');
    }
    return result;
  }

  void say(String text) => ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(text)));

  @override
  Widget build(BuildContext context) {
    final page = data;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (busy || page == null && error == null)
          const LinearProgressIndicator(),
        if (error != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: OnbBanner(error!, kind: 'need', icon: Icons.error_outline),
          ),
        if (page == null)
          if (error != null)
            TextButton(onPressed: load, child: const Text('Try again'))
          else
            const SizedBox.shrink()
        else ...[
          _switch(page),
          const SizedBox(height: 14),
          RentChoice(
            options: const {
              'rent': 'Rent',
              'houses': 'Houses',
              'owners': 'Owner accounts',
              'history': 'History',
            },
            value: view,
            onPick: (value) => setState(() => view = value),
          ),
          const SizedBox(height: 16),
          ...switch (view) {
            'houses' => _houses(page),
            'owners' => _owners(page),
            'history' => _history(page),
            _ => _rent(page),
          },
        ],
      ],
    );
  }

  Widget _switch(RentData page) {
    final config = page.child('config');
    final on = config.flag('enabled');
    Future<void> set({bool? enabled, bool? links}) async {
      final note = await askRentText(
        context,
        'Change this setting?',
        links == true
            ? 'Only after a real test payment worked with a personal UPI ID.'
            : enabled == true
            ? 'Tenants can then pay owners directly from the app.'
            : 'Tenants cannot start new payments. Payments already sent can still be confirmed.',
        'Reason',
      );
      if (note != null) {
        await run('AdminSettings', {
          'enabled': enabled ?? on,
          'personalLinks': links ?? config.flag('personalLinks'),
          'note': note,
        });
      }
    }

    return OnbCard(
      child: Column(
        children: [
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(
              on ? 'Direct rent is on' : 'Direct rent is off',
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
            ),
            subtitle: const Text(
              'Rent goes from the tenant to the owner. It is not TrustKeyper money.',
            ),
            value: on,
            onChanged: busy ? null : (value) => set(enabled: value),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Open UPI apps for personal UPI IDs too'),
            subtitle: const Text(
              'Keep off. UPI apps usually refuse this for personal UPI IDs.',
            ),
            value: config.flag('personalLinks'),
            onChanged: busy ? null : (value) => set(links: value),
          ),
        ],
      ),
    );
  }

  // ------------------------------------------------------------------- rent

  Widget _pick(
    String label,
    String value,
    Map<String, String> options,
    ValueChanged<String> pick,
  ) => SizedBox(
    width: 250,
    child: DropdownButtonFormField<String>(
      key: ValueKey('$label-$value-${options.length}'),
      initialValue: options.containsKey(value) ? value : '',
      isExpanded: true,
      decoration: InputDecoration(
        labelText: label,
        border: const OutlineInputBorder(),
        filled: true,
        fillColor: Colors.white,
      ),
      items: [
        const DropdownMenuItem(value: '', child: Text('All')),
        for (final option in options.entries)
          DropdownMenuItem(
            value: option.key,
            child: Text(option.value, overflow: TextOverflow.ellipsis),
          ),
      ],
      onChanged: (picked) => setState(() => pick(picked ?? '')),
    ),
  );

  List<Widget> _rent(RentData page) {
    final all = page.rows('invoices');
    final months = {for (final row in all) row.text('month')}.toList()
      ..sort((a, b) => b.compareTo(a));
    final shown = all.where((row) {
      if (house.isNotEmpty && row.text('leaseId') != house ||
          owner.isNotEmpty && row.text('ownerPhone') != owner ||
          month.isNotEmpty && row.text('month') != month) {
        return false;
      }
      return true;
    }).toList();
    final picked = shown
        .where(
          (row) => switch (status) {
            'problem' => row.words('problems').isNotEmpty,
            'waiting' => row.amount('awaitingPaise') > 0,
            'paid' => row.text('state') == 'paid',
            'due' => row.amount('leftPaise') > 0,
            _ => true,
          },
        )
        .toList();
    int total(String key) => shown.fold(0, (sum, row) => sum + row.amount(key));
    return [
      Wrap(
        spacing: 12,
        runSpacing: 14,
        children: [
          _pick('House', house, {
            for (final row in page.rows('leases'))
              row.text('id'): row.text('title'),
          }, (value) => house = value),
          _pick('Owner', owner, {
            for (final row in all) row.text('ownerPhone'): row.text('ownerName'),
          }, (value) => owner = value),
          _pick('Month', month, {
            for (final value in months) value: rentMonth(value),
          }, (value) => month = value),
        ],
      ),
      const SizedBox(height: 14),
      OnbCard(
        child: Column(
          children: [
            OnbKeyValue('Total rent', rentMoney(total('amountPaise'))),
            OnbKeyValue(
              'Confirmed',
              rentMoney(total('confirmedPaise')),
            ),
            OnbKeyValue(
              'Waiting to be confirmed',
              rentMoney(total('awaitingPaise')),
            ),
            OnbKeyValue(
              'Not received',
              rentMoney(total('disputedPaise')),
            ),
            OnbKeyValue(
              'Left to pay',
              rentMoney(total('leftPaise')),
              last: true,
            ),
          ],
        ),
      ),
      const SizedBox(height: 14),
      RentChoice(
        options: {
          'all': 'All',
          'problem':
              'Needs help · ${shown.where((row) => row.words('problems').isNotEmpty).length}',
          'waiting': 'Waiting',
          'due': 'To pay',
          'paid': 'Paid',
        },
        value: status,
        onPick: (value) => setState(() => status = value),
      ),
      const SizedBox(height: 14),
      if (picked.isEmpty) const Text('Nothing here.'),
      for (final row in picked)
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: _month(row),
        ),
    ];
  }

  Widget _month(RentData row) {
    final (label, tone) = rentState(row);
    return OnbCard(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Align(alignment: Alignment.centerLeft, child: OnbPill(label, tone)),
          const SizedBox(height: 8),
          Text(
            '${rentMoney(row.amount('amountPaise'))} · ${rentMonth(row.text('month'))}',
            style: const TextStyle(
              fontSize: 19,
              fontWeight: FontWeight.w700,
              color: AppColors.heading,
            ),
          ),
          Text(
            '${row.text('title')}\n${row.text('kind') == 'fee' ? 'For' : 'Owner:'} ${row.text('ownerName')} · due ${rentDay(row.text('dueDate'))}'
            '${row.text('payTo').isEmpty ? '' : '\nGoes to ${row.text('payTo')}'}',
          ),
          for (final problem in row.words('problems'))
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: OnbBanner(
                _problems[problem] ?? problem,
                kind: 'need',
                icon: Icons.report_problem_outlined,
              ),
            ),
          for (final attempt in row.rows('attempts'))
            _payment(attempt, ours: row.text('kind') == 'fee'),
        ],
      ),
    );
  }

  /// [ours] is TrustKeyper's own part: the office looks in our account.
  Widget _payment(RentData attempt, {required bool ours}) {
    final state = attempt.text('state');
    final (label, tone) = rentAttemptState(attempt);
    final reference = attempt.text('bankReference');
    return Container(
      margin: const EdgeInsets.only(top: 12),
      padding: const EdgeInsets.only(top: 12),
      decoration: const BoxDecoration(
        border: Border(top: BorderSide(color: AppColors.border)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            spacing: 10,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(
                rentMoney(
                  state == 'confirmed'
                      ? attempt.amount('receivedPaise')
                      : attempt.amount('amountPaise'),
                ),
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              OnbPill(label, tone),
            ],
          ),
          Text(
            '${attempt.text('payerName')} · ${rentMethod(attempt)} · ${rentTime(attempt.amount('createdAtMs'))}\n'
            '${reference.isEmpty ? 'No bank reference' : 'Bank reference $reference'} · ${attempt.text('reference')}',
          ),
          Wrap(
            spacing: 4,
            children: [
              if (ours && ['awaiting', 'disputed'].contains(state))
                _act('It came to our account', attempt, 'received'),
              if (ours && state == 'awaiting')
                _act('It did not come', attempt, 'not_received'),
              if (!ours && state == 'disputed')
                _act('Ask the owner again', attempt, 'ask_again'),
              if (['initiated', 'awaiting', 'disputed'].contains(state))
                _act('Was not paid', attempt, 'not_paid'),
              if (!ours && state != 'confirmed' && state != 'initiated')
                TextButton(
                  onPressed: busy ? null : () => _ownerSaid(attempt),
                  child: const Text('Owner told us it came'),
                ),
              if (state == 'confirmed') _act('Undo', attempt, 'undo'),
            ],
          ),
        ],
      ),
    );
  }

  Widget _act(String label, RentData attempt, String action) => TextButton(
    onPressed: busy
        ? null
        : () async {
            final note = await askRentText(
              context,
              '$label?',
              'Everyone in this payment sees the new status.',
              'What did you check?',
            );
            if (note != null) {
              await run('AdminSortPayment', {
                'attemptId': attempt.text('id'),
                'action': action,
                'note': note,
              });
            }
          },
    child: Text(label),
  );

  Future<void> _ownerSaid(RentData attempt) async {
    final values = await _form(
      'Owner told us it came',
      'This is shown as "owner told TrustKeyper", not as confirmed by the owner.',
      {
        'amount': 'Amount the owner got, in rupees',
        'reference': 'Bank reference',
        'note': 'Who told you, and when?',
      },
      initial: {'reference': attempt.text('bankReference')},
      ready: (v) => rentPaise(v['amount']!) != null && v['note']!.length >= 10,
    );
    if (values != null) {
      await run('AdminSortPayment', {
        'attemptId': attempt.text('id'),
        'action': 'owner_said',
        'amountPaise': rentPaise(values['amount']!),
        'bankReference': values['reference'],
        'note': values['note'],
      });
    }
  }

  Future<Map<String, String>?> _form(
    String title,
    String info,
    Map<String, String> fields, {
    Map<String, String> initial = const {},
    required bool Function(Map<String, String> values) ready,
  }) {
    final values = {for (final key in fields.keys) key: initial[key] ?? ''};
    return showDialog<Map<String, String>>(
      context: context,
      builder: (dialog) => StatefulBuilder(
        builder: (dialog, update) => AlertDialog(
          scrollable: true,
          backgroundColor: Colors.white,
          title: Text(title),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(info),
              for (final field in fields.entries)
                TextFormField(
                  key: ValueKey('form-${field.key}'),
                  initialValue: values[field.key],
                  decoration: InputDecoration(labelText: field.value),
                  onChanged: (text) =>
                      update(() => values[field.key] = text.trim()),
                ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialog),
              child: const Text('Cancel'),
            ),
            TextButton(
              onPressed: ready(values)
                  ? () => Navigator.pop(dialog, values)
                  : null,
              child: const Text('Confirm'),
            ),
          ],
        ),
      ),
    );
  }

  // ----------------------------------------------------------------- houses

  Future<void> _editHouse(RentData start, {bool saved = false}) async {
    final result = await Navigator.of(context).push<RentData>(
      MaterialPageRoute(
        builder: (_) => RentHouseForm(
          start: start,
          saved: saved,
          onSave: (values) => widget.gateway.call('AdminSaveHome', values),
        ),
      ),
    );
    if (result == null || !mounted) return;
    await load();
    final missing = result.words('ownersWithoutDetails');
    if (!mounted) return;
    say(
      missing.isNotEmpty
          ? 'Saved. Now add the payment details of ${missing.join(' and ')}.'
          : result.amount('keptMonths') > 0
          ? 'Saved. ${result.amount('keptMonths')} months with a payment stay as they were.'
          : 'Saved',
    );
  }

  List<Widget> _houses(RentData page) => [
    PrimaryButton(
      label: 'Add a house',
      icon: Icons.add,
      iconBeforeLabel: true,
      onPressed: busy ? null : () => _editHouse(RentData(const {})),
    ),
    const SizedBox(height: 14),
    if (page.rows('homesToAdd').isNotEmpty) ...[
      const Text(
        'Agreed in the app, rent not set up yet',
        style: TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
      ),
      for (final row in page.rows('homesToAdd'))
        OnbRow(
          icon: Icons.add_home_outlined,
          title: row.text('title'),
          subtitle: rentMoney(row.amount('rentPaise')),
          onTap: busy ? null : () => _editHouse(row),
        ),
      const SizedBox(height: 14),
    ],
    for (final row in page.rows('leases'))
      Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: OnbCard(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                row.text('title'),
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w600,
                  color: AppColors.heading,
                ),
              ),
              Text(
                'Tenant: ${row.rows('tenants').map((p) => p.text('name')).join(', ')}\n'
                'Rent on day ${row.amount('dueDay')} · until ${rentDay(row.text('endDate'))}',
              ),
              for (final share in row.rows('shares'))
                Text(
                  '${share.text('ownerName')} gets ${rentMoney(share.amount('amountPaise'))}'
                  '${share.text('payeeId').isEmpty ? ' · payment details missing' : ''}',
                ),
              if (row.text('state') == 'ended')
                const OnbPill('Ended', 'mute')
              else
                Wrap(
                  children: [
                    TextButton(
                      onPressed: busy
                          ? null
                          : () => _editHouse(row, saved: true),
                      child: const Text('Change'),
                    ),
                    TextButton(
                      onPressed: busy
                          ? null
                          : () async {
                              final note = await askRentText(
                                context,
                                'End this rent?',
                                'No new months are added. Old months stay.',
                                'Reason',
                              );
                              if (note != null) {
                                await run('AdminEndHome', {
                                  'leaseId': row.text('id'),
                                  'note': note,
                                });
                              }
                            },
                      child: const Text('End'),
                    ),
                  ],
                ),
            ],
          ),
        ),
      ),
  ];

  // --------------------------------------------------------- owner accounts

  List<Widget> _owners(RentData page) {
    final owners = <String, String>{
      for (final row in page.rows('payees'))
        row.text('ownerPhone'): row.text('ownerName'),
      for (final row in page.rows('leases'))
        for (final person in row.rows('owners'))
          person.text('phone'): person.text('name'),
      for (final row in page.rows('leases'))
        for (final share in row.rows('shares'))
          if (share.text('ownerPhone') == rentUs) rentUs: 'TrustKeyper',
    };
    return [
      if (owners.isEmpty) const Text('Add a house first. Its owners show here.'),
      for (final person in owners.entries) ...[
        Text(
          person.key == rentUs ? person.value : '${person.value} · ${person.key}',
          style: const TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.w600,
            color: AppColors.heading,
          ),
        ),
        const SizedBox(height: 8),
        for (final payee in page.rows('payees'))
          if (payee.text('ownerPhone') == person.key &&
              payee.text('state') != 'refused')
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: _payee(page, payee),
            ),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: busy ? null : () => _addPayee(person.key, person.value),
            icon: const Icon(Icons.add),
            label: const Text('Add UPI ID, QR or bank'),
          ),
        ),
        const SizedBox(height: 22),
      ],
    ];
  }

  Future<void> _addPayee(String phone, String name) async {
    final saved = await Navigator.of(context).push<bool>(
      MaterialPageRoute(
        builder: (_) => PayeeForm(
          ownerName: name,
          office: true,
          onSave: (details) => widget.gateway.call('AdminAddPayee', {
            ...details,
            'ownerPhone': phone,
            'ownerName': name,
          }),
        ),
      ),
    );
    if (saved == true) await load();
  }

  Widget _payee(RentData page, RentData payee) {
    final houses = [
      for (final row in page.rows('leases'))
        if (row.text('state') == 'active' &&
            row
                .rows('shares')
                .any((s) => s.text('ownerPhone') == payee.text('ownerPhone')))
          row,
    ];
    final used = [
      for (final row in houses)
        if (row
            .rows('shares')
            .any((s) => s.text('payeeId') == payee.text('id')))
          row.text('title'),
    ];
    final state = payee.text('state');
    final check = payee.child('check');
    final (label, tone) = switch (state) {
      'active' => (
        'Checked by ${check.text('byName')} · not bank-verified',
        'ok',
      ),
      'stopped' => ('Stopped', 'need'),
      _ => ('Needs a check', 'wait'),
    };
    return RentLockPanel(
      note: 'For admins, this owner and the tenants who pay this rent.',
      children: [
        Align(alignment: Alignment.centerLeft, child: OnbPill(label, tone)),
        const SizedBox(height: 8),
        Text(
          '${payee.text('name')}\n${payee.text('type') == 'bank' ? '${payee.child('bank').text('number')} · ${payee.child('bank').text('ifsc')}' : payee.text('upiId')}',
          style: const TextStyle(
            fontSize: 17,
            height: 24 / 17,
            fontWeight: FontWeight.w600,
            color: AppColors.heading,
          ),
        ),
        Text(
          [
            if (payee.text('type') == 'upi')
              payee.text('upiKind') == 'business'
                  ? 'Business UPI ID'
                  : 'Personal UPI ID',
            if (payee.text('accountKind') != 'resident')
              '${payee.text('accountKind').toUpperCase()} account',
            if (payee.flag('fromQr')) 'read from a QR code',
            used.isEmpty ? 'not used for a house' : 'used for ${used.join(', ')}',
          ].join(' · '),
        ),
        if (payee.text('ownerAnswer') == 'yes')
          const Text('The owner agreed in the app.'),
        if (payee.text('ownerAnswer') == 'no')
          OnbBanner(
            'The owner says this is wrong: ${payee.text('answerNote')}',
            kind: 'need',
            icon: Icons.report_problem_outlined,
          ),
        Wrap(
          spacing: 8,
          children: [
            if (state != 'active')
              TextButton(
                onPressed: busy ? null : () => _approve(payee),
                child: const Text('Check and approve'),
              ),
            if (state == 'active' && houses.isNotEmpty)
              TextButton(
                onPressed: busy ? null : () => _use(payee, houses),
                child: const Text('Choose houses'),
              ),
            if (state != 'stopped')
              TextButton(
                onPressed: busy
                    ? null
                    : () async {
                        final note = await askRentText(
                          context,
                          state == 'active' ? 'Stop these details?' : 'Refuse?',
                          'Tenants cannot pay to them.',
                          'Reason',
                        );
                        if (note != null) {
                          await run('AdminCheckPayee', {
                            'payeeId': payee.text('id'),
                            'approve': false,
                            'note': note,
                          });
                        }
                      },
                style: TextButton.styleFrom(foregroundColor: AppColors.error),
                child: Text(state == 'active' ? 'Stop' : 'Refuse'),
              ),
          ],
        ),
      ],
    );
  }

  Future<void> _approve(RentData payee) async {
    final other =
        payee.text('name').toLowerCase() !=
        payee.text('ownerName').toLowerCase();
    final nri = payee.text('accountKind') != 'resident';
    String how = '', name = '', note = '';
    bool otherOk = false, nriOk = false;
    final yes = await showDialog<bool>(
      context: context,
      builder: (dialog) => StatefulBuilder(
        builder: (dialog, update) => AlertDialog(
          scrollable: true,
          backgroundColor: Colors.white,
          title: const Text('Is this really the owner\'s account?'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'A correct-looking UPI ID does not prove who owns it. Say how you checked.',
              ),
              const SizedBox(height: 12),
              RentChoice(
                options: _checks,
                value: how,
                onPick: (value) => update(() => how = value),
              ),
              TextField(
                key: const ValueKey('check-name'),
                decoration: const InputDecoration(
                  labelText: 'Type the account name you saw',
                ),
                onChanged: (text) => update(() => name = text.trim()),
              ),
              TextField(
                key: const ValueKey('check-note'),
                decoration: const InputDecoration(labelText: 'Short note'),
                onChanged: (text) => update(() => note = text.trim()),
              ),
              if (other)
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  value: otherOk,
                  onChanged: (value) => update(() => otherOk = value == true),
                  title: Text(
                    'This account is not in ${payee.text('ownerName')}\'s name. The owner asked for it.',
                  ),
                ),
              if (nri)
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  value: nriOk,
                  onChanged: (value) => update(() => nriOk = value == true),
                  title: const Text(
                    'The owner\'s CA confirmed the NRI bank rules and tax deduction.',
                  ),
                ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialog, false),
              child: const Text('Cancel'),
            ),
            TextButton(
              onPressed:
                  how.isEmpty ||
                      name.length < 3 ||
                      note.length < 3 ||
                      other && !otherOk ||
                      nri && !nriOk
                  ? null
                  : () => Navigator.pop(dialog, true),
              child: const Text('Approve'),
            ),
          ],
        ),
      ),
    );
    if (yes == true) {
      await run('AdminCheckPayee', {
        'payeeId': payee.text('id'),
        'approve': true,
        'how': how,
        'confirmName': name,
        'note': note,
        'otherNameOk': otherOk,
        'nriOk': nriOk,
      });
    }
  }

  Future<void> _use(RentData payee, List<RentData> houses) async {
    final picked = <String>{};
    bool move = false;
    final yes = await showDialog<bool>(
      context: context,
      builder: (dialog) => StatefulBuilder(
        builder: (dialog, update) => AlertDialog(
          scrollable: true,
          backgroundColor: Colors.white,
          title: Text('Send rent to ${payee.text('name')}'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text('${payee.text('summary')}\nFor new months of these houses:'),
              for (final row in houses)
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  value: picked.contains(row.text('id')),
                  onChanged: (value) => update(
                    () => value == true
                        ? picked.add(row.text('id'))
                        : picked.remove(row.text('id')),
                  ),
                  title: Text(row.text('title')),
                ),
              const Divider(),
              CheckboxListTile(
                contentPadding: EdgeInsets.zero,
                value: move,
                onChanged: (value) => update(() => move = value == true),
                title: const Text('Also change months not paid yet'),
                subtitle: const Text(
                  'The tenant sees a warning that the details changed.',
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialog, false),
              child: const Text('Cancel'),
            ),
            TextButton(
              onPressed: picked.isEmpty
                  ? null
                  : () => Navigator.pop(dialog, true),
              child: const Text('Confirm the change'),
            ),
          ],
        ),
      ),
    );
    if (yes != true) return;
    final result = await run('AdminUsePayee', {
      'payeeId': payee.text('id'),
      'leaseIds': picked.toList(),
      'moveUnpaid': move,
      'confirm': true,
    });
    if (result != null && result.amount('keptMonths') > 0 && mounted) {
      say(
        '${result.amount('keptMonths')} months stay with the old details, because a payment is on its way.',
      );
    }
  }

  List<Widget> _history(RentData page) => [
    if (page.rows('history').isEmpty) const Text('Nothing yet.'),
    for (final row in page.rows('history'))
      OnbRow(
        icon: Icons.history,
        tone: 'mute',
        title:
            '${row.text('action').replaceAll('_', ' ')}${row.amount('amountPaise') > 0 ? ' · ${rentMoney(row.amount('amountPaise'))}' : ''}',
        subtitle: [
          '${rentTime(row.amount('atMs'))} · ${row.text('byRole')} ${row.text('byName')}'
              .trim(),
          if (row.text('title').isNotEmpty)
            '${row.text('title')} ${rentMonth(row.text('month'))}',
          if (row.text('detail').isNotEmpty) row.text('detail'),
        ].join('\n'),
      ),
  ];
}

/// Who lives where, who gets how much, and when. One owner or several.
class RentHouseForm extends StatefulWidget {
  const RentHouseForm({
    required this.start,
    required this.onSave,
    this.saved = false,
    super.key,
  });
  final RentData start;
  final bool saved;
  final Future<RentData> Function(Map<String, dynamic> values) onSave;

  @override
  State<RentHouseForm> createState() => _RentHouseFormState();
}

class _Person {
  _Person([String name = '', String phone = '', String amount = ''])
    : name = TextEditingController(text: name),
      phone = TextEditingController(text: phone),
      amount = TextEditingController(text: amount);
  final TextEditingController name, phone, amount;
  void dispose() {
    name.dispose();
    phone.dispose();
    amount.dispose();
  }
}

class _RentHouseFormState extends State<RentHouseForm> {
  final request = rentRequestId();
  late final title = TextEditingController(text: widget.start.text('title'));
  late final due = TextEditingController(
    text: '${widget.start.data['dueDay'] ?? 5}',
  );
  late final List<_Person> owners, tenants;

  /// What TrustKeyper itself gets from this total, if anything.
  late final ours = TextEditingController(
    text: _rupees(
      widget.start
              .rows('shares')
              .where((s) => s.text('ownerPhone') == rentUs)
              .firstOrNull
              ?.amount('amountPaise') ??
          0,
    ),
  );
  DateTime? from, to;

  /// The first month paid through the app. Earlier rent was paid another way.
  late String first = _month(0);
  String? error;
  bool busy = false;

  String _rupees(int paise) =>
      paise <= 0 ? '' : (paise / 100).toStringAsFixed(paise % 100 == 0 ? 0 : 2);

  @override
  void initState() {
    super.initState();
    final data = widget.start;
    final shares = data.rows('shares'), people = data.rows('owners');
    owners = [
      for (final (index, row) in people.indexed)
        _Person(
          row.text('name'),
          row.text('phone'),
          _rupees(
            shares.isEmpty
                ? (index == 0 ? data.amount('rentPaise') : 0)
                : shares
                          .where(
                            (s) => s.text('ownerPhone') == row.text('phone'),
                          )
                          .firstOrNull
                          ?.amount('amountPaise') ??
                      0,
          ),
        ),
      if (people.isEmpty) _Person(),
    ];
    tenants = [
      for (final row in data.rows('tenants'))
        _Person(row.text('name'), row.text('phone')),
      if (data.rows('tenants').isEmpty) _Person(),
    ];
    from = DateTime.tryParse(data.text('startDate'));
    to = DateTime.tryParse(data.text('endDate'));
    if (from != null && to == null && data.amount('months') > 0) {
      to = DateTime(from!.year, from!.month + data.amount('months'), from!.day - 1);
    }
  }

  @override
  void dispose() {
    title.dispose();
    due.dispose();
    ours.dispose();
    for (final person in [...owners, ...tenants]) {
      person.dispose();
    }
    super.dispose();
  }

  String _month(int ahead) {
    final now = DateTime.now().toUtc().add(
      const Duration(hours: 5, minutes: 30),
    );
    return _iso(DateTime(now.year, now.month + ahead)).substring(0, 7);
  }

  /// Asked only when the rent is already running this month.
  bool get running =>
      !widget.saved &&
      from != null &&
      _iso(from!).substring(0, 7).compareTo(_month(0)) <= 0;

  String _iso(DateTime day) =>
      '${day.year}-${day.month.toString().padLeft(2, '0')}-${day.day.toString().padLeft(2, '0')}';
  int get total =>
      owners.fold(0, (sum, row) => sum + (rentPaise(row.amount.text) ?? 0)) +
      (rentPaise(ours.text) ?? 0);

  Future<void> save() async {
    if (from == null || to == null || total == 0) {
      setState(() => error = 'Add the rent amount and both dates.');
      return;
    }
    if (owners.any(
      (row) =>
          row.amount.text.trim().isNotEmpty &&
          rentPaise(row.amount.text) == null,
    ) || ours.text.trim().isNotEmpty && rentPaise(ours.text) == null) {
      setState(() => error = 'Check the amounts.');
      return;
    }
    setState(() {
      busy = true;
      error = null;
    });
    Map<String, String> person(_Person row) => {
      'name': row.name.text.trim(),
      'phone': row.phone.text.trim(),
    };
    try {
      final result = await widget.onSave({
        if (widget.saved)
          'leaseId': widget.start.text('id')
        else
          'requestId': request,
        'title': title.text.trim(),
        if (widget.start.text('listingId').isNotEmpty)
          'listingId': widget.start.text('listingId'),
        if (!widget.saved && widget.start.has('source'))
          'source': widget.start.data['source'],
        'owners': owners.map(person).toList(),
        'tenants': tenants.map(person).toList(),
        'rentPaise': total,
        'shares': [
          for (final row in owners)
            if (rentPaise(row.amount.text) != null)
              {
                'ownerPhone': row.phone.text.trim(),
                'amountPaise': rentPaise(row.amount.text),
              },
          if (rentPaise(ours.text) != null)
            {'ownerPhone': rentUs, 'amountPaise': rentPaise(ours.text)},
        ],
        'dueDay': int.tryParse(due.text) ?? 0,
        'startDate': _iso(from!),
        'endDate': _iso(to!),
        if (running) 'firstMonth': first,
      });
      if (mounted) Navigator.pop(context, result);
    } catch (failure) {
      if (mounted) {
        setState(() {
          busy = false;
          error = failure.toString();
        });
      }
    }
  }

  Widget _date(String label, DateTime? value, ValueChanged<DateTime> pick) =>
      OutlinedButton.icon(
        onPressed: () async {
          final day = await showDatePicker(
            context: context,
            initialDate: value ?? DateTime.now(),
            firstDate: DateTime(2020),
            lastDate: DateTime(2045),
          );
          if (day != null && mounted) setState(() => pick(day));
        },
        icon: const Icon(Icons.calendar_today_outlined, size: 18),
        label: Text('$label: ${value == null ? 'choose' : rentDay(_iso(value))}'),
        style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(50)),
      );

  Widget _people(String heading, List<_Person> rows, {required bool money}) =>
      Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SizedBox(height: 22),
          Text(
            heading,
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
          ),
          for (final (index, row) in rows.indexed) ...[
            const SizedBox(height: 12),
            OnbTextField(label: 'Name', controller: row.name),
            const SizedBox(height: 10),
            OnbTextField(
              label: 'Mobile number',
              controller: row.phone,
              keyboard: TextInputType.phone,
            ),
            if (money) ...[
              const SizedBox(height: 10),
              OnbTextField(
                label: 'Gets every month',
                controller: row.amount,
                prefix: '₹ ',
                keyboard: const TextInputType.numberWithOptions(decimal: true),
                onChanged: (_) => setState(() {}),
              ),
            ],
            if (rows.length > 1)
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: () => setState(() => rows.removeAt(index)),
                  child: const Text('Remove'),
                ),
              ),
          ],
          if (rows.length < 5)
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                onPressed: () => setState(() => rows.add(_Person())),
                icon: const Icon(Icons.add),
                label: const Text('Add another person'),
              ),
            ),
        ],
      );

  @override
  Widget build(BuildContext context) => OnbPage(
    title: widget.saved ? 'Change this house' : 'Add a house',
    subtitle: 'The tenant and the owner see this rent when they sign in.',
    onBack: () => Navigator.of(context).maybePop(),
    footer: [
      PrimaryButton(
        label: total > 0 ? 'Save · ${rentMoney(total)} a month' : 'Save',
        loading: busy,
        onPressed: busy ? null : save,
      ),
    ],
    children: [
      if (error != null) ...[
        OnbBanner(error!, kind: 'need', icon: Icons.error_outline),
        const SizedBox(height: 14),
      ],
      if (widget.saved)
        const Padding(
          padding: EdgeInsets.only(bottom: 14),
          child: OnbBanner(
            'Months that already have a payment stay as they are.',
            kind: 'info',
            icon: Icons.info_outline,
          ),
        ),
      OnbTextField(label: 'House name', controller: title),
      _people('Who gets the rent', owners, money: true),
      const SizedBox(height: 22),
      OnbTextField(
        key: const ValueKey('rent-ours'),
        label: 'TrustKeyper gets every month (optional)',
        controller: ours,
        prefix: '₹ ',
        keyboard: const TextInputType.numberWithOptions(decimal: true),
        onChanged: (_) => setState(() {}),
      ),
      _people('Who pays the rent', tenants, money: false),
      const SizedBox(height: 22),
      OnbTextField(
        label: 'Rent day of the month, 1 to 28',
        controller: due,
        keyboard: TextInputType.number,
        formatters: [FilteringTextInputFormatter.digitsOnly],
      ),
      const SizedBox(height: 12),
      _date('Rent starts', from, (day) => from = day),
      const SizedBox(height: 10),
      _date('Rent ends', to, (day) => to = day),
      if (running) ...[
        const SizedBox(height: 18),
        const Text('First month to pay in the app'),
        const SizedBox(height: 8),
        RentChoice(
          options: {
            for (final ahead in [0, 1]) _month(ahead): rentMonth(_month(ahead)),
          },
          value: first,
          onPick: (value) => setState(() => first = value),
        ),
      ],
    ],
  );
}
