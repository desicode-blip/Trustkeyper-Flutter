import 'dart:async';

import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:url_launcher/url_launcher.dart';

// The in-app camera, adapted from the Washkrew captain app: the live picture
// fills the screen, with a dashed guide and short text on top of it.

/// Replaced in tests.
GuideCamera Function() newGuideCamera = GuideCamera.new;

/// [denied]: the person refused the camera. [failed]: no camera to use.
class GuideCamera extends ChangeNotifier {
  CameraController? _camera;
  bool ready = false, denied = false, failed = false;
  bool _disposed = false, _wanted = false;
  int _generation = 0;
  Future<void>? _starting;

  Future<void> start({bool front = false}) {
    if (_disposed) return Future.value();
    _wanted = true;
    if (ready) return Future.value();
    final pending = _starting;
    if (pending != null) {
      // Stopped while it was opening, such as by the permission question.
      return pending.then((_) {
        if (!_disposed && _wanted && !ready && !denied && !failed) {
          return start(front: front);
        }
      });
    }
    final task = _open(front, ++_generation);
    _starting = task;
    return task.whenComplete(() {
      if (identical(_starting, task)) _starting = null;
    });
  }

  Future<void> _open(bool front, int generation) async {
    bool stale() => _disposed || !_wanted || generation != _generation;
    CameraController? opening;
    denied = failed = false;
    notifyListeners();
    try {
      final cameras = await availableCameras();
      if (stale()) return;
      if (cameras.isEmpty) {
        failed = true;
        return;
      }
      final want = front ? CameraLensDirection.front : CameraLensDirection.back;
      opening = CameraController(
        cameras.firstWhere(
          (c) => c.lensDirection == want,
          orElse: () => cameras.first,
        ),
        ResolutionPreset.veryHigh,
        enableAudio: false,
        imageFormatGroup: kIsWeb ? null : ImageFormatGroup.jpeg,
      );
      await opening.initialize();
      if (stale()) return;
      await opening.setFlashMode(FlashMode.off).catchError((Object _) {});
      if (stale()) return;
      _camera = opening;
      ready = true;
    } on CameraException catch (e) {
      if (stale()) return;
      denied =
          e.code.contains('AccessDenied') ||
          e.code.contains('AccessRestricted') ||
          e.code.contains('NotAllowed');
      failed = !denied;
    } catch (_) {
      if (!stale()) failed = true;
    } finally {
      if (!identical(opening, _camera)) await _release(opening);
      if (!_disposed) notifyListeners();
    }
  }

  /// Takes the photo and holds the picture still. Null when not ready.
  Future<Uint8List?> capture() async {
    final camera = _camera;
    if (!ready || camera == null || camera.value.isTakingPicture) return null;
    final bytes = await (await camera.takePicture()).readAsBytes();
    if (identical(camera, _camera)) {
      await camera.pausePreview().catchError((Object _) {});
    }
    return bytes;
  }

  /// Moves again after [capture], for another try.
  Future<void> resume() async {
    await _camera?.resumePreview().catchError((Object _) {});
  }

  /// Lets go of the camera while the app is in the background.
  Future<void> stop() async {
    _wanted = false;
    _generation++;
    final camera = _camera;
    _camera = null;
    ready = false;
    if (!_disposed) notifyListeners();
    await _release(camera);
  }

  Future<void> _release(CameraController? camera) async {
    try {
      await camera?.dispose();
    } catch (_) {
      // A failed start may already have let go of it.
    }
  }

  /// The live picture, filling the box it is placed in.
  Widget preview() {
    final camera = _camera;
    if (camera == null || !camera.value.isInitialized) {
      return const SizedBox.expand();
    }
    // The size is given lying down; the screen stands up.
    final size = camera.value.previewSize ?? const Size(16, 9);
    return ClipRect(
      child: FittedBox(
        fit: BoxFit.cover,
        child: SizedBox(
          width: kIsWeb ? size.width : size.height,
          height: kIsWeb ? size.height : size.width,
          child: CameraPreview(camera),
        ),
      ),
    );
  }

  @override
  void dispose() {
    _disposed = true;
    _wanted = false;
    _generation++;
    final camera = _camera;
    _camera = null;
    ready = false;
    _release(camera);
    super.dispose();
  }
}

enum GuideShape {
  face(Size(246, 322)),
  card(Size(342, 216));

  const GuideShape(this.size);
  final Size size;
}

class GuidedCameraScreen extends StatefulWidget {
  const GuidedCameraScreen({
    required this.title,
    required this.hint,
    required this.shape,
    required this.onPhoto,
    required this.phoneCamera,
    this.front = false,
    this.progress,
    super.key,
  });

  final String title, hint;
  final GuideShape shape;
  final bool front;
  final Widget? progress;

  /// Uses the photo. Returns what went wrong, for another try, or null.
  final Future<String?> Function(Uint8List bytes) onPhoto;

  /// The phone's own camera app, when the live picture can't start.
  final Future<Uint8List?> Function() phoneCamera;

  @override
  State<GuidedCameraScreen> createState() => _GuidedCameraState();
}

