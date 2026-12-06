import 'dart:io';
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';

/// Lets the user choose where to save the PNG. Returns true when saved.
Future<bool> saveCutout(String name, Uint8List bytes) async {
  final safe = name.replaceAll(RegExp(r'[\\/:*?"<>|]'), '_');
  final path = await FilePicker.platform.saveFile(
    dialogTitle: 'Save cutout',
    fileName: safe,
    bytes: bytes,
    type: FileType.custom,
    allowedExtensions: const ['png'],
  );
  if (path == null) return false;
  // Android/iOS write the bytes themselves; desktop only returns a path.
  if (!Platform.isAndroid && !Platform.isIOS) {
    await File(path).writeAsBytes(bytes);
  }
  return true;
}
