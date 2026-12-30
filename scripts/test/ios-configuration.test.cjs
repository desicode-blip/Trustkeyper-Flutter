const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const { checkIosConfiguration } = require('../check-ios-configuration.cjs');

const root = path.resolve(__dirname, '../..');
const mutate = (target, transform) => relative => {
  const content = fs.readFileSync(path.join(root, relative), 'utf8');
  return relative === target ? transform(content) : content;
};

test('original and staging iOS configurations use their verified identities and pinned Flutter', () => {
  assert.deepEqual(checkIosConfiguration(), {
    flutter: '3.38.6', project: 'trustkeyper', bundleId: 'com.trustkeyper.mobile', minimumIos: '15.0',
    staging: { project: 'trustkeyper-app-staging', bundleId: 'com.trustkeyper.tk2',
      appId: '1:882743913919:ios:0e6387885a884e92d4c50a', displayName: 'TrustKeyper' },
  });
});

test('Runner cannot inherit the staging entry point or flavor', () => {
  const settings = 'apps/flutter_app/ios/Flutter/TrustKeyper.xcconfig';
  assert.throws(() => checkIosConfiguration(mutate(settings,
    content => content.replace('lib/main.dart', 'lib/main_tk2.dart'))), /production entry point/);
  assert.throws(() => checkIosConfiguration(mutate(settings,
    content => content.replace('FLAVOR =', 'FLAVOR = tk2'))), /staging flavor/);
});

test('a Runner launch accidentally set to staging fails even if the plist is correct', () => {
  const scheme = 'apps/flutter_app/ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme';
  assert.throws(() => checkIosConfiguration(mutate(scheme, content =>
    content.replace(/(<LaunchAction[^>]*buildConfiguration = ")Debug"/, '$1Debug-tk2"'))),
  /Runner Launch must use the production Debug/);
});

test('the primary mobile profile uses the release entry point without test flags', () => {
  const { configurations } = JSON.parse(fs.readFileSync(path.join(root, '.vscode/launch.json'), 'utf8'));
  const [live] = configurations;
  assert.match(live.name, /LIVE mobile/);
  assert.equal(live.cwd, '${workspaceFolder}/apps/flutter_app');
  assert.equal(live.program, 'lib/main.dart');
  assert.equal(live.deviceId, undefined);
  assert.equal(live.toolArgs, undefined);
  assert.equal(live.args, undefined);
  for (const profile of configurations.slice(1)) {
    assert.notEqual(profile.program, live.program);
    assert.match(profile.name, /test|demo/i);
  }
});

test('a staging callback from the other Firebase iOS app fails preflight', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Flutter/TK2.xcconfig',
    content => content.replace('app-1-882743913919-ios-0e6387885a884e92d4c50a', 'app-1-882743913919-ios-a8c6b642121dd325d4c50a'))), /callback must match/);
});

test('staging bundle inheritance and all three entitlement configurations remain mandatory', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner.xcodeproj/project.pbxproj',
    content => content.replace('PRODUCT_BUNDLE_IDENTIFIER = "$(TRUSTKEYPER_FIREBASE_BUNDLE_ID)";', 'PRODUCT_BUNDLE_IDENTIFIER = com.trustkeyper.mobile;'))), /inherit the shared settings/);
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Flutter/TK2.xcconfig',
    content => content.replace('CODE_SIGN_ENTITLEMENTS = Runner/Runner.entitlements', ''))), /inherit their push/);
});

test('the bootstrap cannot silently return to the old staging download or a production project', () => {
  assert.throws(() => checkIosConfiguration(mutate('scripts/bootstrap-macos.sh',
    content => content.replace('python3 "$root/scripts/prepare-ios-staging.py"', 'firebase apps:sdkconfig IOS oldApp'))), /validated staging downloader/);
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Flutter/TK2.xcconfig',
    content => content.replace('TRUSTKEYPER_FIREBASE_PROJECT_ID = trustkeyper-app-staging', 'TRUSTKEYPER_FIREBASE_PROJECT_ID = trustkeyper'))), /staging Firebase project/);
});

test('missing phone-auth callback fails preflight', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Flutter/TrustKeyper.xcconfig',
    content => content.replace('app-1-539073703501-ios-9efb50396fa9c31fc5b604', 'wrong-scheme'))), /callback scheme/);
});

test('missing camera disclosure fails preflight', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner/Info.plist',
    content => content.replace('NSCameraUsageDescription', 'MissingCameraDisclosure'))), /camera access/);
});

test('a different Firebase project fails instead of creating a second data universe', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/lib/firebase_options.dart',
    content => content.replaceAll("projectId: 'trustkeyper'", "projectId: 'wrong-project'"))), /same Firebase project/);
});

test('missing push entitlement fails preflight', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner/Runner.entitlements',
    content => content.replace('aps-environment', 'missing-aps-environment'))));
});

test('every original app configuration uses its checked-in entitlements', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner.xcodeproj/project.pbxproj',
    content => content.replace('CODE_SIGN_ENTITLEMENTS = Runner/Runner.entitlements;', ''))));
});

test('native auth callback handling is registered before Firebase plugins so consumed callbacks cannot fall through', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner/AppDelegate.swift',
    content => content.replace('FirebaseAuthCallbackPlugin.register(with: registrar)', ''))), /callback ownership/);
});

test('warm and cold scene callbacks must both reach the native auth handler', () => {
  for (const target of ['registrar.addSceneDelegate(plugin)', 'return handleCallbacks(urlContexts.map',
    'return handleCallbacks(connectionOptions?.urlContexts.map']) {
    assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner/AppDelegate.swift',
      content => content.replace(target, 'missingCallback'))));
  }
});

test('normal app links and Firebase callback privacy cannot be disabled to hide the routing failure', () => {
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner/Info.plist',
    content => content.replace('<key>LSRequiresIPhoneOS</key>', '<key>FlutterDeepLinkingEnabled</key><false/><key>LSRequiresIPhoneOS</key>'))), /normal app deep links/);
  assert.throws(() => checkIosConfiguration(mutate('apps/flutter_app/ios/Runner/AppDelegate.swift',
    content => content.replace('forwardToAuth(url)', 'print(url)\n      forwardToAuth(url)'))), /Never log auth/);
});