class _GuidedCameraState extends State<GuidedCameraScreen>
    with WidgetsBindingObserver {
  static const _ink = Color(0xFFE4E8EC);
  static const _shadow = [Shadow(color: Color(0xB3000000), blurRadius: 6)];

  final camera = newGuideCamera();
  Uint8List? photo;
  bool busy = false;
  String? error;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    camera.addListener(_changed);
    unawaited(camera.start(front: widget.front));
  }

  void _changed() {
    if (mounted) setState(() {});
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      if (!busy) unawaited(camera.start(front: widget.front));
    } else if (state == AppLifecycleState.inactive ||
        state == AppLifecycleState.paused) {
      unawaited(camera.stop());
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    camera.removeListener(_changed);
    camera.dispose();
    super.dispose();
  }

  Future<void> _settings() async {
    try {
      // Android has no such link; the text below says where to go.
      if (defaultTargetPlatform == TargetPlatform.iOS &&
          await launchUrl(Uri.parse('app-settings:'))) {
        return;
      }
    } catch (_) {
      // Not opened: same text.
    }
    if (mounted) {
      setState(() => error = 'Open your phone settings and allow Camera.');
    }
  }

  Future<void> _shoot() async {
    if (busy) return;
    if (camera.denied) return _settings();
    if (!camera.ready && !camera.failed) return;
    setState(() {
      busy = true;
      error = null;
    });
    String? problem;
    try {
      final bytes = camera.ready
          ? await camera.capture()
          : await widget.phoneCamera();
      if (!mounted || bytes == null) return;
      setState(() => photo = bytes);
      problem = await widget.onPhoto(bytes);
    } catch (_) {
      problem = 'The photo was not taken. Try again.';
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
          error = problem;
          photo = null;
        });
        if (camera.ready) {
          unawaited(camera.resume());
        } else if (!camera.failed) {
          unawaited(camera.start(front: widget.front));
        }
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final starting = !camera.ready && !camera.denied && !camera.failed && !busy;
    final saving = busy && photo != null;
    final text =
        error ??
        (saving
            ? 'Saving your photo…'
            : camera.denied
            ? 'TrustKeyper needs your camera for this photo.'
            : widget.hint);
    return PopScope(
      canPop: !busy,
      child: Scaffold(
        backgroundColor: const Color(0xFF11181F),
        extendBodyBehindAppBar: true,
        appBar: AppBar(
          title: Text(widget.title, style: const TextStyle(shadows: _shadow)),
          centerTitle: true,
          backgroundColor: Colors.transparent,
          surfaceTintColor: Colors.transparent,
          elevation: 0,
          scrolledUnderElevation: 0,
          foregroundColor: Colors.white,
          systemOverlayStyle: SystemUiOverlayStyle.light,
        ),
        body: Stack(
          fit: StackFit.expand,
          children: [
            if (camera.ready)
              ExcludeSemantics(child: camera.preview())
            else if (photo != null)
              Image.memory(photo!, fit: BoxFit.cover),
            // Keeps the grey text and lines readable on a bright picture.
            const ColoredBox(
              key: ValueKey('camera-shade'),
              color: Color(0x1A000000),
            ),
            SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
                child: Column(
                  children: [
                    ?widget.progress,
                    Expanded(
                      child: Center(
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          child: CustomPaint(
                            size: widget.shape.size,
                            painter: _Guide(widget.shape, _ink),
                          ),
                        ),
                      ),
                    ),
                    Semantics(
                      liveRegion: true,
                      child: Text(
                        text,
                        textAlign: TextAlign.center,
                        style: TextStyle(
                          fontSize: 17,
                          height: 24 / 17,
                          fontWeight: FontWeight.w500,
                          color: error == null ? _ink : const Color(0xFFFFB4AB),
                          shadows: _shadow,
                        ),
                      ),
                    ),
                    if (camera.denied)
                      TextButton(
                        onPressed: _settings,
                        style: TextButton.styleFrom(
                          foregroundColor: Colors.white,
                        ),
                        child: const Text('Open Settings'),
                      ),
                    const SizedBox(height: 22),
                    Semantics(
                      button: true,
                      enabled: !busy && !starting,
                      label: 'Take photo',
                      child: InkResponse(
                        key: const ValueKey('shutter'),
                        onTap: busy || starting ? null : _shoot,
                        radius: 48,
                        child: Container(
                          width: 84,
                          height: 84,
                          padding: const EdgeInsets.all(5),
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            border: Border.all(color: Colors.white, width: 5),
                          ),
                          child: DecoratedBox(
                            decoration: const BoxDecoration(
                              color: Colors.white,
                              shape: BoxShape.circle,
                            ),
                            child: busy || starting
                                ? const Padding(
                                    padding: EdgeInsets.all(18),
                                    child: CircularProgressIndicator(
                                      strokeWidth: 3,
                                    ),
                                  )
                                : null,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Guide extends CustomPainter {
  const _Guide(this.shape, this.color);
  final GuideShape shape;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final box = Offset.zero & size;
    final path = Path();
    if (shape == GuideShape.face) {
      path.addOval(box);
    } else {
      path.addRRect(RRect.fromRectAndRadius(box, const Radius.circular(16)));
    }
    final shadow = Paint()
      ..color = const Color(0x80000000)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 4
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 3);
    final line = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round
      ..strokeWidth = 3;
    for (final m in path.computeMetrics()) {
      for (double d = 0; d < m.length; d += 14) {
        final dash = m.extractPath(d, d + 7);
        canvas
          ..drawPath(dash, shadow)
          ..drawPath(dash, line);
      }
    }
  }

  @override
  bool shouldRepaint(_Guide old) => old.shape != shape || old.color != color;
}
