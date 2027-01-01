part of 'broker_portal_screen.dart';

bool _needsBank(BrokerRow b) => ['changed', 'unchecked'].contains(b.bank.state);
bool _unmarked(BrokerRow b) => !['staff', 'outside'].contains(b.kind);
const _tabs = [
  'Journey',
  'People',
  'Rent',
  'Money',
  'Requests',
  'Homes',
  'Papers',
  'Activity',
  'Controls',
];

extension _Brokers on _Portal {
  List<Widget Function()> _brokers(Overview d) {
    final rows = d.brokers
        .where(
          (b) =>
              '${_name(b.name)} ${b.phone} ${b.city} ${b.areas.join(' ')} ${b.email}'
                  .toLowerCase()
                  .contains(query) &&
              (switch (filter) {
                'Our staff' => b.kind == 'staff',
                'Outside' => b.kind == 'outside',
                'Paused' => b.paused || b.moneyPaused || b.bookingsStopped,
                'Signing up' => b.stuckAt.isNotEmpty,
                'No bank' => b.bank.state == 'none',
                'Waiting' => b.waitingPaise > 0,
                'Banks to check' => _needsBank(b),
                'Unmarked' => _unmarked(b),
                _ => true,
              }),
        )
        .toList();
    return [
      () => _filters([
        'All',
        'Our staff',
        'Outside',
        'Signing up',
        'Paused',
        'No bank',
      ], 'Search agents'),
      () => _quiet('${rows.length} of ${d.brokers.length}'),
      if (rows.isEmpty) () => const Text('No agents found'),
      for (final b in rows)
        () => _line(
          leading: _avatar(b.name),
          title: _name(b.name),
          details: [
            [
              b.phone,
              [...b.areas, b.city].where((s) => s.isNotEmpty).join(', '),
            ].where((s) => s.isNotEmpty).join(' · '),
            [
              b.homes == 1 ? '1 home' : '${b.homes} homes',
              b.tenants == 1 ? '1 tenant' : '${b.tenants} tenants',
              b.owners == 1 ? '1 owner' : '${b.owners} owners',
            ].join(' · '),
            if (b.waitingPaise > 0) '${_cash(b.waitingPaise)} waiting',
          ],
          marks: [
            if (b.paused) _bad('Paused'),
            if (b.stuckAt.isNotEmpty) _wait('Signing up'),
            if (b.problems > 0)
              _bad(b.problems == 1 ? '1 problem' : '${b.problems} problems'),
            _badge(b.kind),
          ],
          tap: b.uid.isEmpty
              ? null
              : () => go(_At.brokers, broker: b.uid, chip: filter),
        ),
    ];
  }

