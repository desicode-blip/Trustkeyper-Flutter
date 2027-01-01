part of 'broker_portal_screen.dart';

const _groups = {
  'looking': 'Looking',
  'moving': 'Moving in',
  'living': 'Living',
  'left': 'Left',
  'invited': 'Invited',
  'finding': 'Finding tenant',
  'renting': 'Rented',
};
IconData _stepIcon(String state) => switch (state) {
  'done' => Icons.check_circle,
  'now' => Icons.radio_button_checked,
  'skip' => Icons.remove_circle_outline,
  _ => Icons.radio_button_unchecked,
};
Color _stepColor(String state) => switch (state) {
  'done' => AppColors.success,
  'now' => AppColors.warning,
  _ => AppColors.muted,
};

extension _People on _Portal {
  Widget _groupMark(PersonRow p) {
    final label = _groups[p.group] ?? 'Check details';
    return switch (p.group) {
      'living' || 'renting' => _good(label),
      'moving' => _info(label),
      'left' => _pill(label, AppColors.muted, AppColors.surfaceMuted),
      _ => _wait(label),
    };
  }

  List<Widget Function()> _people(Overview d, String role) {
    final tenant = role == 'tenant';
    final all = d.people.where((p) => p.role == role).toList();
    final rows = all
        .where(
          (p) =>
              '${p.name} ${p.phone} ${p.email} ${p.home} ${p.brokerName}'
                  .toLowerCase()
                  .contains(query) &&
              (filter == 'All' ||
                  (filter == 'Late rent'
                      ? p.lateMonths > 0
                      : _groups[p.group] == filter)),
        )
        .toList();
    return [
      () => _filters([
        'All',
        ...tenant
            ? ['Looking', 'Moving in', 'Living', 'Late rent', 'Left']
            : ['Invited', 'Finding tenant', 'Moving in', 'Rented'],
      ], tenant ? 'Search tenants' : 'Search owners'),
      () => _quiet('${rows.length} of ${all.length}'),
      if (rows.isEmpty)
        () => Text(tenant ? 'No tenants found' : 'No owners found'),
      for (final p in rows) () => _personLine(p),
    ];
  }

  Widget _personLine(PersonRow p) => _line(
    leading: _avatar(p.name),
    title: _name(p.name),
    details: [
      [
        p.phone.isEmpty ? p.email : p.phone,
        p.home,
      ].where((s) => s.isNotEmpty).join(' · '),
      [
        p.step,
        if (p.next.isNotEmpty && p.next != p.step) 'next: ${p.next}',
      ].where((s) => s.isNotEmpty).join(', '),
      if (p.brokerName.isNotEmpty) 'Broker: ${p.brokerName}',
    ],
    marks: [
      if (p.paused) _bad('Paused'),
      if (p.lateMonths > 0)
        _bad(p.lateMonths == 1 ? 'Rent late' : '${p.lateMonths} months late')
      else if (p.rentState == 'paid')
        _good('Rent paid')
      else if (p.rentState == 'part')
        _wait('Half paid'),
      _groupMark(p),
    ],
    tap: p.id.isEmpty
        ? null
        : () => go(
            p.role == 'owner' ? _At.owners : _At.tenants,
            someone: p.id,
            inside: true,
          ),
  );

