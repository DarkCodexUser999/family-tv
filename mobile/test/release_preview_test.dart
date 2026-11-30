import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:family_tv_remote/features/remote/remote_controller.dart';
import 'package:family_tv_remote/features/remote/remote_screen.dart';
import 'package:family_tv_remote/features/apps/apps_controller.dart';
import 'package:family_tv_remote/features/apps/apps_screen.dart';
import 'package:family_tv_remote/features/status/status_controller.dart';
import 'package:family_tv_remote/features/status/status_screen.dart';

import 'widget_test.dart' as f;
import 'remote_test.dart' as r;
import 'apps_test.dart' as a;
import 'status_test.dart' as s;

void main() {
  setUpAll(() async {
    final packages =
        jsonDecode(
              await File('.dart_tool/package_config.json').readAsString(),
            )['packages']
            as List;
    final root = Uri.parse(
      packages.firstWhere((p) => p['name'] == 'flutter')['rootUri'],
    );
    final path = Uri.parse(
      '${root.toString().replaceAll(RegExp(r'/$'), '')}/../../bin/cache/artifacts/material_fonts/Roboto-Regular.ttf',
    );
    final font = FontLoader('Roboto')
      ..addFont(
        File.fromUri(path)
            .readAsBytes()
            .then((bytes) => ByteData.sublistView(bytes)),
      );
    await font.load();
    final icons = FontLoader('MaterialIcons')
      ..addFont(
        File.fromUri(path.resolve('MaterialIcons-Regular.otf'))
            .readAsBytes()
            .then((bytes) => ByteData.sublistView(bytes)),
      );
    await icons.load();
  });
  testWidgets(
    'release screen tour uses actual widgets with explicitly simulated TV data',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      Future<void> capture(
        String name,
        Widget screen, {
        void Function()? ready,
      }) async {
        final key = GlobalKey();
        await tester.pumpWidget(
          RepaintBoundary(
            key: key,
            child: MaterialApp(
              debugShowCheckedModeBanner: false,
              home: Column(
                children: [
                  const Material(
                    color: Colors.black,
                    child: SafeArea(
                      bottom: false,
                      child: Padding(
                        padding: EdgeInsets.all(8),
                        child: Text(
                          'HOST RENDER • SIMULATED TV\nNot a phone/TV recording',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.white, fontSize: 14),
                        ),
                      ),
                    ),
                  ),
                  Expanded(child: screen),
                ],
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        ready?.call();
        await tester.pumpAndSettle();
        expect(tester.takeException(), null);
        final output = Platform.environment['FAMILYTV_RELEASE_RENDER'];
        if (output != null) {
          await tester.runAsync(() async {
            final warm =
                await (key.currentContext!.findRenderObject()
                        as RenderRepaintBoundary)
                    .toImage(pixelRatio: 2);
            warm.dispose();
          });
          await tester.pump();
          await tester.runAsync(() async {
            final boundary =
                key.currentContext!.findRenderObject() as RenderRepaintBoundary;
            final image = await boundary.toImage(pixelRatio: 2);
            final bytes = await image.toByteData(
              format: ui.ImageByteFormat.png,
            );
            await File('$output/$name.png')
                .writeAsBytes(bytes!.buffer.asUint8List());
            image.dispose();
          });
        }
        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pumpAndSettle();
      }

      final link = r.FakeConnector();
      final controller = RemoteController(connector: link);
      await capture(
        'companion-remote-host',
        RemoteScreen(credential: f.credential(), controller: controller),
        ready: () => link.sessions.single.state(),
      );
      await link.release();
      await capture(
        'companion-apps-host',
        AppsScreen(controller: AppsController(a.FakeApps(), f.credential())),
      );
      await capture(
        'companion-status-host',
        StatusScreen(
          controller: StatusController(s.FakeStatus(), f.credential()),
        ),
      );
    },
  );
}
