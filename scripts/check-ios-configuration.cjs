const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const readSource = relative => fs.readFileSync(path.join(root, relative), 'utf8');
const stringValue = (source, key) => source.match(new RegExp(`<key>${key}</key>\\s*<string>([^<]+)</string>`))?.[1];
const xcSettings = source => Object.fromEntries([...source.matchAll(/^([A-Z_]+)\s*=\s*([^\r\n]+)$/gm)]
  .map(([, key, value]) => [key, value.trim()]));
const runnerConfigurations = project => [...project.matchAll(/^\t\t[A-F0-9]{24} \/\* [^*]+ \*\/ = \{\r?\n([\s\S]*?)^\t\t\};/gm)]
  .map(([, body]) => body).filter(body => body.includes('isa = XCBuildConfiguration;') && body.includes('INFOPLIST_FILE = Runner/Info.plist;'))
  .map(body => ({ name: body.match(/\bname = "?([\w-]+)"?;/)?.[1], body }));

function checkIosConfiguration(read = readSource) {
  const prefix = 'apps/flutter_app';
  const info = read(`${prefix}/ios/Runner/Info.plist`);
  const google = read(`${prefix}/ios/Runner/GoogleService-Info.plist`);
  const entitlements = read(`${prefix}/ios/Runner/Runner.entitlements`);
  const project = read(`${prefix}/ios/Runner.xcodeproj/project.pbxproj`);
  const options = read(`${prefix}/lib/firebase_options.dart`);
  const ios = options.match(/static const FirebaseOptions ios = FirebaseOptions\(([\s\S]*?)\);/)?.[1];
  assert.ok(ios, 'The iOS Firebase configuration must exist.');
  const appId = stringValue(google, 'GOOGLE_APP_ID');
  assert.ok(appId && ios.includes(appId), 'Firebase iOS app IDs must match.');
  assert.equal(stringValue(google, 'PROJECT_ID'), 'trustkeyper');
  assert.ok(ios.includes("projectId: 'trustkeyper'"), 'iOS must use the same Firebase project.');
  const android = JSON.parse(read(`${prefix}/android/app/google-services.json`));
  assert.equal(android.project_info.project_id, 'trustkeyper');
  assert.equal(stringValue(google, 'BUNDLE_ID'), 'com.trustkeyper.mobile');
  const configurations = runnerConfigurations(project);
  assert.equal(configurations.length, 6, 'Validate all six Runner configurations.');
  for (const mode of ['Debug', 'Profile', 'Release']) {
    const original = configurations.filter(config => config.name === mode);
    assert.equal(original.length, 1, `One original ${mode} Runner configuration must exist.`);
    assert.match(original[0].body, /PRODUCT_BUNDLE_IDENTIFIER = com\.trustkeyper\.mobile;/, 'Original app bundle identity must match its Firebase configuration.');
    assert.match(original[0].body, /CODE_SIGN_ENTITLEMENTS = Runner\/Runner\.entitlements;/, 'Every original configuration needs its entitlements.');
  }
  const legacySettings = read(`${prefix}/ios/Flutter/TrustKeyper.xcconfig`);
  const runner = read(`${prefix}/ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme`);
  for (const [action, mode] of Object.entries({ Launch: 'Debug', Profile: 'Profile', Archive: 'Release' })) {
    assert.match(runner, new RegExp(`<${action}Action[^>]*buildConfiguration\\s*=\\s*"${mode}"`),
      `Runner ${action} must use the production ${mode} configuration.`);
  }
  assert.match(legacySettings, /^FLAVOR =[ \t]*$/m, 'Runner must clear the previous staging flavor.');
  assert.match(legacySettings, /^FLUTTER_TARGET = lib\/main\.dart$/m, 'Runner must use the production entry point.');
  for (const mode of ['Debug', 'Profile', 'Release']) {
    const settings = read(`${prefix}/ios/Flutter/${mode}.xcconfig`);
    assert.match(settings, /#include "Generated\.xcconfig"[\s\S]*#include "TrustKeyper\.xcconfig"/,
      'Runner must override the previous Flutter build settings.');
  }
  assert.ok(info.includes('<string>$(TRUSTKEYPER_FIREBASE_AUTH_SCHEME)</string>'), 'Register the Firebase phone-auth callback scheme.');
  assert.ok(legacySettings.includes(`TRUSTKEYPER_FIREBASE_AUTH_SCHEME = app-${appId.replaceAll(':', '-')}`), 'Use the Firebase phone-auth callback scheme for the original app.');
  assert.ok(info.includes('<string>$(TRUSTKEYPER_APP_SCHEME)</string>'), 'Register the same app-open scheme as Android.');
  assert.match(legacySettings, /^TRUSTKEYPER_APP_SCHEME = trustkeyper$/m);
  const delegate = read(`${prefix}/ios/Runner/AppDelegate.swift`);
  assert.match(delegate, /FirebaseAuthCallbackPlugin\.register\(with: registrar\)[\s\S]*GeneratedPluginRegistrant\.register/,
    'Register native auth callback ownership before the other plugins.');
  assert.match(delegate, /registrar\.publish\(plugin\)/, 'Retain the native auth callback handler.');
  assert.match(delegate, /registrar\.addApplicationDelegate\(plugin\)/, 'Forward legacy auth callbacks.');
  assert.match(delegate, /registrar\.addSceneDelegate\(plugin\)/, 'Forward scene auth callbacks.');
  assert.match(delegate, /Auth\.auth\(app: app\)\.canHandle\(url\)/, 'Deliver reCAPTCHA callbacks to Firebase Auth.');
  assert.match(delegate, /openURLContexts[\s\S]*return handleCallbacks\(urlContexts\.map/, 'Consume warm scene callbacks.');
  assert.match(delegate, /willConnectTo[\s\S]*return handleCallbacks\(connectionOptions\?\.urlContexts\.map/,
    'Consume cold scene callbacks before automatic page routing.');
  assert.doesNotMatch(info, /<key>FlutterDeepLinkingEnabled<\/key>\s*<false\s*\/>/,
    'Do not disable normal app deep links to mask the auth callback.');
  assert.doesNotMatch(delegate, /print\(|NSLog\(/, 'Never log auth callback URLs or their verification tokens.');
  assert.ok(stringValue(info, 'NSCameraUsageDescription'), 'Explain document/property camera access.');
  assert.ok(stringValue(info, 'NSPhotoLibraryUsageDescription'), 'Explain document/property photo access.');
  assert.match(info, /<key>UIBackgroundModes<\/key>\s*<array>[\s\S]*?<string>remote-notification<\/string>/);
  assert.doesNotMatch(info, /<key>FirebaseAppDelegateProxyEnabled<\/key>\s*<false\s*\/>/);
  assert.equal(stringValue(entitlements, 'aps-environment'), 'development');
  assert.equal(stringValue(entitlements, 'com.apple.developer.devicecheck.appattest-environment'), 'production');
  assert.match(read(`${prefix}/ios/Podfile`), /platform :ios, '15\.0'/);
  assert.doesNotMatch(project, /FlutterGeneratedPluginSwiftPackage/);
  assert.ok(read(`${prefix}/ios/Flutter/Debug.xcconfig`).includes('Pods-Runner.debug.xcconfig'));
  assert.ok(read(`${prefix}/ios/Flutter/Release.xcconfig`).includes('Pods-Runner.release.xcconfig'));
  assert.ok(read(`${prefix}/ios/Flutter/Profile.xcconfig`).includes('Pods-Runner.profile.xcconfig'));
  const tk2Settings = read(`${prefix}/ios/Flutter/TK2.xcconfig`);
  const staging = xcSettings(tk2Settings);
  const tk2Scheme = read(`${prefix}/ios/Runner.xcodeproj/xcshareddata/xcschemes/tk2.xcscheme`);
  const podfile = read(`${prefix}/ios/Podfile`);
  assert.match(tk2Settings, /^FLUTTER_TARGET = lib\/main_tk2\.dart$/m);
  assert.match(tk2Settings, /^FLAVOR = tk2$/m);
  assert.equal(staging.TRUSTKEYPER_FIREBASE_PROJECT_ID, 'trustkeyper-app-staging', 'Keep iOS staging on the staging Firebase project.');
  assert.equal(staging.TRUSTKEYPER_FIREBASE_BUNDLE_ID, 'com.trustkeyper.tk2', 'Keep the existing staging Apple identity.');
  assert.equal(staging.TRUSTKEYPER_FIREBASE_STORAGE_BUCKET, 'trustkeyper-app-staging.firebasestorage.app');
  assert.equal(staging.TRUSTKEYPER_FIREBASE_SENDER_ID, '882743913919');
  assert.match(staging.TRUSTKEYPER_FIREBASE_APP_ID, /^1:882743913919:ios:[a-f0-9]{16,40}$/);
  assert.equal(staging.TRUSTKEYPER_FIREBASE_AUTH_SCHEME, 'app-' + staging.TRUSTKEYPER_FIREBASE_APP_ID.replaceAll(':', '-'), 'Staging phone-auth callback must match the selected Firebase app.');
  assert.equal(staging.TRUSTKEYPER_APP_NAME, 'TrustKeyper');
  assert.equal(staging.CODE_SIGN_ENTITLEMENTS, 'Runner/Runner.entitlements', 'All staging modes inherit their push/App Attest entitlements.');
  assert.match(read(`${prefix}/lib/src/tk2/tk2_cloud.dart`), /TK2_IOS_BUNDLE_ID', defaultValue: 'com\.trustkeyper\.tk2'/, 'Shared Flutter iOS initialization must accept the staging bundle.');
  assert.match(project, /Runner\/GoogleService-Info-TK2\.plist/);
  for (const field of ['TRUSTKEYPER_FIREBASE_PROJECT_ID', 'TRUSTKEYPER_FIREBASE_APP_ID',
    'TRUSTKEYPER_FIREBASE_STORAGE_BUCKET', 'TRUSTKEYPER_FIREBASE_SENDER_ID']) {
    assert.ok(project.includes('$' + field), 'Native copy phase must verify the full staging identity: ' + field);
  }
  assert.doesNotMatch(project, /GoogleService-Info\.plist in Resources/, 'Only the selected Firebase copy phase may populate the built app.');
  const bootstrap = read('scripts/bootstrap-macos.sh');
  assert.ok(bootstrap.includes('python3 "$root/scripts/prepare-ios-staging.py"'), 'Bootstrap must use the validated staging downloader.');
  assert.doesNotMatch(bootstrap, /a8c6b642121dd325d4c50a/, 'Do not download the staging Firebase app registered for the other bundle.');
  const prepare = read('scripts/prepare-ios-staging.py');
  assert.ok(prepare.includes('apps/flutter_app/ios/Flutter/TK2.xcconfig'), 'Downloader must use the shared native settings.');
  const compile = read('scripts/build-ios-staging.sh');
  assert.ok(compile.includes('bootstrap-macos.sh" tk2') && compile.includes('--flavor tk2 --target lib/main_tk2.dart'), 'Compile with the staging scheme and shared Flutter entry point.');
  for (const mode of ['Debug', 'Profile', 'Release']) {
    const native = configurations.filter(config => config.name === mode + '-tk2');
    assert.equal(native.length, 1, `One staging ${mode} Runner configuration must exist.`);
    assert.match(native[0].body, /PRODUCT_BUNDLE_IDENTIFIER = "\$\(TRUSTKEYPER_FIREBASE_BUNDLE_ID\)";/, 'Staging native bundle must inherit the shared settings.');
    assert.ok(native[0].body.includes(`/* ${mode}-tk2.xcconfig */`), 'Staging mode must load its xcconfig.');
    assert.match(tk2Scheme, new RegExp(`buildConfiguration = "${mode}-tk2"`));
    assert.ok(podfile.includes(`'${mode}-tk2' => :${mode === 'Debug' ? 'debug' : 'release'}`));
    const settings = read(`${prefix}/ios/Flutter/${mode}-tk2.xcconfig`);
    assert.ok(settings.includes(`Pods-Runner.${mode.toLowerCase()}-tk2.xcconfig`));
    assert.match(settings, /#include "Generated\.xcconfig"\s+#include "TK2\.xcconfig"/);
    assert.match(read(`${prefix}/ios/Flutter/${mode}.xcconfig`), /#include "TrustKeyper\.xcconfig"/);
  }
  assert.match(read(`${prefix}/pubspec.yaml`), /enable-swift-package-manager: false/);
  const version = read('.flutter-version').trim();
  assert.equal(version, JSON.parse(read('.fvmrc')).flutter);
  return { flutter: version, project: 'trustkeyper', bundleId: 'com.trustkeyper.mobile', minimumIos: '15.0',
    staging: { project: staging.TRUSTKEYPER_FIREBASE_PROJECT_ID, bundleId: staging.TRUSTKEYPER_FIREBASE_BUNDLE_ID,
      appId: staging.TRUSTKEYPER_FIREBASE_APP_ID, displayName: staging.TRUSTKEYPER_APP_NAME } };
}

module.exports = { checkIosConfiguration };
if (require.main === module) {
  console.log('iOS configuration checks passed:', checkIosConfiguration());
}
