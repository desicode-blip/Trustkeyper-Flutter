part of 'broker_portal_screen.dart';

const _stages = {
  'visit_waiting': 'Waiting for visit',
  'ready': 'Getting ready',
  'paused': 'Paused',
  'moving': 'On the way',
  'checking': 'Checking with bank',
  'failed': 'Failed',
  'sent': 'In bank',
  'returning': 'Returning',
  'return_failed': 'Return failed',
  'returned': 'Refunded',
  'no_payout': 'Nothing to send',
};
Widget _stage(String stage) {
  final done = ['sent', 'returned', 'no_payout'].contains(stage);
  final bad = ['failed', 'return_failed'].contains(stage);
  final check =
      ['paused', 'checking'].contains(stage) || !_stages.containsKey(stage);
  return _tag(
    _stages[stage] ?? 'Check details',
    done
        ? Icons.check_circle
        : bad
        ? Icons.error
        : check
        ? Icons.warning
        : Icons.schedule,
    done
        ? AppColors.success
        : bad
        ? AppColors.error
        : check
        ? AppColors.warning
        : AppColors.primary,
  );
}

extension _Money on _Portal {
  List<Widget Function()> _moneyPage(Overview d) => [
    () => _moneySummary(d),
    ..._money(d.money, searchable: true),
  ];

  List<Widget Function()> _money(
    List<MoneyRow> source, {
    bool searchable = false,
  }) {
    final rows =
        source
            .where(
              (r) =>
                  !searchable ||
                  ('${r.customerName} ${r.brokerName} ${r.home} ${r.paymentId} ${r.orderId} ${r.invoiceId} ${r.refundId} ${_find(r.brokerUid)?.phone}'
                          .toLowerCase()
                          .contains(query) &&
                      (switch (filter) {
                        'Waiting' => [
                          'visit_waiting',
                          'ready',
                          'paused',
                          'moving',
                          'checking',
                          'failed',
                        ].contains(r.stage),
                        'Sent' => r.stage == 'sent',
                        'Refunded' =>
                          r.stage == 'returned' || r.returnedPaise > 0,
                        'Problem' =>
                          [
                                'failed',
                                'return_failed',
                                'checking',
                                'paused',
                              ].contains(r.stage) ||
                              data!.problems.any(
                                (p) => !p.sorted && p.moneyId == r.id,
                              ),
                        _ => true,
                      })),
            )
            .toList()
          ..sort((a, b) => b.atMs.compareTo(a.atMs));
    return [
      if (searchable)
        () => _filters([
          'All',
          'Waiting',
          'Sent',
          'Refunded',
          'Problem',
        ], 'Search payments'),
      if (rows.isEmpty) () => const Text('No payments found'),
      for (final (i, r) in rows.indexed) ...[
        if (i == 0 || _day(rows[i - 1].atMs) != _day(r.atMs))
          () => _title(_day(r.atMs)),
        () => _card(
          [
            _wrap([
              Text('${_name(r.customerName)} →'),
              _person(r.brokerUid, r.brokerName),
            ]),
            Text(r.home),
            if (r.brokerAbsence == 'reported')
              _tag('Review agent no-show', Icons.report_outlined),
            if (r.penaltyAppliedPaise > 0)
              _tag('Free visit · ₹0 to agent', Icons.info_outline),
            _wrap([_title(_cash(r.paidPaise)), _stage(r.stage)]),
          ],
          tap: r.id.isEmpty
              ? null
              : () {
                  tkHideKeyboard();
                  trail.add(here);
                  change(() {
                    receipt = r.id;
                  });
                },
        ),
      ],
    ];
  }

