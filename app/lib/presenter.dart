import 'api.dart';
import 'unsupported.dart' if (dart.library.js_interop) 'browser.dart';

enum Presenter {
  lily('bf_lily', 'Female', 'Lily'),
  lewis('bm_lewis', 'Male', 'Lewis');

  const Presenter(this.id, this.label, this.name);
  final String id, label, name;
  static Presenter? fromId(String? id) =>
      id == null ? null : values.firstWhere((v) => v.id == id);
}

class PresenterPlayer {
  final _player = Recorder();
  int _sequence = 0;
  void stop() {
    _sequence++;
    _player.dispose();
  }

  Future<void> play(LocalApi api, Presenter presenter, int line) async {
    stop();
    final sequence = _sequence;
    final data = await api.audio('/presenters/${presenter.id}/$line');
    if (_sequence == sequence) {
      await _player.preview(data);
    }
  }
}
