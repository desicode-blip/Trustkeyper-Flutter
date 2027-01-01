import 'dart:typed_data';

import 'package:flutter/material.dart';

import '../core/widgets/primary_button.dart';
import '../tk2/tk2_cloud.dart';
import 'gate_pass_save_stub.dart' if (dart.library.js_interop) 'gate_pass_save_web.dart';

class TkwGatePass extends StatefulWidget {
  const TkwGatePass({super.key, required this.path, this.load = Tk2Cloud.readPrivateFile, this.save = saveGatePass});

  final String path;
  final Future<Uint8List> Function(String) load;
  final Future<void> Function(Uint8List, String, String, {required bool downloadOnly}) save;

  @override
  State<TkwGatePass> createState() => _TkwGatePassState();
}

class _TkwGatePassState extends State<TkwGatePass> {
  Future<Uint8List>? _pass;
  final _uid = Tk2Cloud.uid;
  bool _saving = false;
  bool _saveFailed = false;
  bool get _pdf => widget.path.toLowerCase().endsWith('.pdf');

  Future<Uint8List> _load() async {
    final bytes = await widget.load(widget.path);
    if (Tk2Cloud.uid != _uid) throw const PrivateFileError(401);
    if (bytes.isEmpty) throw const PrivateFileError(404);
    return bytes;
  }

  Future<void> _save(Uint8List bytes, {bool downloadOnly = false}) async {
    if (_saving) return;
    if (Tk2Cloud.uid != _uid) {
      Navigator.of(context).pop();
      return;
    }
    setState(() {
      _saving = true;
      _saveFailed = false;
    });
    try {
      final (ext, mime) = switch (widget.path.split('.').last.toLowerCase()) {
        'pdf' => ('pdf', 'application/pdf'),
        'png' => ('png', 'image/png'),
        _ => ('jpg', 'image/jpeg'),
      };
      await widget.save(bytes, 'TrustKeyper-gate-pass.$ext', mime, downloadOnly: downloadOnly);
    } catch (_) {
      if (mounted) setState(() => _saveFailed = true);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Widget _failure(Object error) {
    final message = switch (error) {
      PrivateFileError(status: 401 || 403) => 'Reopen your booking with the phone number you used to book this visit.',
      PrivateFileError(status: 404) => 'This gate pass is unavailable. Ask your property agent to add it again.',
      PrivateFileError(status: 413) => 'Ask your property agent for a gate pass of 10 MB or smaller.',
      _ => 'Could not load the gate pass. Check your connection and try again.',
    };
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: () => setState(() {
              _pass = null;
            }),
            child: const Text('Try again'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Gate pass')),
    body: SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: FutureBuilder<Uint8List>(
          future: _pass ??= _load(),
          builder: (context, snapshot) {
            if (snapshot.hasError) return _failure(snapshot.error!);
            final bytes = snapshot.data;
            if (bytes == null) return const Center(child: CircularProgressIndicator());
            return Column(
              children: [
                Expanded(
                  child: _pdf
                      ? const Center(child: Text('Your PDF is ready to save.'))
                      : InteractiveViewer(
                          maxScale: 6,
                          child: Center(
                            child: Image.memory(
                              bytes,
                              fit: BoxFit.contain,
                              semanticLabel: 'Gate pass for this visit',
                              errorBuilder: (_, _, _) => const Text('Preview unavailable. Download the pass to open it.'),
                            ),
                          ),
                        ),
                ),
                const SizedBox(height: 12),
                if (_saveFailed)
                  const Text('Could not open the save menu. Try Download instead.', textAlign: TextAlign.center)
                else if (!_pdf)
                  const Text('Pinch to zoom. You can show this screen at the gate.', textAlign: TextAlign.center),
                const SizedBox(height: 16),
                PrimaryButton(label: 'Save or share', icon: Icons.ios_share, loading: _saving, onPressed: _saving ? null : () => _save(bytes)),
                TextButton.icon(
                  onPressed: _saving ? null : () => _save(bytes, downloadOnly: true),
                  icon: const Icon(Icons.download_outlined),
                  label: const Text('Download'),
                ),
              ],
            );
          },
        ),
      ),
    ),
  );
}