  /// Top to bottom, like a parcel on its way.
  Widget _journey(List<JourneyStep> steps) => _card([
    _strong('The journey so far'),
    for (final (i, s) in steps.indexed)
      IntrinsicHeight(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Column(
              children: [
                Icon(_stepIcon(s.state), color: _stepColor(s.state)),
                if (i < steps.length - 1)
                  Expanded(
                    child: Container(
                      width: 2,
                      color: s.state == 'done'
                          ? AppColors.success
                          : AppColors.border,
                    ),
                  ),
              ],
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.only(bottom: 14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      s.title,
                      style: TextStyle(
                        fontWeight: FontWeight.w600,
                        color: s.state == 'later' || s.state == 'skip'
                            ? AppColors.muted
                            : AppColors.heading,
                      ),
                    ),
                    for (final words in [
                      if (s.state == 'now') 'Waiting for this step',
                      if (s.state == 'skip') 'Not recorded',
                      [
                        if (s.atMs > 0) _day(s.atMs),
                        s.text,
                      ].where((t) => t.isNotEmpty).join(' · '),
                    ])
                      if (words.isNotEmpty) _quiet(words),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
  ]);

  List<Widget Function()> _personPage(PersonPage h) {
    final p = h.person;
    final tenant = p.role == 'tenant';
    final tabs = [
      'Journey',
      if (h.rents.isNotEmpty) 'Rent',
      if (!tenant) 'Homes',
      if (tenant) 'Visits and money',
      'Activity',
      'Account',
    ];
    final current = tabs[tab.clamp(0, tabs.length - 1)];
    return [
      () => _card([
        Row(
          children: [
            _avatar(p.name),
            const SizedBox(width: 14),
            Expanded(child: _title(_name(p.name))),
            _groupMark(p),
          ],
        ),
        for (final s in [p.phone, p.email, p.home])
          if (s.isNotEmpty) Text(s),
        _reach(p.phone),
        _wrap([
          for (final (i, id) in p.brokerUids.indexed)
            _button(
              'Broker: ${_name(_find(id)?.name ?? p.brokerName.split(', ').elementAtOrNull(i) ?? '')}',
              _find(id) == null
                  ? null
                  : () => go(_At.brokers, broker: id, inside: true),
            ),
        ]),
      ]),
      if (p.paused)
        () => _warning('This account is paused. ${h.account?.pausedReason}'),
      for (final problem in h.problems.where((x) => !x.sorted))
        () => _problem(problem),
      () => _choices(
        tabs,
        current,
        (s) => change(() => tab = tabs.indexOf(s)),
        key: 'tab',
      ),
      ...switch (current) {
        'Journey' => [
          () => _journey(p.journey),
          if (h.wants.isNotEmpty)
            () => _card([
              _strong('Looking for'),
              for (final s in h.wants) Text(s),
            ]),
          for (final d in h.deals) () => _deal(d),
        ],
        'Rent' => [for (final r in h.rents) () => _rentCard(r)],
        'Homes' => [
          if (h.homes.isEmpty) () => const Text('No homes here yet'),
          for (final x in h.homes) () => _homeCard(x),
        ],
        'Visits and money' => [
          if (h.requests.isEmpty) () => const Text('No visits yet'),
          for (final r in h.requests) () => _request(r),
          if (h.money.isNotEmpty) ...[
            () => _title('Payments'),
            ..._money(h.money),
          ],
        ],
        'Activity' => _activity(h.history),
        _ => _personAccount(h),
      },
    ];
  }

  Widget _deal(DealRow d) => _card([
    _wrap([
      _strong(d.home),
      if (d.ended.isNotEmpty)
        _bad(d.stage)
      else if (d.stageNo >= 10)
        _good('Done')
      else
        _info('Step ${d.stageNo} of 10'),
    ]),
    if (d.ended.isEmpty) ...[
      Text(d.stage),
      LinearProgressIndicator(
        value: d.stageNo / 10,
        minHeight: 8,
        borderRadius: BorderRadius.circular(8),
        backgroundColor: AppColors.primarySoft,
      ),
      if (d.waitingFor.isNotEmpty) Text('Waiting for the ${d.waitingFor}'),
    ],
    _quiet('${_name(d.tenantName)} (tenant) · ${_name(d.ownerName)} (owner)'),
    _quiet(
      'Rent ${_cash(d.rentRupees * 100)} · Deposit ${_cash(d.depositRupees * 100)}',
    ),
    _quiet('Last change ${_ago(d.lastMs)}'),
  ]);

  List<Widget Function()> _activity(List<HistoryEntry> rows) => [
    if (rows.isEmpty) () => const Text('Nothing here yet'),
    for (final (i, h) in rows.indexed) ...[
      if (i == 0 || _day(rows[i - 1].atMs) != _day(h.atMs))
        () => _title(_day(h.atMs)),
      () => _card([
        Text(h.text),
        _quiet(
          [
            _time(_ist(h.atMs)),
            const {
                  'broker': 'Broker',
                  'customer': 'Tenant',
                  'owner': 'Owner',
                  'admin': 'Office',
                }[h.by] ??
                '',
            h.byName,
          ].where((s) => s.isNotEmpty).join(' · '),
        ),
      ]),
    ],
  ];

  // ----------------------------------------------------------------- homes

  Widget _homeMark(PortalHome h) => switch (h.state) {
    'rented' => _good('Rented'),
    'moving' => _info('Tenant moving in'),
    'open' => _wait('Needs a tenant'),
    'empty' => _wait('Empty'),
    'hidden' => _pill('Hidden', AppColors.muted, AppColors.surfaceMuted),
    _ => h.active ? _good('Shown to tenants') : _wait('Hidden'),
  };

  List<Widget Function()> _homes(Overview d) {
    const names = {
      'Needs a tenant': ['open', 'empty'],
      'Moving in': ['moving'],
      'Rented': ['rented'],
      'Hidden': ['hidden'],
    };
    final rows = d.homes
        .where(
          (h) =>
              '${h.title} ${h.area} ${h.ownerName} ${h.tenantName} ${h.brokerName}'
                  .toLowerCase()
                  .contains(query) &&
              (filter == 'All' || (names[filter] ?? []).contains(h.state)),
        )
        .toList();
    return [
      () => _filters(['All', ...names.keys], 'Search homes'),
      () => _quiet('${rows.length} of ${d.homes.length}'),
      if (rows.isEmpty) () => const Text('No homes found'),
      for (final h in rows) () => _homeCard(h, all: true),
    ];
  }

  Widget _homeCard(PortalHome h, {bool all = false}) => _line(
    leading: ClipRRect(
      borderRadius: BorderRadius.circular(10),
      child: SizedBox.square(
        dimension: 56,
        child: h.photo.startsWith('https://')
            ? Image.network(
                h.photo,
                fit: BoxFit.cover,
                errorBuilder: (_, _, _) => const _NoPhoto(),
              )
            : const _NoPhoto(),
      ),
    ),
    title: _name(h.title),
    details: [
      h.area,
      [
        if (h.rentRupees > 0) 'Rent ${_cash(h.rentRupees * 100)}',
        if (h.feeRupees > 0) 'Visit ${_cash(h.feeRupees * 100)}',
        if (h.ownerAdded) 'Added by the owner',
      ].join(' · '),
      [
        if (h.tenantName.isNotEmpty) 'Tenant: ${h.tenantName}',
        if (h.ownerName.isNotEmpty) 'Owner: ${h.ownerName}',
        if (all) 'Broker: ${_name(h.brokerName)}',
      ].join(' · '),
    ],
    marks: [_homeMark(h)],
    tap: !all || h.brokerUid.isEmpty
        ? null
        : h.ownerId.isNotEmpty
        ? () => go(_At.owners, someone: h.ownerId, inside: true)
        : () => go(
            _At.brokers,
            broker: h.brokerUid,
            selected: _tabs.indexOf('Homes'),
            inside: true,
          ),
  );
}

class _NoPhoto extends StatelessWidget {
  const _NoPhoto();
  @override
  Widget build(BuildContext context) => const ColoredBox(
    color: AppColors.primarySoft,
    child: Icon(Icons.home_outlined, color: AppColors.primary),
  );
}
