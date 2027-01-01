import 'dart:async';
import 'dart:typed_data';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:trustkeyper/src/core/theme/app_theme.dart';
import 'package:trustkeyper/src/features/auth/data/firebase_auth_service.dart';
import 'package:trustkeyper/src/features/broker/data/broker_papers.dart';
import 'package:trustkeyper/src/features/broker/data/broker_repository.dart';
import 'package:trustkeyper/src/features/broker/data/private_documents.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_access_gate.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_onboarding.dart';
import 'package:trustkeyper/src/tk2/tk2_payout.dart';
import 'package:trustkeyper/src/tk2/tk2_store.dart';

class MemoryStore implements PrivateDocumentStore {
  final files = <String, DocumentFile>{};
  bool offline = false;
  @override
  Future<PrivateDocument?> metadata(String path) async => files[path] == null
      ? null
      : PrivateDocument(name: 'x', size: 1, contentType: 'image/jpeg');
  @override
  Future<Uint8List> read(String path) async => files[path]!.bytes;
  @override
  Future<void> write(String path, DocumentFile file, void Function(double) p) {
    if (offline) throw const DocumentFailure('No internet.');
    files[path] = file;
    return Future.value();
  }

  @override
  Future<void> remove(String path) async => files.remove(path);
}

Uint8List picture({bool dark = false}) {
  final image = img.Image(width: 1000, height: 640);
  for (final p in image) {
    final v = dark ? 5 : ((p.x ~/ 20 + p.y ~/ 20).isEven ? 235 : 90);
    p.setRgb(v, v, v);
  }
  return img.encodeJpg(image);
}

class PhoneUser extends Fake implements User {
  @override
  String? phoneNumber;
}

class PhoneAuth extends Fake implements FirebaseAuthService {
  PhoneAuth(this.added);
  final void Function(String) added;
  final user = PhoneUser();
  String? asked;
  @override
  User? get currentUser => user;
  var offline = true;
  @override
  Future<bool> saveLinkedPhone() async {
    if (offline) throw Exception('offline');
    added(user.phoneNumber!);
    return true;
  }

