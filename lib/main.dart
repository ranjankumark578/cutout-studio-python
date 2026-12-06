import 'dart:io';

import 'package:flutter/material.dart';

import 'asset_server.dart';
import 'host_android.dart';
import 'host_windows.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final server = AssetServer();
  await server.start();
  runApp(CutoutApp(url: 'http://127.0.0.1:${server.port}/index.html'));
}

class CutoutApp extends StatelessWidget {
  const CutoutApp({super.key, required this.url});
  final String url;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Cutout Studio',
      debugShowCheckedModeBanner: false,
      themeMode: ThemeMode.system,
      theme: ThemeData(colorSchemeSeed: const Color(0xFF1E6BFF), useMaterial3: true),
      darkTheme: ThemeData(
          colorSchemeSeed: const Color(0xFF1E6BFF),
          brightness: Brightness.dark,
          useMaterial3: true),
      home: Scaffold(
        body: SafeArea(
          child: Platform.isWindows
              ? WindowsHost(url: url)
              : AndroidHost(url: url),
        ),
      ),
    );
  }
}
