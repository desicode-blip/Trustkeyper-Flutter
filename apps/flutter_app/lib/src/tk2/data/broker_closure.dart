/// Check the current login and pending edits both before and after confirmation.
/// Refreshing an ID token does not make an old sign-in recent.
Map<String, dynamic> brokerClosure({
  required String owner,
  required String session,
  required DateTime? authenticatedAt,
  required DateTime now,
  required bool synced,
  required bool booked,
}) {
  final age = authenticatedAt == null ? null : now.difference(authenticatedAt);
  final login =
      owner.isEmpty ||
      owner != session ||
      age == null ||
      age.isNegative ||
      age >= const Duration(minutes: 4);
  final blockers = [
    if (!synced) 'Finish syncing your changes before closing your account.',
    if (booked) 'Complete or cancel booked visits before closing your account.',
  ];
  return {
    'canClose': !login && blockers.isEmpty,
    'requiresLogin': login,
    'blockers': blockers,
    'status': 'open',
  };
}
