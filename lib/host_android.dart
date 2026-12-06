import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';

import 'save.dart';

class AndroidHost extends StatelessWidget {
  const AndroidHost({super.key, required this.url});
  final String url;

  static const _fix = MethodChannel('cutout/fix');

  @override
  Widget build(BuildContext context) {
    return InAppWebView(
      initialUrlRequest: URLRequest(url: WebUri(url)),
      initialSettings: InAppWebViewSettings(
        javaScriptEnabled: true,
        useShouldOverrideUrlLoading: true,
        mediaPlaybackRequiresUserGesture: false,
        supportZoom: false,
        javaScriptCanOpenWindowsAutomatically: false,
        allowFileAccess: false,
        useHybridComposition: true,
      ),
      onWebViewCreated: (controller) {
        controller.addJavaScriptHandler(
          handlerName: 'saveFile',
          callback: (args) async {
            final name = args[0] as String;
            final bytes = base64Decode(args[1] as String);
            return await saveCutout(name, bytes);
          },
        );
        // args: [cutoutPngBase64, originalImageBase64, regionsJson]
        // returns {ok: true, png: base64} or {ok: false, error: message}
        controller.addJavaScriptHandler(
          handlerName: 'fixCutout',
          callback: (args) async {
            try {
              final out = await _fix.invokeMethod<Uint8List>('fix', {
                'cutout': base64Decode(args[0] as String),
                'original': base64Decode(args[1] as String),
                'regions': args[2] as String,
              });
              return {'ok': true, 'png': base64Encode(out!)};
            } on PlatformException catch (e) {
              return {'ok': false, 'error': e.message ?? e.code};
            }
          },
        );
      },
      shouldOverrideUrlLoading: (controller, action) async {
        final host = action.request.url?.host;
        return host == '127.0.0.1'
            ? NavigationActionPolicy.ALLOW
            : NavigationActionPolicy.CANCEL;
      },
      onPermissionRequest: (controller, request) async => PermissionResponse(
        resources: const [],
        action: PermissionResponseAction.DENY,
      ),
    );
  }
}