  Future<void> _reviewAbsence(MoneyRow r, bool confirm) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(
          confirm ? 'Confirm agent no-show?' : 'Dismiss this report?',
        ),
        content: Text(
          confirm
              ? 'After verifying the absence, request a full ${_cash(r.paidPaise)} refund. The agent earns ₹0 now and owes one free paid visit. This cannot be undone.'
              : 'The booking will reopen for code confirmation. No refund or penalty will be applied.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Go back'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(confirm ? 'Confirm and refund' : 'Dismiss report'),
          ),
        ],
      ),
    );
    if (ok == true && mounted)
      await run(() => api.reviewAbsence(r.id, confirm));
  }

  List<Widget Function()> _receipt(MoneyRow r) {
    final sent = r.stage == 'sent';
    final moving = sent || r.stage == 'moving';
    final done = r.visitStatus == 'done';
    return [
      () => _card([
        Text('${_name(r.customerName)} →'),
        _person(r.brokerUid, r.brokerName),
        Text(r.home),
        Text(_when(r.atMs)),
        _stage(r.stage),
      ]),
      if (r.brokerAbsence == 'reported')
        () => _card([
          _title('Tenant reported an agent no-show'),
          const Text(
            'Check with both parties before deciding. Code confirmation is paused.',
          ),
          // The live app has no server step for this decision yet.
          if (data?.mode == 'live')
            const Text(
              'This cannot be decided here yet. Ask the TrustKeyper tech team.',
            )
          else
            _wrap([
              OutlinedButton(
                onPressed: () => _reviewAbsence(r, false),
                child: const Text('Dismiss report'),
              ),
              FilledButton(
                onPressed: () => _reviewAbsence(r, true),
                child: const Text('Confirm absence'),
              ),
            ]),
        ]),
      () => _card([
        if (r.penaltyAppliedPaise > 0)
          const Text(
            'Free visit after agent cancellation. TrustKeyper keeps the full fee before costs.',
          ),
        Text('Customer paid ${_cash(r.paidPaise)}'),
        Text('− Bank fee ${_cash(r.feePaise)}'),
        Text(
          '− ${switch (r.refundStatus) {
            'pending' => 'Refund pending',
            'failed' => 'Refund failed · review',
            _ => 'Returned to customer',
          }} ${_cash(r.returnedPaise)}',
        ),
        // Below zero when TrustKeyper paid the bank fee itself.
        if ((r.keptPaise ?? 0) < 0)
          Text('+ TrustKeyper added ${_cash(-r.keptPaise!)}')
        else
          Text('− TrustKeyper keeps ${_cash(r.keptPaise)}'),
        const Divider(),
        if (r.commissionPaise != null && r.commissionBps != null)
          Text(
            r.purpose == 'visit'
                ? 'TrustKeyper before costs · ${_cash(r.commissionPaise)}'
                : 'TrustKeyper commission (${_rate(r.commissionBps)}) · ${_cash(r.commissionPaise)}',
          ),
        if (r.brokerShareBps != null)
          Text('Agent share of TrustKeyper’s fee · ${_rate(r.brokerShareBps)}'),
        _title('Agent gets ${_cash(r.brokerGetsPaise)}'),
      ]),
      () => _card([
        _wrap([
          for (final step in [
            ('Paid', r.paidPaise > 0),
            if (r.purpose == 'visit') ('Visit done', done),
            ('Sent', moving),
            ('In bank', sent),
          ])
            _tag(
              step.$1,
              step.$2 ? Icons.check_circle : Icons.radio_button_unchecked,
              step.$2 ? AppColors.success : AppColors.muted,
            ),
        ]),
      ]),
      for (final line in r.payouts)
        () => _card([
          _wrap([
            Text(line.role == 'owner' ? 'Owner' : 'Agent'),
            if (line.role == 'broker')
              _badge(
                _find(line.toUid.isEmpty ? r.brokerUid : line.toUid)?.kind,
              ),
            Text(_cash(line.amountPaise)),
            _stage(line.stage),
          ]),
        ]),
      () => _card([
        ExpansionTile(
          tilePadding: EdgeInsets.zero,
          title: const Text('Payment IDs'),
          children: [
            for (final pair in [
              ('Payment', r.paymentId),
              ('Order', r.orderId),
              ('Invoice', r.invoiceId),
              ('Refund', r.refundId),
            ])
              if (pair.$2.isNotEmpty)
                Row(
                  children: [
                    Expanded(child: SelectableText('${pair.$1} · ${pair.$2}')),
                    IconButton(
                      tooltip: 'Copy',
                      onPressed: () => run(() async {
                        await Clipboard.setData(ClipboardData(text: pair.$2));
                        tell('Copied');
                      }, save: false),
                      icon: const Icon(Icons.copy),
                    ),
                  ],
                ),
          ],
        ),
      ]),
    ];
  }
}
