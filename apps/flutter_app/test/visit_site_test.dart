import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/features/payments/data/visit_site.dart';

void main() {
  test('New visit links point only to the merchant checkout path', () {
    final link = visitLink('Abc_3-1');
    expect(link.toString(), 'https://trustkeyper.com/visits?listing=Abc_3-1');
    expect(validVisitSite(link, visitHost), isTrue);
    expect(validVisitSite(link, previousVisitHost), isFalse);
    for (final bad in ['', 'x&to=evil', '../x', 'x#otp', 'x' * 65]) {
      expect(() => visitLink(bad), throwsFormatException);
    }
  });

  test('Only the configured origin and visit path can serve the web app', () {
    final old = Uri.parse('https://trustkeyper-visits.web.app/?listing=x');
    expect(validVisitSite(old, previousVisitHost), isTrue);
    expect(validVisitSite(old, visitHost), isFalse);
    expect(
      validVisitSite(Uri.parse('https://trustkeyper.com/visits/'), visitHost),
      isTrue,
    );
    for (final url in [
      'https://trustkeyper.com/admin',
      'https://trustkeyper.com/',
      'http://trustkeyper.com/visits',
      'https://trustkeyper.com:8080/visits',
      'https://example.org/visits',
      'https://trustkeyper.com.evil.example/visits',
    ]) {
      expect(validVisitSite(Uri.parse(url), visitHost), isFalse);
      expect(validVisitSite(Uri.parse(url), Uri.parse(url).host), isFalse);
    }
  });
}
