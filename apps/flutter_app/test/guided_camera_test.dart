import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/core/media/guided_camera.dart';

class FakeCamera extends GuideCamera {
  FakeCamera({this.refuse = false});
  final bool refuse;
  int starts = 0, resumed = 0;
  bool? front;
  @override
  Future<void> start({bool front = false}) async {
    starts++;
    this.front = front;
    denied = refuse;
    ready = !refuse;
    notifyListeners();
  }

  @override
  Future<void> stop() async {
    ready = false;
    notifyListeners();
  }

  @override
  Future<Uint8List?> capture() async => Uint8List.fromList([1]);
  @override
  Future<void> resume() async => resumed++;
  @override
  Widget preview() =>
      const ColoredBox(key: ValueKey('live'), color: Colors.brown);
}

void main() {
  late FakeCamera camera;
  tearDown(() => newGuideCamera = GuideCamera.new);

  Future<void> open(
    WidgetTester tester,
    Future<String?> Function(Uint8List) onPhoto,
  ) async {
    newGuideCamera = () => camera;
    await tester.pumpWidget(
      MaterialApp(
        home: GuidedCameraScreen(
          title: 'Your photo',
          hint: 'Face inside the oval.',
          shape: GuideShape.face,
          front: true,
          onPhoto: onPhoto,
          phoneCamera: () async => fail('The live camera works'),
        ),
      ),
    );
    await tester.pump();
  }

  final shutter = find.byKey(const ValueKey('shutter'));

  testWidgets('the live picture fills the screen under a 10% shade', (
    tester,
  ) async {
    camera = FakeCamera();
    final shots = <Uint8List>[];
    await open(tester, (bytes) async {
      shots.add(bytes);
      return 'Too dark. Stand in light and take it again.';
    });
    final screen = tester.getSize(find.byType(Scaffold));
    expect(tester.getSize(find.byKey(const ValueKey('live'))), screen);
    final shade = find.byKey(const ValueKey('camera-shade'));
    expect(tester.getSize(shade), screen);
    expect(tester.widget<ColoredBox>(shade).color.a, closeTo(.1, .005));
    expect(camera.front, isTrue);
    expect(find.text('Face inside the oval.'), findsOneWidget);

    await tester.tap(shutter);
    await tester.pumpAndSettle();
    expect(shots, hasLength(1));
    expect(find.textContaining('Too dark'), findsOneWidget);
    expect(camera.resumed, 1);
  });

  testWidgets('the camera is let go in the background and comes back', (
    tester,
  ) async {
    camera = FakeCamera();
    await open(tester, (_) async => null);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    await tester.pump();
    expect(find.byKey(const ValueKey('live')), findsNothing);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump();
    expect(find.byKey(const ValueKey('live')), findsOneWidget);
    expect(camera.starts, 2);
  });

  testWidgets('a refused camera says what to do', (tester) async {
    camera = FakeCamera(refuse: true);
    await open(tester, (_) async => fail('No photo'));
    expect(find.textContaining('needs your camera'), findsOneWidget);
    expect(find.text('Open Settings'), findsOneWidget);
    await tester.tap(shutter);
    await tester.pumpAndSettle();
    expect(find.textContaining('allow Camera'), findsOneWidget);
  });
}
