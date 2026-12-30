import 'dart:typed_data';

class Recorder {
  Future<void> start() async => throw UnsupportedError('Browser required');
  Future<Uint8List> stop() async => throw UnsupportedError('Browser required');
  Future<void> play() async => throw UnsupportedError('Browser required');
  Future<void> preview(Uint8List bytes) async =>
      throw UnsupportedError("Browser required");
  void dispose() {}
}
