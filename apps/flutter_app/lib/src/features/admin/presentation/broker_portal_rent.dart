part of 'broker_portal_screen.dart';

const _longMonths = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];

/// "2027-01" as "January 2027".
String _monthName(String key) {
  final parts = key.split('-');
  final month = parts.length == 2 ? int.tryParse(parts[1]) ?? 0 : 0;
  return month < 1 || month > 12
      ? 'Month unknown'
      : '${_longMonths[month - 1]} ${parts.first}';
}

Widget _rentMark(String state) => switch (state) {
  'paid' => _good('Paid'),
  'part' => _wait('Half paid'),
  'late' => _bad('Not paid'),
  'due' => _info('Due now'),
  _ => _pill('Not needed', AppColors.muted, AppColors.surfaceMuted),
};

extension _Rent on _Portal {
  /// The month [back] months ago.
  String _monthKey(int back) {
    final date = DateTime(now.year, now.month - back);
    return '${date.year}-${date.month.toString().padLeft(2, '0')}';
  }

  Widget _rentSummary(List<RentRow> rents, String key, {VoidCallback? tap}) {
    var asked = 0, came = 0, paid = 0, count = 0;
    for (final r in rents) {
      final m = r.of(key);
      if (m == null) continue;
      count++;
      asked += r.rentRupees;
      if (m.state == 'paid') {
        paid++;
        came += m.amountRupees > 0 ? m.amountRupees : r.rentRupees;
      } else {
        came += m.amountRupees;
      }
    }
    return _card([
      _strong('Rent for ${_monthName(key)}'),
      if (count == 0)
        const Text('No rented homes in this month')
      else ...[
        Text('$paid of $count tenants paid'),
        LinearProgressIndicator(
          value: asked == 0 ? 0 : (came / asked).clamp(0, 1),
          minHeight: 10,
          borderRadius: BorderRadius.circular(8),
          color: AppColors.success,
          backgroundColor: AppColors.errorSoft,
        ),
        Text('${_cash(came * 100)} came of ${_cash(asked * 100)}'),
      ],
    ], tap: tap);
  }

  List<Widget Function()> _rent(Overview d) {
    final key = _monthKey(month);
    const states = {
      'Not paid': ['late', 'due'],
      'Half paid': ['part'],
      'Paid': ['paid'],
    };
    final rows = d.rents
        .where(
          (r) =>
              r.of(key) != null &&
              '${r.tenantName} ${r.ownerName} ${r.brokerName} ${r.home}'
                  .toLowerCase()
                  .contains(query) &&
              (filter == 'All' ||
                  (states[filter] ?? []).contains(r.of(key)!.state)),
        )
        .toList();
    return [
      () => Row(
        children: [
          IconButton(
            tooltip: 'Month before',
            onPressed: month >= 12 ? null : () => change(() => month++),
            icon: const Icon(Icons.chevron_left),
          ),
          Expanded(
            child: Center(
              child: FittedBox(
                fit: BoxFit.scaleDown,
                child: _title(_monthName(key)),
              ),
            ),
          ),
          IconButton(
            tooltip: 'Next month',
            onPressed: month == 0 ? null : () => change(() => month--),
            icon: const Icon(Icons.chevron_right),
          ),
        ],
      ),
      () => _rentSummary(d.rents, key),
      () => _quiet(
        'The broker marks rent in the app. It is not checked with a bank yet.',
      ),
      () => _filters(['All', ...states.keys], 'Search rent'),
      if (rows.isEmpty) () => const Text('No rent found for this month'),
      for (final r in rows)
        () => _line(
          leading: _avatar(r.tenantName),
          title: _name(r.tenantName),
          details: [
            r.home,
            'Broker: ${_name(r.brokerName)}',
            if (r.of(key)!.atMs > 0) 'Paid ${_day(r.of(key)!.atMs)}',
          ],
          marks: [
            _strong(_cash(r.rentRupees * 100)),
            if (r.of(key)!.state == 'part')
              _wait('${_cash(r.of(key)!.amountRupees * 100)} came')
            else
              _rentMark(r.of(key)!.state),
          ],
          tap: r.tenantId.isEmpty
              ? null
              : () => go(
                  _At.tenants,
                  someone: r.tenantId,
                  selected: 1,
                  inside: true,
                ),
        ),
    ];
  }

  /// One rented home with every month, newest first.
  Widget _rentCard(RentRow r) => _card([
    _strong(r.home),
    Text('${_cash(r.rentRupees * 100)} every month'),
    _quiet('${_name(r.tenantName)} (tenant) · ${_name(r.ownerName)} (owner)'),
    _quiet(
      r.brokerCollects
          ? 'The broker collects the rent and sends it to the owner'
          : 'The tenant pays the owner directly',
    ),
    if (r.endsMs > 0) _quiet('Agreement ends ${_day(r.endsMs)}'),
    if (r.missingRupees > 0) _bad('${_cash(r.missingRupees * 100)} missing'),
    const Divider(),
    for (final m in r.months)
      Padding(
        padding: const EdgeInsets.symmetric(vertical: 5),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(_monthName(m.month)),
                  for (final s in [
                    if (m.atMs > 0)
                      '${_cash((m.amountRupees == 0 ? r.rentRupees : m.amountRupees) * 100)} on ${_day(m.atMs)}',
                    if (m.ownerPaidMs > 0)
                      'Sent to owner ${_day(m.ownerPaidMs)}'
                    else if (r.brokerCollects && m.state == 'paid')
                      'Not sent to the owner yet',
                    m.note,
                  ])
                    if (s.isNotEmpty) _quiet(s),
                ],
              ),
            ),
            const SizedBox(width: 8),
            _rentMark(m.state),
          ],
        ),
      ),
  ]);
}
