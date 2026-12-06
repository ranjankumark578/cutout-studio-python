import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:webview_windows/webview_windows.dart';

import 'save.dart';

class WindowsHost extends StatefulWidget {
  const WindowsHost({super.key, required this.url});
  final String url;

  @override
  State<WindowsHost> createState() => _WindowsHostState();
}

class _WindowsHostState extends State<WindowsHost> {
  final _controller = WebviewController();
  bool _ready = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _init();
  }

  Future<void> _init() async {
    try {
      await _controller.initialize();
      await _controller.setPopupWindowPolicy(WebviewPopupWindowPolicy.deny);
      _controller.webMessage.listen(_onMessage);
      await _controller.loadUrl(widget.url);
      if (mounted) setState(() => _ready = true);
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    }
  }

  Future<void> _onMessage(dynamic message) async {
    if (message is Map && message['type'] == 'saveFile') {
      final bytes = base64Decode(message['b64'] as String);
      await saveCutout(message['name'] as String, bytes);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            'Cutout Studio needs the Microsoft Edge WebView2 Runtime.\n'
            'Install it from microsoft.com/edge/webview2 and restart the app.\n\n$_error',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    if (!_ready) return const Center(child: CircularProgressIndicator());
    return Webview(_controller);
  }
}
