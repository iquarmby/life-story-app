import 'dart:js_interop';
import 'dart:typed_data';

@JS('LocalRecorder')
extension type NativeRecorder._(JSObject _) implements JSObject {
  external NativeRecorder();
  external JSPromise<JSAny?> start();
  external JSPromise<JSUint8Array> stop();
  external JSPromise<JSAny?> play();
  external JSPromise<JSAny?> preview(JSUint8Array bytes);
  external void dispose();
}

class Recorder {
  final native = NativeRecorder();
  Future<void> start() async {
    await native.start().toDart;
  }

  Future<Uint8List> stop() async => (await native.stop().toDart).toDart;
  Future<void> play() async {
    await native.play().toDart;
  }

  Future<void> preview(Uint8List bytes) async {
    await native.preview(bytes.toJS).toDart;
  }

  void dispose() => native.dispose();
}
