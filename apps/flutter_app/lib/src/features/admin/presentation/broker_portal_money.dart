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
            _wrap([_title(_cash(r.paidPaise)), _stage(r.stage)]),
          ],
          tap: r.id.isEmpty
              ? null
              : () {
                  tkHideKeyboard();
                  change(() {
                    receipt = r.id;
                  });
                  refresh();
                },
        ),
      ],
    ];
  }

  List<Widget Function()> _receipt(MoneyRow r) {
    final sent = r.stage == 'sent';
    final moving = sent || r.stage == 'moving';
    final done =
        r.visitStatus == 'done' ||
        (r.purpose == 'visit' &&
            [
              'ready',
              'moving',
              'sent',
              'checking',
              'failed',
            ].contains(r.stage));
    return [
      () => _card([
        Text('${_name(r.customerName)} →'),
        _person(r.brokerUid, r.brokerName),
        Text(r.home),
        Text(_when(r.atMs)),
        _stage(r.stage),
      ]),
      () => _card([
        Text('Customer paid ${_cash(r.paidPaise)}'),
        Text('− Bank fee ${_cash(r.feePaise)}'),
        Text('− Returned to customer ${_cash(r.returnedPaise)}'),
        // Below zero when TrustKeyper paid the bank fee itself.
        if ((r.keptPaise ?? 0) < 0)
          Text('+ TrustKeyper added ${_cash(-r.keptPaise!)}')
        else
          Text('− TrustKeyper keeps ${_cash(r.keptPaise)}'),
        const Divider(),
        if (r.commissionPaise != null && r.commissionBps != null)
          Text(
            'TrustKeyper commission (${_rate(r.commissionBps)}) · ${_cash(r.commissionPaise)}',
          ),
        if (r.brokerShareBps != null)
          Text('Broker share of TrustKeyper’s fee · ${_rate(r.brokerShareBps)}'),
        _title('Broker gets ${_cash(r.brokerGetsPaise)}'),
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
            Text(line.role == 'owner' ? 'Owner' : 'Broker'),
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