  List<Widget Function()> _broker(BrokerPage p) {
    final b = p.broker;
    final requests = [...p.requests];
    int upcoming(RequestRow r) =>
        r.status == 'booked' && r.atMs >= nowMs ? 0 : 1;
    requests.sort(
      (a, b) => upcoming(a) != upcoming(b)
          ? upcoming(a) - upcoming(b)
          : upcoming(a) == 0
          ? a.atMs.compareTo(b.atMs)
          : b.createdMs.compareTo(a.createdMs),
    );
    final body = <Widget Function()>[
      ...switch (_tabs[tab]) {
        'Journey' => [
          () => _grid([
            _fact('Owners added', '${b.owners}', tap: () => _show('People')),
            _fact('Tenants added', '${b.tenants}', tap: () => _show('People')),
            _fact('Homes', '${b.homes}', tap: () => _show('Homes')),
            _fact('Living there', '${b.living}', tap: () => _show('People')),
            _fact(
              'Visits done',
              '${b.visitsDone}',
              tap: () => _show('Requests'),
            ),
            _fact(
              'Late rent',
              '${b.lateRents}',
              tap: () => _show('Rent'),
              color: b.lateRents > 0 ? AppColors.error : AppColors.heading,
            ),
          ], min: 160),
          () => _journey(p.journey),
          for (final d in p.deals) () => _deal(d),
          for (final problem in p.problems.where((x) => !x.sorted))
            () => _problem(problem),
        ],
        'People' => [
          for (final (role, label) in [
            ('owner', 'Owners'),
            ('tenant', 'Tenants'),
          ]) ...[
            () => _title(
              '$label (${p.people.where((x) => x.role == role).length})',
            ),
            for (final x in p.people)
              if (x.role == role) () => _personLine(x),
          ],
        ],
        'Rent' => [
          if (p.rents.isNotEmpty) () => _rentSummary(p.rents, _monthKey(0)),
          for (final x in p.rents) () => _rentCard(x),
        ],
        'Money' => [
          () => _card([
            _wrap([
              Text('Earned ${_cash(b.earnedPaise)}'),
              Text('Sent ${_cash(b.sentPaise)}'),
              Text('Waiting ${_cash(b.waitingPaise)}'),
            ]),
          ]),
          ..._money(p.money),
        ],
        'Requests' => [for (final x in requests) () => _request(x)],
        'Homes' => [for (final x in p.homes) () => _homeCard(x)],
        'Papers' => [
          () => _card([
            _title('Profile'),
            for (final s in [
              b.phone,
              b.email,
              b.city,
              b.areas.join(', '),
              if (b.rera.isNotEmpty) 'RERA ${b.rera}',
            ])
              if (s.isNotEmpty) Text(s),
          ]),
          () => _bank(p),
          () => _title('Papers'),
          if (p.papers.isEmpty) () => const Text('No papers yet'),
          for (final doc in p.papers)
            () => _private([
              _title(doc.title),
              Text(doc.home),
              Text(_when(doc.addedMs)),
              _button(
                'Open',
                doc.canOpen && doc.id.isNotEmpty
                    ? () => _openPaper(b.uid, doc)
                    : null,
              ),
            ]),
        ],
        'Activity' => _activity(p.history),
        _ => _controls(p),
      },
    ];
    return [
      () => _card([
        _wrap([_avatar(b.name), _title(_name(b.name)), _badge(b.kind)]),
        if (b.phone.trim().isNotEmpty)
          _wrap([
            Text(b.phone),
            _button('Call', () => _contact(b.phone)),
            _button('WhatsApp', () => _contact(b.phone, chat: true)),
          ]),
        Text('Last active · ${_when(b.lastActiveMs)}'),
      ]),
      for (final warning in [
        if (b.paused) 'Account paused. ${p.account.pausedReason}',
        if (b.moneyPaused) 'Money paused. ${b.moneyPausedReason}',
        if (b.bookingsStopped)
          'New bookings stopped. ${b.bookingsStoppedReason}',
        if (b.missing) 'Profile missing',
      ])
        () => _card([
          _tag(warning, Icons.warning, AppColors.warning),
        ], color: AppColors.warningSoft),
      () => _choices(_tabs, _tabs[tab], _show, key: 'tab'),
      if (body.isEmpty) () => const Text('Nothing here yet'),
      ...body,
    ];
  }

  void _show(String name) => change(() => tab = _tabs.indexOf(name));

  Widget _request(RequestRow r) {
    const labels = {
      'visit': 'Visit',
      'owner_link': 'Owner link',
      'tenant_form': 'Tenant form',
      'deal': 'Deal',
      'booked': 'Booked',
      'done': 'Done',
      'cancelled': 'Cancelled',
      'customerCancelled': 'Customer cancelled',
      'customerCancelledLate': 'Customer cancelled late',
      'noShow': 'Did not come',
      'waiting': 'Waiting',
      'opened': 'Opened',
      'home_added': 'Home added',
      'filled': 'Filled',
      'taken': 'Taken',
      'open': 'Open',
      'moved_in': 'Moved in',
      'off': 'Off',
    };
    return _card(
      [
        _tag(
          "${labels[r.type] ?? 'Request'} · ${labels[r.status] ?? 'Check details'}",
          Icons.event,
        ),
        Text(_when(r.type == 'visit' ? r.atMs : r.createdMs)),
        Text(
          [
            _name(r.who),
            r.phone,
            r.home,
          ].where((s) => s.isNotEmpty).join(' · '),
        ),
        _person(r.brokerUid, r.brokerName),
      ],
      tap: uid == null && person == null && r.brokerUid.isNotEmpty
          ? () => go(
              _At.brokers,
              broker: r.brokerUid,
              selected: _tabs.indexOf('Requests'),
            )
          : null,
    );
  }

