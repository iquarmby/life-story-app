import 'package:flutter/material.dart';
import 'api.dart';
import 'presenter.dart';
import 'unsupported.dart' if (dart.library.js_interop) 'browser.dart';

class Review extends StatefulWidget {
  final Project project;
  final LocalApi api;
  final Presenter? presenter;
  const Review(this.project, this.api, {super.key, this.presenter});
  @override
  State<Review> createState() => _ReviewState();
}

class _ReviewState extends State<Review> {
  final player = Recorder();
  String? job;
  bool ready = false;
  Future<void> render() async {
    setState(() {
      busy = true;
      message = "Rendering locally...";
    });
    try {
      final response = await widget.api.send("POST", "$path/render", {
        "digest": digest,
      }, requestKey());
      if (!mounted) return;
      setState(() => job = response["job"]);
      for (int i = 0; i < 240; i++) {
        await Future<void>.delayed(const Duration(seconds: 1));
        if (!mounted) return;
        final state = await widget.api.job(job!);
        if (state == "SUCCEEDED") {
          ready = true;
          message = "Private preview ready.";
          return;
        }
        if (state == "FAILED" || state == "CANCELLED") {
          message = "Render stopped. You can retry.";
          return;
        }
      }
      message = "Still processing. Check again shortly.";
    } catch (_) {
      message = "Could not render. Check the backend.";
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
          job = null;
        });
      }
    }
  }

  Future<void> cancel() async {
    try {
      await widget.api.job(job!, cancel: true);
    } catch (_) {
      if (mounted) {
        setState(() => message = "Could not cancel.");
      }
    }
  }

  List<Map<String, dynamic>> clips = [];
  String digest = '', message = '';
  bool busy = false, approved = false;
  String get path => '/${widget.project.id}/programme';
  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    ready = false;
    player.dispose();
    super.dispose();
  }

  Future<void> load({int? remove, bool approve = false}) async {
    ready = false;
    player.dispose();
    setState(() {
      busy = true;
      message = '';
    });
    try {
      final response = await widget.api.send(
        remove == null ? 'POST' : 'PATCH',
        approve ? '$path/approve' : path,
        <String, Object>{
          if (approve) 'digest': digest,
          if (remove != null) ...{
            'revision': widget.project.revision,
            'clips': List.of(clips)..removeAt(remove),
          },
        },
        requestKey(),
      );
      clips = List<Map<String, dynamic>>.from(response['timeline']['clips']);
      digest = response['digest'];
      approved = response['approved'];
    } catch (_) {
      message = 'Review unavailable. Reopen the project.';
    } finally {
      if (mounted) {
        setState(() => busy = false);
      }
    }
  }

  Future<void> play(String suffix) async {
    setState(() => busy = true);
    try {
      final bytes = await widget.api.audio('$path/$suffix');
      if (mounted) {
        await player.preview(bytes);
      }
    } catch (_) {
      message = 'Audio unavailable.';
    } finally {
      if (mounted) {
        setState(() => busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Programme review')),
    body: ListView(
      padding: const EdgeInsets.all(24),
      children: [
        Text(
          widget.presenter != null
              ? 'Your presenter is ${widget.presenter!.name}. Listen to each full recording before approving.'
              : 'Each scripted question is represented by a short test tone. Listen to each full recording before approving.',
        ),
        if (busy) const LinearProgressIndicator(),
        if (message.isNotEmpty) Text(message),
        if (clips.isEmpty && !busy)
          const Text(
            'No eligible recordings. Typed, corrected and private answers are excluded.',
          ),
        for (int i = 0; i < clips.length; i++)
          Card(
            child: ListTile(
              title: Text(clips[i]['presenter']),
              subtitle: Wrap(
                children: [
                  TextButton(
                    onPressed: busy
                        ? null
                        : () => play('clips/${clips[i]["asset"]}'),
                    child: Text('Play clip ${i + 1}'),
                  ),
                  TextButton(
                    onPressed: busy ? null : () => load(remove: i),
                    child: const Text('Remove from programme'),
                  ),
                ],
              ),
            ),
          ),
        if (job != null)
          TextButton(onPressed: cancel, child: const Text("Cancel render")),
        if (approved)
          OutlinedButton(
            onPressed: busy
                ? null
                : ready
                ? () => play("preview")
                : render,
            child: Text(
              ready ? "Play private preview" : "Render private preview",
            ),
          ),
        if (clips.isNotEmpty)
          FilledButton(
            onPressed: busy || approved ? null : () => load(approve: true),
            child: Text(
              approved ? 'Approved' : 'Approve listed clips and questions',
            ),
          ),
      ],
    ),
  );
}
