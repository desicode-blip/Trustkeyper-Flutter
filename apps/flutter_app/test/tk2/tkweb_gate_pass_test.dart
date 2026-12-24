import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:trustkeyper/src/tk2/tk2_cloud.dart';
import 'package:trustkeyper/src/tkweb/tkweb_gate_pass.dart';

void main() {
  const path = 'tk2/visits/example/private-file.png';
  final png = base64Decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=');

  testWidgets('the pass opens before saving, and a cancelled share does not require another read', (tester) async {
    int reads = 0;
    final saves = <bool>[];
    await tester.pumpWidget(
      MaterialApp(
        home: TkwGatePass(
          path: path,
          load: (p) async {
            expect(p, path);
            reads++;
            return png;
          },
          save: (bytes, name, mime, {required downloadOnly}) async {
            saves.add(downloadOnly);
            if (bytes != png || name != 'TrustKeyper-gate-pass.png' || mime != 'image/png') throw StateError('bad file');
            if (!downloadOnly) throw StateError('save failed');
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byType(InteractiveViewer), findsOneWidget);
    expect(find.byType(Image), findsWidgets);
    expect(saves, isEmpty);
    await tester.tap(find.text('Save or share'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Try Download'), findsOneWidget);
    expect(find.byType(InteractiveViewer), findsOneWidget);
    await tester.tap(find.text('Download'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Try Download'), findsNothing);
    expect(saves, [false, true]);
    expect(reads, 1);
  });

  testWidgets('failed private read can be retried and a PDF is saved with a safe name', (tester) async {
    int reads = 0;
    String? saved;
    await tester.pumpWidget(
      MaterialApp(
        home: TkwGatePass(
          path: 'tk2/visits/example/private.pdf',
          load: (_) async {
            if (++reads == 1) throw const PrivateFileError(403);
            return Uint8List.fromList(utf8.encode('%PDF-1.4'));
          },
          save: (_, name, mime, {required downloadOnly}) async {
            saved = '$name $mime';
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.textContaining('phone number'), findsOneWidget);
    expect(find.text('Download'), findsNothing);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.textContaining('PDF is ready'), findsOneWidget);
    await tester.tap(find.text('Download'));
    await tester.pumpAndSettle();
    expect(saved, 'TrustKeyper-gate-pass.pdf application/pdf');
    expect(reads, 2);
  });

  testWidgets('empty response cannot be saved and internal errors stay private', (tester) async {
    int reads = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: TkwGatePass(
          path: path,
          load: (_) async {
            if (++reads == 1) return Uint8List(0);
            throw Exception('private location');
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.textContaining('unavailable'), findsOneWidget);
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();
    expect(find.textContaining('connection'), findsOneWidget);
    expect(find.textContaining('private location'), findsNothing);
    expect(find.text('Download'), findsNothing);
  });
}
