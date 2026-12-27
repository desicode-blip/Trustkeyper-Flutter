/// The main website uses clean URLs without a trailing slash.
const visitHost = 'trustkeyper.com';
const visitAppName = 'visit-checkout';
const previousVisitHost = 'trustkeyper-visits.web.app';

bool validVisitSite(Uri page, String configuredHost) {
  if (page.scheme != 'https' ||
      page.userInfo.isNotEmpty ||
      page.port != 443 ||
      page.host != configuredHost) {
    return false;
  }
  return switch (configuredHost) {
    visitHost => page.path == '/visits' || page.path == '/visits/',
    previousVisitHost => page.path == '/',
    _ => false,
  };
}

/// Never forward sign-in parameters, fragments or arbitrary redirect targets.
Uri visitLink(String listingId) {
  if (!RegExp(r'^[a-zA-Z0-9_-]{1,64}$').hasMatch(listingId)) {
    throw const FormatException('Invalid visit link.');
  }
  return Uri.https(visitHost, '/visits', {'listing': listingId});
}
