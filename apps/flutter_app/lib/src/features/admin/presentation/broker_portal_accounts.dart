part of 'broker_portal_screen.dart';

/// Everything the office may do with a login: edit, approve, pause, delete.
extension _Accounts on _Portal {
  Widget _warning(String words) => _card([
    _tag(words, Icons.warning, AppColors.warning),
  ], color: AppColors.warningSoft);

  List<Widget Function()> _accountCards(
    Account a, {
    required String name,
    String? city,
  }) {
    final broker = a.approval.isNotEmpty;
    return [
      () => _card([
        _wrap([
          _strong('Account'),
          if (a.closing.isNotEmpty)
            _bad('Closed by the person')
          else if (a.paused)
            _bad('Paused')
          else
            _good('Working'),
          if (broker)
            switch (a.approval) {
              'approved' => _good('Approved'),
              'rejected' => _bad('Rejected'),
              _ => _wait('Waiting for approval'),
            },
        ]),
        for (final s in [
          a.phone,
          a.email,
          if (a.rejectedReason.isNotEmpty) 'Rejected: ${a.rejectedReason}',
          if (a.pausedReason.isNotEmpty) 'Paused: ${a.pausedReason}',
          if (a.createdMs > 0) 'Joined ${_day(a.createdMs)}',
          if (a.lastSeenMs > 0) 'Last login ${_when(a.lastSeenMs)}',
          if (!a.hasLogin) 'There is no login for this person any more',
        ])
          if (s.isNotEmpty) Text(s),
        if (!a.isAdmin && a.closing.isEmpty)
          _wrap([
            if (broker && a.approval != 'approved')
              _button('Approve', () => _approve(a.uid, name), main: true),
            if (broker && a.approval == 'pending')
              _button('Reject', () => _reject(a.uid, name)),
            _button(
              'Edit details',
              () => _editAccount(a, name: name, city: city),
            ),
          ]),
      ]),
      if (!a.isAdmin && a.closing.isEmpty) ...[
        () => _card([
          _strong(a.paused ? 'Start the account again' : 'Pause the account'),
          Text(
            a.paused
                ? '$name can log in and take bookings again.'
                : '$name cannot log in, and no new visits can be booked. Nothing is deleted. You can start it again any time.',
          ),
          _wrap([
            _button(
              a.paused ? 'Start again' : 'Pause account',
              () => _pauseAccount(a, name),
            ),
          ]),
        ]),
        () => _card([
          _tag('Delete the account', Icons.delete_outline, AppColors.error),
          Text(
            '$name is removed for ever. Payments and agreements stay, because other people need them.',
          ),
          _wrap([_button('Delete account', () => _delete(a.uid, name))]),
        ]),
      ],
    ];
  }

  Future<void> _approve(String id, String name) async {
    if (await _ask('Approve $name?', 'They can then add the bank and work.') !=
            null &&
        mounted) {
      await run(() => api.saveAccount(id, 'approve'));
    }
  }

  Future<void> _reject(String id, String name) async {
    final reason = await _ask(
      'Reject $name?',
      'You can still approve later.',
      field: 'Reason',
    );
    if (reason != null && mounted) {
      await run(() => api.saveAccount(id, 'reject', reason: reason));
    }
  }

  Future<void> _pauseAccount(Account a, String name) async {
    final reason = await _ask(
      a.paused ? 'Start $name again?' : 'Pause $name?',
      a.paused
          ? 'They can log in again.'
          : 'They cannot log in until you start it again.',
      field: a.paused ? null : 'Reason',
    );
    if (reason == null || !mounted) return;
    await run(
      () =>
          api.saveAccount(a.uid, a.paused ? 'resume' : 'pause', reason: reason),
    );
  }

  Future<void> _editAccount(
    Account a, {
    required String name,
    String? city,
  }) async {
    final saved = name == _name('') ? '' : name;
    final changes = await _form(
      'Edit details',
      'The phone and email are also used to log in.',
      [
        (key: 'name', label: 'Name', value: saved, type: TextInputType.name),
        (
          key: 'phone',
          label: 'Phone',
          value: a.phone,
          type: TextInputType.phone,
        ),
        (
          key: 'email',
          label: 'Email',
          value: a.email,
          type: TextInputType.emailAddress,
        ),
        if (city != null)
          (key: 'city', label: 'City', value: city, type: TextInputType.text),
      ],
    );
    if (changes != null && mounted) {
      await run(() => api.saveAccount(a.uid, 'edit', changes: changes));
    }
  }

