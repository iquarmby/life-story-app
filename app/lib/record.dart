import 'dart:async';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'api.dart';
import 'unsupported.dart' if (dart.library.js_interop) 'browser.dart';

class Recording extends StatefulWidget {
  final Project project;
  final LocalApi api;
  const Recording(this.project, this.api, {super.key});
  @override
  State<Recording> createState() => _RecordingState();
}

class _RecordingState extends State<Recording> {
  final recorder = Recorder();
  Timer? timer;
  int seconds = 0;
  bool active = false, busy = false;
  Uint8List? bytes;
  String key = '', message = 'Use a synthetic test signal only.';
  @override
  void dispose() {
    timer?.cancel();
    recorder.dispose();
    super.dispose();
  }

  Future<void> toggle() async {
    setState(() {
      busy = true;
    });
    try {
      if (active) {
        timer?.cancel();
        bytes = await recorder.stop();
        key = requestKey();
        active = false;
        message = 'Listen before saving.';
      } else {
        await recorder.start();
        if (!mounted) {
          recorder.dispose();
          return;
        }
        bytes = null;
        active = true;
        seconds = 0;
        message = 'Recording';
        timer = Timer.periodic(const Duration(seconds: 1), (t) {
          setState(() => seconds = t.tick);
          if (seconds >= 599) {
            t.cancel();
            unawaited(toggle());
          }
        });
      }
    } catch (_) {
      active = false;
      message =
          'Microphone unavailable. Allow microphone access in Chrome and try again.';
    } finally {
      if (mounted) {
        setState(() => busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Test recording')),
    body: Center(
      child: Wrap(
        direction: Axis.vertical,
        spacing: 12,
        children: [
          SizedBox(
            width: 260,
            child: Semantics(
              liveRegion: true,
              child: Text(active ? 'Recording $seconds s' : message),
            ),
          ),
          FilledButton(
            onPressed: busy ? null : toggle,
            child: Text(active ? 'Stop' : 'Record'),
          ),
          if (bytes != null) ...[
            OutlinedButton(
              onPressed: busy
                  ? null
                  : () async {
                      try {
                        await recorder.play();
                      } catch (_) {
                        if (mounted) {
                          setState(() => message = 'Playback unavailable.');
                        }
                      }
                    },
              child: const Text('Play'),
            ),
            FilledButton(
              onPressed: busy
                  ? null
                  : () => Navigator.pop(context, (bytes!, key)),
              child: const Text('Use recording'),
            ),
          ],
        ],
      ),
    ),
  );
}
