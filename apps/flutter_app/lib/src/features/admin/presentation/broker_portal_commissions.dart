part of 'broker_portal_screen.dart';

String _rate(int? bps) => bps == null
    ? 'Standard rules'
    : '${(bps / 100).toStringAsFixed(bps % 100 == 0 ? 0 : 2)}%';

int? _parseRate(String input) {
  final text = input.trim();
  if (!RegExp(r'^\d{1,3}(\.\d{1,2})?$').hasMatch(text)) return null;
  final parts = text.split('.');
  final bps =
      int.parse(parts.first) * 100 +
      (parts.length == 1 ? 0 : int.parse(parts.last.padRight(2, '0')));
  return bps <= 10000 ? bps : null;
}

extension _Commissions on _Portal {
  List<Widget Function()> _commissions(Overview d) {
    final partial = d.truncated.contains('controls');
    final rows = d.brokers
        .where(
          (b) =>
              '${b.name} ${b.phone} ${b.city} ${b.uid}'.toLowerCase().contains(
                query,
              ) &&
              (filter == 'All' || (filter == 'Custom') == b.commissionCustom),
        )
        .toList();
    return [
      () => _card([
        _wrap([
          if (d.mode == 'test') _tag('Test mode', Icons.science_outlined),
          _title('Default rates'),
        ]),
        _summaryRates(d.commissionDefaults),
        const Text(
          'Visit rates are fixed. After the code, the broker earns 95% and TrustKeyper keeps 5% before costs. If the tenant cancels or misses the visit, 10% goes back, 50% goes to the broker and 40% stays with TrustKeyper. A broker cancellation gives a full refund and makes the next completed paid visit free for the broker.',
        ),
        const Text(
          'The broker can receive a share of TrustKeyper’s existing rent fee and consultancy fee. Owner proceeds, deposits, maintenance and repairs stay unchanged.',
        ),
        const Text('These editable rates apply only to new invoices.'),
        _button(
          'Set for all brokers',
          busy || d.commissionRevision == null ? null : () => _editRate(d),
          main: true,
        ),
      ]),
      if (partial)
        () => const Text(
          'Some broker settings could not be loaded. Individual rates are hidden until all settings are available.',
        ),
      if (!partial) ...[
        () => _filters(['All', 'Custom', 'Default'], 'Search brokers'),
        if (rows.isEmpty) () => const Text('No brokers found'),
        for (final b in rows)
          () => _card([
            _wrap([
              _avatar(b.name),
              _title(_name(b.name)),
              _tag(
                b.commissionCustom ? 'Custom' : 'Default',
                Icons.percent_rounded,
              ),
            ]),
            Text(
              [
                b.phone,
                b.city,
                if (b.phone.isEmpty) b.uid,
              ].where((s) => s.isNotEmpty).join(' · '),
            ),
            _wrap([
              _summaryRates(b.commissionRates),
              _button(
                'Edit rate',
                busy || b.uid.isEmpty || d.commissionRevision == null
                    ? null
                    : () => _editRate(d, b),
              ),
            ]),
          ]),
      ],
    ];
  }

  Future<void> _editRate(Overview d, [BrokerRow? b]) async {
    final all = b == null;
    final current = all ? d.commissionDefaults : b.commissionRates;
    final inputs = {
      for (final k in _sources.keys)
        k: _rate(current[k] as int? ?? 0).replaceAll('%', ''),
    };
    bool reset = false, confirmed = false;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, redraw) {
          final valid =
              reset || inputs.values.every((v) => _parseRate(v) != null);
          return AlertDialog(
            scrollable: true,
            title: Text(all ? 'All brokers' : _name(b.name)),
            content: SizedBox(
              width: 510,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text(
                    'Enter 0–100% with up to two decimals. Each preview uses ₹100 of the fee shown.',
                  ),
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(
                      all ? 'Restore standard rules' : 'Use default rates',
                    ),
                    value: reset,
                    onChanged: (v) => redraw(() {
                      reset = v == true;
                      confirmed = false;
                    }),
                  ),
                  if (reset)
                    _summaryRates(all ? {} : d.commissionDefaults)
                  else
                    for (final k in _sources.keys) ...[
                      if (k == 'brokerage')
                        _title('TrustKeyper takes from broker'),
                      if (k == 'rent')
                        _title('Broker receives from TrustKeyper'),
                      const SizedBox(height: 14),
                      TextFormField(
                        key: ValueKey(k),
                        initialValue: inputs[k],
                        keyboardType: const TextInputType.numberWithOptions(
                          decimal: true,
                        ),
                        decoration: InputDecoration(
                          labelText: _sources[k],
                          suffixText: '%',
                          border: const OutlineInputBorder(),
                          errorText: _parseRate(inputs[k]!) == null
                              ? 'Enter a valid percentage'
                              : null,
                        ),
                        onChanged: (s) => redraw(() {
                          inputs[k] = s;
                          confirmed = false;
                        }),
                      ),
                      if (_parseRate(inputs[k]!) case final int rate)
                        Padding(
                          padding: const EdgeInsets.only(top: 5, bottom: 14),
                          child: _preview(k, rate),
                        ),
                    ],
                  const Text(
                    'Owner proceeds stay unchanged. Only the existing rent fee is shared.',
                  ),
                  if (all)
                    const Text(
                      'This replaces every individual rate, including brokers outside this list. New brokers inherit these rates.',
                    ),
                  CheckboxListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Confirm rates for new payments'),
                    value: confirmed,
                    onChanged: valid
                        ? (v) => redraw(() => confirmed = v == true)
                        : null,
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(ctx, false),
                child: const Text('Cancel'),
              ),
              FilledButton(
                onPressed: valid && confirmed
                    ? () => Navigator.pop(ctx, true)
                    : null,
                child: Text(all ? 'Apply to all' : 'Save rate'),
              ),
            ],
          );
        },
      ),
    );
    if (ok != true || !mounted) return;
    await run(
      () => api.saveCommission({
        'scope': all ? 'all' : 'broker',
        if (all) 'confirmAll': true else 'uid': b.uid,
        'revision': d.commissionRevision,
        'rates': reset
            ? null
            : {
                'visit': 500,
                for (final e in inputs.entries) e.key: _parseRate(e.value)!,
              },
      }),
    );
  }
}

const _sources = {
  'brokerage': 'Brokerage',
  'rent': 'Rent fee only',
  'consultancy': 'Consultancy fee',
};
Widget _summaryRates(Json rates) => _wrap([
  for (final e in _sources.entries)
    _tag(
      '${e.value} · ${_rate(rates[e.key] as int? ?? 0)}',
      e.key == 'rent' || e.key == 'consultancy'
          ? Icons.arrow_outward
          : Icons.south_west,
      e.key == 'rent' || e.key == 'consultancy'
          ? AppColors.success
          : AppColors.primary,
    ),
]);

Widget _preview(String source, int rate) {
  final broker = source == 'rent' || source == 'consultancy'
      ? rate
      : 10000 - rate;
  return Text(
    'Broker ${_cash(broker)}  ·  TrustKeyper ${_cash(10000 - broker)}',
  );
}