  /// First asks the server what stands in the way, then needs the word DELETE.
  Future<void> _delete(String id, String name) async {
    DeleteCheck? check;
    await run(() async => check = await api.checkDelete(id), save: false);
    final found = check;
    if (found == null || !mounted) return;
    if (!found.allowed) {
      await showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          scrollable: true,
          title: Text('$name cannot be deleted yet'),
          content: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: 10,
            children: [
              for (final s in found.blockers)
                _tag(s, Icons.block, AppColors.error),
              const Text('You can pause the account until this is finished.'),
            ],
          ),
          actions: [_button('OK', () => Navigator.pop(ctx), main: true)],
        ),
      );
      return;
    }
    String reason = '', typed = '';
    final sure = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, update) => AlertDialog(
          scrollable: true,
          title: Text('Delete $name for ever?'),
          content: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: 12,
            children: [
              const Text(
                'The login, profile, photos, homes and contacts of this person are removed. This cannot be undone.',
              ),
              TextFormField(
                key: const ValueKey('delete-reason'),
                maxLength: 300,
                decoration: const InputDecoration(
                  labelText: 'Reason',
                  border: OutlineInputBorder(),
                ),
                onChanged: (s) => update(() => reason = s.trim()),
              ),
              TextFormField(
                key: const ValueKey('delete-word'),
                decoration: const InputDecoration(
                  labelText: 'Type DELETE',
                  border: OutlineInputBorder(),
                ),
                onChanged: (s) => update(() => typed = s.trim()),
              ),
            ],
          ),
          actions: [
            _button('Keep', () => Navigator.pop(ctx, false)),
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.error,
                minimumSize: const Size(48, 48),
              ),
              onPressed: reason.length < 3 || typed.toUpperCase() != 'DELETE'
                  ? null
                  : () => Navigator.pop(ctx, true),
              child: const Text('Delete for ever'),
            ),
          ],
        ),
      ),
    );
    if (sure != true || !mounted) return;
    // Away from the page first: it no longer exists afterwards.
    final worked = await run(() => api.deleteAccount(id, reason), save: false);
    if (!mounted) return;
    if (worked) {
      tell('$name is deleted');
      go(section == _At.home ? _At.home : section);
    }
    await refresh();
  }

  List<Widget Function()> _personAccount(PersonPage h) => [
    if (h.account case final a?)
      ..._accountCards(a, name: _name(h.person.name))
    else
      () => _card([
        _strong('No login yet'),
        const Text('This person is only in the broker’s list.'),
      ]),
    for (final r in h.records)
      () => _card([
        _strong('In ${_name(r.brokerName)}’s list'),
        for (final s in [r.name, r.phone, r.email])
          if (s.isNotEmpty) Text(s),
        _wrap([
          _button('Edit', () => _editTenant(r)),
          _button('Remove', () => _removeTenant(r)),
        ]),
      ]),
  ];

  Future<void> _editTenant(TenantRecord r) async {
    final changes = await _form(
      'Edit tenant',
      'The change also shows on the broker’s phone.',
      [
        (key: 'name', label: 'Name', value: r.name, type: TextInputType.name),
        (
          key: 'phone',
          label: 'Phone',
          value: r.phone,
          type: TextInputType.phone,
        ),
        (
          key: 'email',
          label: 'Email',
          value: r.email,
          type: TextInputType.emailAddress,
        ),
      ],
    );
    if (changes == null || !mounted) return;
    // A new number can make this another person, so go back to the list.
    if (await run(() => api.saveTenant(r, changes), save: false) && mounted) {
      tell('Saved');
      go(_At.tenants);
      await refresh();
    }
  }

  Future<void> _removeTenant(TenantRecord r) async {
    final sure = await _ask(
      'Remove ${_name(r.name)}?',
      'The tenant also disappears from ${_name(r.brokerName)}’s phone. This cannot be undone.',
    );
    if (sure == null || !mounted) return;
    if (await run(() => api.saveTenant(r, null), save: false) && mounted) {
      tell('Removed');
      go(_At.tenants);
      await refresh();
    }
  }
}
