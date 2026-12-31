import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;
import 'package:trustkeyper/src/core/theme/app_theme.dart';
import 'package:trustkeyper/src/features/broker/data/broker_papers.dart';
import 'package:trustkeyper/src/features/broker/data/broker_repository.dart';
import 'package:trustkeyper/src/features/broker/data/private_documents.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_access_gate.dart';
import 'package:trustkeyper/src/features/broker/presentation/broker_onboarding.dart';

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

void main() {
  late MemoryStore store;
  late Map<String, dynamic> bank;
  late List<bool> opened;
  late List<({bool camera, bool front})> taken;
  late Uint8List next;
  bool? result;
  final clear = picture(), dark = picture(dark: true);

  setUp(() {
    store = MemoryStore();
    bank = {'state': 'new'};
    opened = [];
    taken = [];
    next = clear;
    result = null;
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
          profiles: () => Stream.value(
            const BrokerProfile(
              displayName: 'Asha Rao',
              email: '',
              phone: '',
              approvalStatus: 'pending',
            ),
          ),
          checkBank: () async => bank,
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

  Future<void> addCard(WidgetTester tester, String side, Finder until) async {
    await tester.tap(find.text(side));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Take photo'));
    await tester.pump();
    await settle(tester, until);
  }

  testWidgets('Aadhaar, photo and bank follow one another from the banner', (
    tester,
  ) async {
    await start(tester);
    expect(find.text('0 of 3 done · Aadhaar, photo, bank'), findsOneWidget);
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
    await settle(tester, find.byKey(const ValueKey('take-selfie')));
    await tester.tap(find.byKey(const ValueKey('take-selfie')));
    await tester.pump();
    await settle(tester, find.text('Details submitted'));

    expect(taken.last, (camera: true, front: true));
    expect(opened, [false]);
    expect(store.files.keys, {
      'users/b1/documents/onboarding/aadhaar-front',
      'users/b1/documents/onboarding/aadhaar-back',
      'users/b1/documents/onboarding/selfie',
    });
    await tester.tap(find.text('OK'));
    await tester.pumpAndSettle();
    expect(find.text('Razorpay is checking your bank'), findsOneWidget);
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
    expect(find.text('1 of 3 done · Aadhaar, photo, bank'), findsOneWidget);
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
}
