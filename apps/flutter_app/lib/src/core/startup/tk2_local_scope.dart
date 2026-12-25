/// Staging used unprefixed keys before project isolation. Keep its existing
/// records and pending checkout identifiers intact across app updates.
/// A demo link can run on the same web origin without a Firebase session.
String tk2LocalKey(String key, {required String? project}) {
  if (project == 'trustkeyper-app-staging') return key;
  if (project == null) return 'demo.$key';
  if (project == 'trustkeyper' || project.startsWith('demo-')) {
    return 'firebase.$project.$key';
  }
  throw StateError('Unexpected Firebase project for local records');
}
