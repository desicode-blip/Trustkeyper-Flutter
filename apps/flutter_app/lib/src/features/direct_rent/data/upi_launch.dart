import 'package:flutter/foundation.dart';
import 'package:url_launcher/url_launcher.dart';

/// Opens a UPI app with the link the server made. What comes back from the app
/// is never used as proof: the owner confirms the money.
class UpiApp {
  const UpiApp(this.id, this.name, this.prefix);
  final String id;
  final String name;

  /// Put in front of the "?pa=…" part of the server's link.
  final String prefix;

  Uri link(String upi) => Uri.parse('$prefix${upi.substring(upi.indexOf('?'))}');
}

/// The phone's own list of UPI apps. Android shows it for any upi:// link.
const upiAny = UpiApp('any', 'UPI app', 'upi://pay');

/// iPhone has no such list, so each app has its own link. Google documents its
/// link. PhonePe and Paytm do not, so they need the phone test in the docs.
const upiIphoneApps = [
  UpiApp('gpay', 'Google Pay', 'gpay://upi/pay'),
  UpiApp('phonepe', 'PhonePe', 'phonepe://pay'),
  UpiApp('paytm', 'Paytm', 'paytmmp://pay'),
  UpiApp('any', 'BHIM or another UPI app', 'upi://pay'),
];

class UpiLauncher {
  const UpiLauncher();

  bool get isAndroid => defaultTargetPlatform == TargetPlatform.android;
  bool get isIphone => defaultTargetPlatform == TargetPlatform.iOS;

  /// A computer has no UPI app: it shows the QR code instead.
  bool get isPhone => isAndroid || isIphone;

  /// Apps to offer here. An iPhone web page cannot see which apps are
  /// installed, so it lists all of them.
  Future<List<UpiApp>> apps() async {
    if (!isPhone) return const [];
    if (isAndroid) return const [upiAny];
    if (kIsWeb) return upiIphoneApps;
    return [
      for (final app in upiIphoneApps)
        if (await canLaunchUrl(Uri.parse(app.prefix)).catchError((_) => false))
          app,
    ];
  }

  /// False when no app opened. In a browser the answer is unknown and counts as
  /// opened, so the screen always keeps the other ways to pay in reach.
  Future<bool> open(UpiApp app, String upi) async {
    try {
      return await launchUrl(
        app.link(upi),
        mode: LaunchMode.externalApplication,
        webOnlyWindowName: '_self',
      );
    } catch (_) {
      return false;
    }
  }
}
