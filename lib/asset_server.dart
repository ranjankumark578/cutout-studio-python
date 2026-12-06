import 'dart:io';

import 'package:flutter/services.dart';

/// Tiny loopback-only web server that serves assets/web/** to the WebView.
/// A real http origin is needed for ES modules, WASM and cross-origin isolation.
class AssetServer {
  HttpServer? _server;
  static const int preferredPort = 47653;

  int get port => _server!.port;

  Future<void> start() async {
    try {
      _server = await HttpServer.bind(InternetAddress.loopbackIPv4, preferredPort);
    } on SocketException {
      _server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    }
    _server!.listen(_handle);
  }

  static const _mime = <String, String>{
    'html': 'text/html; charset=utf-8',
    'js': 'text/javascript; charset=utf-8',
    'mjs': 'text/javascript; charset=utf-8',
    'css': 'text/css; charset=utf-8',
    'json': 'application/json; charset=utf-8',
    'wasm': 'application/wasm',
    'png': 'image/png',
    'svg': 'image/svg+xml',
    'onnx': 'application/octet-stream',
  };

  Future<void> _handle(HttpRequest req) async {
    final res = req.response;
    try {
      var path = Uri.decodeComponent(req.uri.path);
      if (path == '/' || path.isEmpty) path = '/index.html';
      if (path.contains('..')) {
        res.statusCode = HttpStatus.forbidden;
        await res.close();
        return;
      }
      final data = await rootBundle.load('assets/web$path');
      final dot = path.lastIndexOf('.');
      final ext = dot >= 0 ? path.substring(dot + 1).toLowerCase() : '';
      res.headers
        ..set('Content-Type', _mime[ext] ?? 'application/octet-stream')
        ..set('Cross-Origin-Opener-Policy', 'same-origin')
        ..set('Cross-Origin-Embedder-Policy', 'require-corp')
        ..set('Cross-Origin-Resource-Policy', 'same-origin')
        ..set('Cache-Control', 'no-store');
      res.contentLength = data.lengthInBytes;
      res.add(data.buffer.asUint8List(data.offsetInBytes, data.lengthInBytes));
    } catch (_) {
      res.statusCode = HttpStatus.notFound;
    }
    await res.close();
  }
}
