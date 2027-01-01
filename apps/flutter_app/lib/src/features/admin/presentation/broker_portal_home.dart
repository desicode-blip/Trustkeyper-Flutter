part of 'broker_portal_screen.dart';

extension _HomePage on _Portal {
  List<Widget Function()> _home(Overview d) {
    final open = d.problems.where((p) => !p.sorted);
    final urgent = open.where((p) => p.level == 'urgent').length;
    final jobs = [
      (
        'Urgent problems',
        urgent,
        _At.problems,
        'Act now',
        Icons.error,
        AppColors.error,
      ),
      (
        'Things to check',
        open.length - urgent,
        _At.problems,
        'Check',
        Icons.warning,
        AppColors.warning,
      ),
      (
        'Brokers waiting for money',
        d.brokers.where((b) => b.waitingPaise > 0).length,
        _At.brokers,
        'Waiting',
        Icons.wallet,
        AppColors.primary,
      ),
      (
        'Banks to check',
        d.brokers.where(_needsBank).length,
        _At.brokers,
        'Banks to check',
        Icons.account_balance,
        AppColors.warning,
      ),
      (
        'Choose Our staff or Outside',
        d.brokers.where(_unmarked).length,
        _At.brokers,
        'Unmarked',
        Icons.people,
        AppColors.primary,
      ),
    ].where((j) => j.$2 > 0).toList();
    final visits =
        d.requests
            .where((r) => r.type == 'visit' && r.status == 'booked')
            .toList()
          ..sort((a, b) => a.atMs.compareTo(b.atMs));
    final part = now.hour < 12
        ? 'morning'
        : now.hour < 17
        ? 'afternoon'
        : 'evening';
    int group(String role, String name) =>
        d.people.where((p) => p.role == role && p.group == name).length;
    return [
      () => Padding(
        padding: const EdgeInsets.only(top: 4),
        child: Text(
          'Good $part${admin.isEmpty ? '' : ', $admin'}',
          style: const TextStyle(
            fontSize: 26,
            fontWeight: FontWeight.w800,
            color: AppColors.heading,
          ),
        ),
      ),
      if (jobs.isEmpty)
        () => _card([
          _tag('All good today', Icons.check_circle, AppColors.success),
        ], color: AppColors.successSoft)
      else
        () => _grid([
          for (final j in jobs)
            _card([
              Row(
                children: [
                  Icon(j.$5, color: j.$6),
                  const SizedBox(width: 10),
                  Expanded(child: Text(j.$1)),
                  _title('${j.$2}'),
                  const Icon(Icons.chevron_right, color: AppColors.muted),
                ],
              ),
            ], tap: () => go(j.$3, chip: j.$4)),
        ], min: 330),
      if (d.signups.isNotEmpty) ...[
        () => _heading(
          'Still signing up',
          'These people started but did not finish. Help them complete it.',
        ),
        for (final s in d.signups.take(signupsOpen ? 500 : 5)) () => _signup(s),
        if (d.signups.length > 5 && !signupsOpen)
          () => _button(
            'Show all ${d.signups.length}',
            () => change(() => signupsOpen = true),
          ),
      ],
      () => _heading('Your business', ''),
      () => _grid([
        _fact('Brokers', '${d.brokers.length}', tap: () => go(_At.brokers)),
        _fact(
          'Tenants looking',
          '${group('tenant', 'looking')}',
          tap: () => go(_At.tenants, chip: 'Looking'),
        ),
        _fact(
          'Moving in now',
          '${group('tenant', 'moving')}',
          tap: () => go(_At.tenants, chip: 'Moving in'),
        ),
        _fact(
          'Living with us',
          '${group('tenant', 'living')}',
          tap: () => go(_At.tenants, chip: 'Living'),
        ),
        _fact(
          'Owners',
          '${d.people.where((p) => p.role == 'owner').length}',
          tap: () => go(_At.owners),
        ),
        _fact('Homes', '${d.homes.length}', tap: () => go(_At.homes)),
      ], min: 160),
      () => _rentSummary(d.rents, _monthKey(0), tap: () => go(_At.rent)),
      () => _moneySummary(d, tap: () => go(_At.money)),
      for (final day in ['Today', 'Tomorrow']) ...[
        () => _title('$day’s visits'),
        if (!visits.any((r) => _day(r.atMs) == day))
          () => const Text('No visits'),
        for (final r in visits)
          if (_day(r.atMs) == day) () => _request(r),
      ],
    ];
  }

  Widget _heading(String title, String words) => Padding(
    padding: const EdgeInsets.only(top: 10),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      spacing: 2,
      children: [_title(title), if (words.isNotEmpty) _quiet(words)],
    ),
  );

  Widget _moneySummary(Overview d, {VoidCallback? tap}) => _card([
    _wrap([
      _strong('Visit money'),
      if (d.mode == 'live') _good('Real money from Razorpay'),
    ]),
    _wrap([
      for (final pair in [
        ('Customers paid', d.totals.paidPaise),
        ('Bank fee', d.totals.feePaise),
        ('Brokers get', d.totals.brokersGetPaise),
        ('Already sent', d.totals.sentPaise),
        ('Given back', d.totals.returnedPaise),
      ])
        SizedBox(
          width: 150,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [Text(pair.$1), _title(_cash(pair.$2))],
          ),
        ),
    ]),
    if (d.totals.feeUnknown > 0)
      Text(
        'Bank fee not known yet for ${d.totals.feeUnknown} '
        '${d.totals.feeUnknown == 1 ? 'payment' : 'payments'}',
      ),
  ], tap: tap);

  /// One unfinished sign-up, with the step where it stopped.
  Widget _signup(SignupRow s) {
    final broker = s.role == 'broker';
    final rejected = s.approval == 'rejected';
    return _line(
      leading: _avatar(s.name),
      title: _name(s.name),
      details: [
        [
          broker ? 'Broker' : 'Did not choose a role yet',
          s.phone.isEmpty ? s.email : s.phone,
        ].where((t) => t.isNotEmpty).join(' · '),
        if (s.createdMs > 0) 'Started ${_ago(s.createdMs)}',
      ],
      marks: [
        if (s.paused) _bad('Paused'),
        if (rejected)
          _bad('Rejected')
        else
          _wait(
            const {
                  'Approved by TrustKeyper': 'Waiting for your approval',
                  'Name and details': 'Stopped at name and details',
                  'Bank added': 'Stopped at adding the bank',
                }[s.stuckAt] ??
                'Next step: ${s.stuckAt}',
          ),
      ],
      tap: broker ? () => go(_At.brokers, broker: s.uid, inside: true) : null,
      below: [
        _steps(s.steps),
        _reach(s.phone, [
          if (broker && s.stuckAt == 'Approved by TrustKeyper' && !rejected)
            _button(
              'Approve',
              () => _approve(s.uid, _name(s.name)),
              main: true,
            ),
          if (broker)
            _button(
              'Edit or delete',
              () => go(
                _At.brokers,
                broker: s.uid,
                selected: _tabs.indexOf('Controls'),
                inside: true,
              ),
            )
          else
            _button('Delete', () => _delete(s.uid, _name(s.name))),
        ]),
      ],
    );
  }

  /// The steps in one row: a tick for each finished one.
  Widget _steps(List<JourneyStep> steps) => Wrap(
    spacing: 14,
    runSpacing: 6,
    children: [
      for (final step in steps)
        _tag(step.title, _stepIcon(step.state), _stepColor(step.state)),
    ],
  );
}