  Widget _bank(BrokerPage p) {
    final b = p.broker;
    return _private([
      _title('Bank'),
      Text(
        const {
              'none': 'No bank',
              'checked': 'Bank checked',
              'changed': 'Bank changed',
              'unchecked': 'Needs checking',
              'verified': 'Checked by Razorpay',
              'waiting': 'Razorpay is checking it',
              'problem': 'Razorpay needs a correction',
            }[b.bank.state] ??
            'Status unknown',
      ),
      if (b.bank.summary.isNotEmpty) Text(b.bank.summary),
      for (final bank in p.banks)
        Text(
          '${bank.main ? 'Main · ' : ''}${bank.title} · ${bank.line} · ${bank.holder}',
        ),
      if (_needsBank(b))
        _button(
          'Bank checked',
          b.bank.mark.isEmpty
              ? null
              : () => _edit(
                  b,
                  'Bank checked',
                  'Confirm you checked these bank details.',
                  {'bankChecked': true, 'bankMark': b.bank.mark},
                ),
        ),
    ]);
  }

  List<Widget Function()> _controls(BrokerPage p) {
    final b = p.broker;
    return [
      ..._accountCards(p.account, name: _name(b.name), city: b.city),
      () => _card([
        _title('Agent type'),
        _wrap([
          for (final kind in ['staff', 'outside'])
            _button(
              kind == 'staff' ? 'Our staff' : 'Outside',
              b.kind == kind
                  ? null
                  : () => _edit(
                      b,
                      kind == 'staff' ? 'Our staff' : 'Outside',
                      'Money rules stay the same.',
                      {'kind': kind},
                    ),
            ),
        ]),
      ]),
      // The live booking server reads the account pause, not a bookings switch.
      for (final money in [true, if (data?.mode != 'live') false])
        () => _pause(b, money),
      () => _bank(p),
      () => _private([
        _title('Private note'),
        Text(b.note),
        _button(
          'Edit note',
          () => _edit(
            b,
            'Private note',
            'Only admins can see this.',
            {},
            note: true,
          ),
        ),
      ]),
    ];
  }

  Widget _pause(BrokerRow b, bool money) {
    final paused = money ? b.moneyPaused : b.bookingsStopped;
    final label = money
        ? (paused ? 'Resume money' : 'Pause money')
        : (paused ? 'Allow new bookings' : 'Stop new bookings');
    final effect = money
        ? (paused
              ? 'Money can go to this agent again.'
              : 'Money to ${_name(b.name)} will wait. Bookings stay as they are.')
        : (paused
              ? 'Customers can book visits again.'
              : 'Customers cannot book new visits. Existing visits stay.');
    return _card([
      Text(effect),
      _button(
        label,
        () => _edit(b, label, effect, {
          (money ? 'moneyPaused' : 'bookingsStopped'): !paused,
        }, reason: !paused),
      ),
    ]);
  }

  Future<void> _edit(
    BrokerRow b,
    String title,
    String effect,
    Json changes, {
    bool reason = false,
    bool note = false,
  }) async {
    final value = await _ask(
      title,
      effect,
      field: note
          ? 'Private note'
          : reason
          ? 'Reason'
          : null,
      initial: note ? b.note : '',
      min: note ? 0 : 3,
      max: note ? 1000 : 300,
    );
    if (value == null || !mounted) return;
    await run(
      () => api.saveBroker(b.uid, {
        ...changes,
        if (reason) 'reason': value,
        if (note) 'note': value,
      }),
    );
  }

  void _openPaper(String id, Paper doc) => run(() async {
    final file = await api.file(id, doc.id);
    final bytes = base64Decode(file.base64);
    if (!mounted) return;
    await showDialog<void>(
      context: context,
      builder: (ctx) => Dialog(
        insetPadding: const EdgeInsets.all(12),
        child: SingleChildScrollView(
          child: _private([
            SizedBox(
              height: MediaQuery.sizeOf(ctx).height * .48,
              child: file.contentType == 'application/pdf'
                  ? PdfViewer.data(
                      bytes,
                      sourceName: '$id/${doc.id}/${file.name}',
                    )
                  : file.contentType.startsWith('image/')
                  ? InteractiveViewer(
                      child: Image.memory(
                        bytes,
                        errorBuilder: (_, _, _) =>
                            const Text('Could not open image'),
                      ),
                    )
                  : const Text('Cannot open this file'),
            ),
            _button('Close', () => Navigator.pop(ctx)),
          ]),
        ),
      ),
    );
    if (file.contentType.startsWith("image/")) await MemoryImage(bytes).evict();
  }, save: false);
}
