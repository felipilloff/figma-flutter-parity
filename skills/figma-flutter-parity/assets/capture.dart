// Copy into test/support and call inside testWidgets from a project-specific test.
// Supply a complete app fixture with the same theme, providers, insets and locale.
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> loadParityFonts(Map<String, List<String>> families) async {
  for (final entry in families.entries) {
    final loader = FontLoader(entry.key);
    for (final path in entry.value) {
      loader.addFont(rootBundle.load(path));
    }
    await loader.load();
  }
}

Future<void> captureParity(
  WidgetTester tester, {
  required Widget app,
  required Size logicalSize,
  required double deviceRatio,
  required double exportScale,
  required String output,
  Future<void> Function(WidgetTester)? prepare,
}) async {
  final view = tester.view;
  final key = GlobalKey();
  final oldShadows = debugDisableShadows;
  addTearDown(view.resetPhysicalSize);
  addTearDown(view.resetDevicePixelRatio);
  view.devicePixelRatio = deviceRatio;
  view.physicalSize = logicalSize * deviceRatio;

  try {
    debugDisableShadows = false;
    await tester.pumpWidget(RepaintBoundary(key: key, child: app));
    if (prepare != null) await prepare(tester);
    await tester.pump();
    expect(tester.takeException(), isNull);
    final layer = tester.renderObject<RenderRepaintBoundary>(find.byKey(key));
    expect(layer.size, logicalSize);
    final written = await tester.runAsync<bool>(() async {
      final image = await layer.toImage(pixelRatio: exportScale);
      try {
        expect(image.width, (logicalSize.width * exportScale).round());
        expect(image.height, (logicalSize.height * exportScale).round());
        final png = await image.toByteData(format: ui.ImageByteFormat.png);
        if (png == null) throw StateError('PNG encoding failed');
        final file = File(output);
        await file.parent.create(recursive: true);
        await file.create(exclusive: true);
        await file.writeAsBytes(
          png.buffer.asUint8List(png.offsetInBytes, png.lengthInBytes),
          flush: true,
        );
        return true;
      } finally {
        image.dispose();
      }
    });
    expect(written, isTrue);
  } finally {
    debugDisableShadows = oldShadows;
  }
}
