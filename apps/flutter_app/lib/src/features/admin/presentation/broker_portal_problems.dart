part of 'broker_portal_screen.dart';

extension _Problems on _Portal {
  List<Widget Function()> _problems(List<Problem> rows) {
    final grouped = {
      'Act now': <Problem>[],
      'Check': <Problem>[],
      'Sorted': <Problem>[],
    };
    for (final p in rows) {
      grouped[p.sorted
              ? 'Sorted'
              : p.level == 'urgent'
              ? 'Act now'
              : 'Check']!
          .add(p);
    }
    return [
      if (rows.isEmpty)
        () => _card([
          _tag('All good today', Icons.check_circle, AppColors.success),
        ]),
      if (filter != 'All')
        () => _button(
          'All problems',
          () => change(() {
            filter = 'All';
          }),
        ),
      for (final entry in grouped.entries)
        if (entry.value.isNotEmpty &&
            (filter == 'All' || filter == entry.key)) ...[
          if (entry.key == 'Sorted')
            () => _card(
              [
                _tag(
                  'Sorted (${entry.value.length})',
                  sortedOpen ? Icons.expand_less : Icons.expand_more,
                  AppColors.success,
                ),
              ],
              tap: () => change(() {
                sortedOpen = !sortedOpen;
              }),
            )
          else
            () => _tag(
              entry.key,
              entry.key == 'Check' ? Icons.warning : Icons.error,
              entry.key == 'Check' ? AppColors.warning : AppColors.error,
            ),
          if (entry.key != 'Sorted' || sortedOpen)
            for (final p in entry.value) () => _problem(p),
        ],
      if (filter != 'All' && grouped[filter]!.isEmpty)
        () => const Text('Nothing left here'),
    ];
  }

  Widget _problem(Problem p) {
    final b = _find(p.brokerUid);
    final finance = ['retry_payout', 'check_again'].contains(p.action);
    final blocked = finance && !data!.canMoveMoney;
    final label = const {
      'retry_payout': 'Try sending again',
      'check_again': 'Check again',
      'call_broker': 'Call broker',
      'open_broker': 'Open broker',
      'open_money': 'Open payment',
      'check_bank': 'Check bank',
      'open_person': 'Open person',
    }[p.action];
    final ready = finance
        ? p.invoiceId.isNotEmpty &&
              (p.action != 'retry_payout' || p.lineId.isNotEmpty)
        : p.action == 'open_money'
        ? p.moneyId.isNotEmpty
        : p.action == 'open_person'
        ? p.personId.isNotEmpty
        : p.action == 'call_broker'
        ? b?.phone.trim().isNotEmpty == true
        : p.brokerUid.isNotEmpty;
    return _card([
      _title(p.title),
      Text(p.text),
      _person(p.brokerUid, p.brokerName),
      if (p.amountPaise != null) Text(_cash(p.amountPaise)),
      Text(_when(p.sinceMs)),
      if (p.note case final n?) Text('${n.text} · ${n.by} · ${_when(n.atMs)}'),
      if (!p.sorted) ...[
        if (blocked) const Text('Ask Ajay to switch this on for you'),
        _wrap([
          if (label != null && (ready || p.action != 'call_broker'))
            _button(
              label,
              blocked || !ready ? null : () => _act(p, label),
              main: true,
            ),
          _button('Add note', () => _note(p, false)),
          if (p.canSort) _button('Mark as sorted', () => _note(p, true)),
        ]),
      ],
    ]);
  }

  Future<void> _note(Problem p, bool sorted) async {
    final note = await _ask(
      sorted ? 'Mark as sorted' : 'Add note',
      sorted ? 'This moves to Sorted.' : 'Other admins can read this.',
      field: 'Note',
      max: 500,
    );
    if (note != null && mounted) {
      await run(() => api.sortProblem(p.id, p.mark, note, sorted));
    }
  }

  Future<void> _act(Problem p, String title) async {
    switch (p.action) {
      case 'call_broker':
        _contact(_find(p.brokerUid)!.phone);
      case 'open_money':
        go(_At.money, payment: p.moneyId);
      case 'open_person':
        go(
          data?.people.any((x) => x.id == p.personId && x.role == 'owner') ==
                  true
              ? _At.owners
              : _At.tenants,
          someone: p.personId,
        );
      case 'open_broker':
      case 'check_bank':
        go(
          _At.brokers,
          broker: p.brokerUid,
          selected: p.action == 'check_bank' ? _tabs.indexOf('Papers') : 0,
        );
      case 'retry_payout':
      case 'check_again':
        final retry = p.action == 'retry_payout';
        if (await _ask(
                  title,
                  retry
                      ? 'Try sending ${_cash(p.amountPaise)} to ${_name(p.brokerName)} again?'
                      : 'Ask the bank for an update?',
                ) ==
                null ||
            !mounted ||
            data?.canMoveMoney != true) {
          return;
        }
        final id =
            '${DateTime.now().microsecondsSinceEpoch}${Random.secure().nextInt(1 << 30)}';
        await run(
          () => retry
              ? api.retryPayout(p.invoiceId, p.lineId, id)
              : api.checkAgain(p.invoiceId),
        );
    }
  }
}
