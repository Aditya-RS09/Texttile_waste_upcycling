// Getting the fabric photo. Wrapped in a small interface so widget tests can hand
// the Post scrap screen a fake photo instead of opening a real camera.

import 'dart:typed_data';

import 'package:image_picker/image_picker.dart';

export 'package:image_picker/image_picker.dart' show ImageSource;

class PickedPhoto {
  PickedPhoto(this.bytes, this.filename);
  final Uint8List bytes;
  final String filename;
}

abstract class PhotoPicker {
  Future<PickedPhoto?> pick(ImageSource source);
}

class DevicePhotoPicker implements PhotoPicker {
  final _picker = ImagePicker();

  @override
  Future<PickedPhoto?> pick(ImageSource source) async {
    // 2048 px / 85% keeps uploads well under the server's 5 MB limit on any phone;
    // the server resizes to 1024 px anyway.
    final file = await _picker.pickImage(
      source: source,
      maxWidth: 2048,
      imageQuality: 85,
    );
    if (file == null) return null; // user cancelled
    return PickedPhoto(
      await file.readAsBytes(),
      file.name.isEmpty ? 'scrap.jpg' : file.name,
    );
  }
}