  @override
  dynamic noSuchMethod(Invocation call) {
    final named = call.namedArguments;
    if (call.memberName == #requestPhoneOtp) {
      expect(named[#linkToCurrentUser], isTrue);
      asked = named[#phoneNumber] as String;
      (named[#onCodeSent] as void Function())();
      return Future<void>.value();
    }
    return super.noSuchMethod(call);
  }

  @override
  Future<AuthResult> verifyPhoneOtp(
    String code, {
    bool linkToCurrentUser = false,
  }) async {
    if (code != '123456') throw const FirebaseAuthFailure('Wrong code.');
    user.phoneNumber = '+91$asked';
    return const AuthResult(route: '/broker');
  }
}

const shutterKey = ValueKey('shutter');

void main() {
  late MemoryStore store;
  late Map<String, dynamic> bank;
  late List<bool> opened;
  late List<({bool camera, bool front})> taken;
  late Uint8List next;
  bool? result;
  late List<Map<String, dynamic>> passedOn;
  late StreamController<String> phoneAdded;
  var login = '+919000000123';
  var approvals = 0, canApprove = true;
  BrokerProfile profile(String phone) => BrokerProfile(
    displayName: 'Asha Rao',
    email: '',
    phone: phone,
    approvalStatus: 'pending',
  );
  final clear = picture(), dark = picture(dark: true);

  late Tk2Store records;
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    records = Tk2Store.brokerSession('b1');
    await records.setBroker('Asha Rao', '+919000000123');
    Tk2Payout.live = records;
    addTearDown(() => Tk2Payout.live = null);
    store = MemoryStore();
    bank = {'state': 'new'};
    approvals = 0;
    canApprove = true;
    opened = [];
    taken = [];
    next = clear;
    result = null;
    passedOn = [];
    login = '+919000000123';
    phoneAdded = StreamController<String>.broadcast();
    takeOnboardingPhoto = ({required camera, front = false}) async {
      taken.add((camera: camera, front: front));
      return next;
    };
  });

  Future<void> start(
    WidgetTester tester, {
    Size size = const Size(390, 844),
  }) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      MaterialApp(
        theme: AppTheme.light,
        // Around the navigator, like the live broker routes.
        builder: (_, child) => BrokerAccessGate(
          profiles: () async* {
            yield profile(login);
            yield* phoneAdded.stream.map(profile);
          },
          submitBank: (data) async {
            passedOn.add(data);
            return bank = {'state': 'pending'};
          },
          checkBank: () async => bank,
          approve: () async {
            approvals++;
            if (!canApprove) throw Exception('not now');
            bank = {'state': 'new'};
          },
          signOut: () async {},
          papers: BrokerPapers(uid: 'b1', store: store, currentUid: () => 'b1'),
          openBank: (_, edit) async {
            opened.add(edit);
            bank = {'state': 'pending'};
          },
          child: child!,
        ),
        home: Scaffold(
          body: Builder(
            builder: (context) => ListView(
              children: [
                const OnboardingBanner(),
                TextButton(
                  onPressed: () async => result = await brokerReady(
                    context,
                    reason:
                        'To send a property to a house owner, finish these steps.',
                  ),
                  child: const Text('Send to owner'),
                ),
                TextButton(
                  onPressed: () async => result = await tenantLinkReady(
                    context,
                    reason: 'To send to a tenant, finish these steps.',
                  ),
                  child: const Text('Send to tenant'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  // Photo checks run off the test clock.
  Future<void> settle(WidgetTester tester, Finder until) async {
    for (var i = 0; i < 80 && until.evaluate().isEmpty; i++) {
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 50)),
      );
      await tester.pump(const Duration(milliseconds: 50));
    }
    await tester.pump(const Duration(milliseconds: 400));
    expect(until, findsOneWidget);
  }

  // No camera here, so the shutter opens the phone's own one.
  Future<void> shoot(WidgetTester tester) async {
    final shutter = find.byKey(shutterKey);
    await settle(tester, shutter);
    await settle(
      tester,
      find.byWidgetPredicate(
        (w) => w is InkResponse && w.key == shutterKey && w.onTap != null,
      ),
    );
    await tester.tap(shutter);
    await tester.pump();
  }

  Future<void> addCard(WidgetTester tester, String side, Finder until) async {
    await tester.tap(find.text(side));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Take photo'));
    await shoot(tester);
    await settle(tester, until);
    // The camera page has closed.
    await tester.pumpAndSettle();
  }

  testWidgets('Aadhaar, photo and bank follow one another from the banner', (
    tester,
  ) async {
    await start(tester);
    expect(
      find.text('0 of 3 done · Aadhaar, photo, bank or UPI'),
      findsOneWidget,
    );
    await tester.tap(find.text('Complete your onboarding'));
    await tester.pumpAndSettle();
    expect(find.text('3 steps to get paid'), findsOneWidget);
    await tester.tap(find.text('Start'));
    await tester.pumpAndSettle();

    await addCard(
      tester,
      'Add photo of the front',
      find.text('Photo is clear'),
    );
    await tester.tap(find.text('Next: back of the card'));
    await tester.pumpAndSettle();
    await addCard(tester, 'Add photo of the back', find.text('Photo is clear'));
    await tester.tap(find.text('Continue'));
    await tester.pump();
    await shoot(tester);
    await settle(tester, find.text('Where should we send your money?'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('UPI'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, 'asha@ybl');
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Save UPI ID'));
    await tester.tap(find.text('Save UPI ID'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Done'));
    await tester.pump();
    await settle(tester, find.text('You’re all set'));

    expect(taken.last, (camera: true, front: true));
    // Razorpay is never asked.
    expect(opened, isEmpty);
    expect(store.files.keys, {
      'users/b1/documents/onboarding/aadhaar-front',
      'users/b1/documents/onboarding/aadhaar-back',
      'users/b1/documents/onboarding/selfie',
    });
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('onboarding-banner')), findsNothing);
    await tester.tap(find.text('Send to owner'));
    await tester.pumpAndSettle();
    expect(result, isTrue);
    // Only UPI: the home can go out, but the broker is told what is missing.
    await tester.tap(find.text('Send to tenant'));
    await tester.pumpAndSettle();
    expect(
      find.textContaining('turn on booking, add a bank account'),
      findsOneWidget,
    );
    await tester.tap(find.text('Send now'));
    await tester.pumpAndSettle();
    expect(result, isTrue);
    expect(passedOn, isEmpty);
  });

  void savePapers() {
    for (final paper in BrokerPaper.values) {
      store.files['users/b1/documents/onboarding/${paper.file}'] = DocumentFile(
        name: 'x.jpg',
        bytes: clear,
      );
    }
  }

  testWidgets('the saved bank goes to Razorpay once, without typing again', (
    tester,
  ) async {
    savePapers();
    await records.saveAccount({'email': 'asha@example.org'});
    await tk2SavePayout(
      records,
      Tk2Payout.of(records.account).put(
        const Tk2PayoutMethod({
          'id': 'b',
          'type': 'bank',
          'holder': 'Asha Rao',
          'accountNumber': '302145897766',
          'ifsc': 'SBIN0020154',
          'consentAt': 1,
        }),
      ),
    );
    await start(tester);
    for (var i = 0; i < 2; i++) {
      await tester.tap(find.text('Send to tenant'));
      await tester.pumpAndSettle();
      // Told once, not on every share.
      final notice = find.textContaining('starts when your bank is checked');
      expect(notice, i == 0 ? findsOneWidget : findsNothing);
      if (i == 0) {
        await tester.tap(find.text('Send now'));
        await tester.pumpAndSettle();
      }
      expect(result, isTrue);
    }
    expect(passedOn, [
      {
        'name': 'Asha Rao',
        'email': 'asha@example.org',
        'number': '302145897766',
        'confirmNumber': '302145897766',
        'ifsc': 'SBIN0020154',
        'consent': true,
      },
    ]);
    expect(opened, isEmpty);
  });

  for (final works in [true, false]) {
    testWidgets(
      'a finished onboarding is approved by itself${works ? '' : ', or keeps waiting'}',
      (tester) async {
        savePapers();
        canApprove = works;
        bank = {'state': 'profile'};
        await records.saveAccount({'email': 'asha@example.org'});
        await tk2SavePayout(
          records,
          Tk2Payout.of(records.account).put(
            const Tk2PayoutMethod({
              'id': 'b',
              'type': 'bank',
              'holder': 'Asha Rao',
              'accountNumber': '302145897766',
              'ifsc': 'SBIN0020154',
              'consentAt': 1,
            }),
          ),
        );
        await start(tester);
        await tester.tap(find.text('Send to tenant'));
        await tester.pumpAndSettle();
        expect(approvals, 1);
        // Approved: the bank goes on to Razorpay without another step.
        expect(passedOn, hasLength(works ? 1 : 0));
        expect(
          find.textContaining(
            works ? 'when your bank is checked' : 'approves your account',
          ),
          findsOneWidget,
        );
      },
    );
  }

  testWidgets('waiting for approval with only a UPI ID asks for a bank too', (
    tester,
  ) async {
    savePapers();
    await tk2SavePayout(
      records,
      Tk2Payout.of(records.account).put(
        const Tk2PayoutMethod({'id': 'u', 'type': 'upi', 'upiId': 'asha@ybl'}),
      ),
    );
    bank = {'state': 'profile'};
    await start(tester);
    await tester.tap(find.text('Send to tenant'));
    await tester.pumpAndSettle();
    expect(find.textContaining('has to approve your account'), findsOneWidget);
    await tester.tap(find.text('Add bank'));
    await tester.pumpAndSettle();
    expect(find.byType(Tk2DirectPayoutScreen), findsOneWidget);
    expect(approvals, 0);
  });

  testWidgets('an email login adds the phone once, in the onboarding', (
    tester,
  ) async {
    login = '';
    savePapers();
    final auth = PhoneAuth(phoneAdded.add);
    onboardingAuth = () => auth;
    await start(tester);
    await tester.tap(find.byKey(const ValueKey('onboarding-banner')));
    await tester.pumpAndSettle();
    expect(find.text('4 steps to get paid'), findsOneWidget);
    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '12');
    await tester.tap(find.text('Get OTP'));
    await tester.pumpAndSettle();
    expect(find.text('Enter a valid 10-digit mobile number'), findsOneWidget);
    await tester.enterText(find.byType(TextField), '9000000123');
    await tester.tap(find.text('Get OTP'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), '000000');
    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    expect(find.text('Wrong code.'), findsOneWidget);
    await tester.enterText(find.byType(TextField), '123456');
    await tester.tap(find.text('Continue'));
    await tester.pumpAndSettle();
    expect(find.textContaining('did not save'), findsOneWidget);
    // Trying again saves it, without a second code.
    auth.offline = false;
    await tester.tap(find.text('Get OTP'));
    await tester.pumpAndSettle();
    expect(find.text('Where should we send your money?'), findsOneWidget);
    expect(records.brokerPhone, '+919000000123');
  });

  testWidgets('an unclear photo is explained and never saved', (tester) async {
    await start(tester);
    await tester.tap(find.byKey(const ValueKey('onboarding-banner')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Start'));
    await tester.pumpAndSettle();
    next = dark;
    await addCard(
      tester,
      'Add photo of the front',
      find.text('Photo is not clear'),
    );
    expect(find.text('Too dark'), findsOneWidget);
    expect(store.files, isEmpty);
    next = clear;
    await addCard(tester, 'Take again', find.text('Photo is clear'));
    expect(store.files, hasLength(1));
  });

  testWidgets('a photo that did not save says so', (tester) async {
    await start(tester);
    await tester.tap(find.byKey(const ValueKey('onboarding-banner')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Start'));
    await tester.pumpAndSettle();
    store.offline = true;
    await addCard(tester, 'Add photo of the front', find.text('No internet.'));
    expect(store.files, isEmpty);
  });

  testWidgets('sending to an owner asks for onboarding until bank verified', (
    tester,
  ) async {
    await start(tester, size: const Size(320, 640));
    await tester.tap(find.text('Send to owner'));
    await tester.pumpAndSettle();
    expect(
      find.textContaining('To send a property to a house owner'),
      findsOneWidget,
    );
    await tester.pageBack();
    await tester.pumpAndSettle();
    expect(result, isFalse);
    // Verified elsewhere in the meantime: the tap goes straight through.
    bank = {'state': 'verified'};
    await tester.tap(find.text('Send to owner'));
    await tester.pumpAndSettle();
    expect(result, isTrue);
    expect(find.text('3 steps to get paid'), findsNothing);
    // The banner still asks for the missing photos.
    expect(
      find.text('1 of 3 done · Aadhaar, photo, bank or UPI'),
      findsOneWidget,
    );
  });

  testWidgets('the banner goes away when everything is done', (tester) async {
    bank = {'state': 'verified'};
    for (final paper in BrokerPaper.values) {
      store.files['users/b1/documents/onboarding/${paper.file}'] = DocumentFile(
        name: 'x.jpg',
        bytes: clear,
      );
    }
    await start(tester);
    expect(find.byKey(const ValueKey('onboarding-banner')), findsNothing);
  });

  testWidgets(
    'a bank account and email are saved once, and UPI can be added too',
    (tester) async {
      tester.view.physicalSize = const Size(390, 1400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(
        MaterialApp(
          theme: AppTheme.light,
          home: Tk2DirectPayoutScreen(
            store: records,
            lookup: (_) async =>
                (bank: 'State Bank of India', branch: 'Gachibowli', city: ''),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Bank'));
      await tester.pumpAndSettle();
      final fields = find.byType(TextFormField);
      expect(fields, findsNWidgets(5));
      await tester.enterText(fields.at(1), 'asha@example.org');
      await tester.enterText(fields.at(2), '302145897766');
      await tester.enterText(fields.at(3), '302145897760');
      await tester.enterText(fields.at(4), 'sbin0020154');
      await tester.tap(find.byType(Checkbox));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save bank account'));
      await tester.pumpAndSettle();
      expect(
        find.text('Numbers are not the same. Check again.'),
        findsOneWidget,
      );
      expect(Tk2Payout.saved, isFalse);
      await tester.enterText(fields.at(3), '302145897766');
      await tester.tap(find.text('Save bank account'));
      await tester.pumpAndSettle();
      final saved = Tk2Payout.of(records.account).main!;
      expect(saved.ifsc, 'SBIN0020154');
      expect(saved.bank, 'State Bank of India');
      expect(records.account['email'], 'asha@example.org');
      expect(find.text('Add another way'), findsOneWidget);
      expect(find.text('Done'), findsOneWidget);
    },
  );
}
