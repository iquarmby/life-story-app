import 'package:flutter/material.dart';
import 'api.dart';
import 'presenter.dart';
import 'review.dart';
import 'dart:typed_data';
import 'record.dart';

class Interview extends StatefulWidget {
  final Project project;
  final LocalApi api;
  const Interview(this.project, this.api, {super.key});
  @override
  State<Interview> createState() => _InterviewState();
}

class _InterviewState extends State<Interview> {
  late Project project = widget.project;
  Presenter? presenter;
  int line = 0;
  final player = PresenterPlayer();
  Future<void> listen() async {
    setState(() => error = '');
    try {
      await player.play(widget.api, presenter!, line);
    } catch (_) {
      if (mounted) {
        setState(() => error = 'Audio unavailable. Read the question below.');
      }
    }
  }

  final answer = TextEditingController();
  String state = '', question = '', error = '', previous = '', key = '';
  (Uint8List, String)? draft;
  bool busy = false, hidden = false;
  @override
  void initState() {
    super.initState();
    act('open');
  }

  @override
  void dispose() {
    player.stop();
    answer.dispose();
    super.dispose();
  }

  Future<void> act(String action) async {
    player.stop();
    final data = <String, Object>{
      'action': action,
      'revision': project.revision,
      if (action == 'confirm') ...{
        'text': answer.text.trim(),
        'private': hidden,
      },
    };
    final signature = [data, draft?.$2].toString();
    if (previous != signature) {
      previous = signature;
      key = requestKey();
    }
    setState(() {
      busy = true;
      error = '';
    });
    try {
      if (action == "confirm" && draft != null) {
        data["asset"] = await widget.api.upload(project, draft!.$1, draft!.$2);
      }
      final r = await widget.api.send(
        'POST',
        '/${project.id}/session',
        data,
        key,
      );
      if (!mounted) return;
      project = Project(project.id, r['revision']);
      presenter = Presenter.fromId(r['voice']);
      line = (r['position'] as int? ?? 0) + 1;
      state = r['state'];
      question = r['question'];
      answer.clear();
      draft = null;
      hidden = false;
    } catch (_) {
      error = 'Unable to continue. Retry or reopen the project.';
    } finally {
      if (mounted) {
        setState(() => busy = false);
      }
    }
  }

  Future<void> removeProject() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text("Delete this project?"),
        content: const Text(
          "Withdraw consent and permanently remove this local interview, recordings and preview. This cannot be undone.",
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text("Keep project"),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text("Delete permanently"),
          ),
        ],
      ),
    );
    if (!mounted || ok != true) return;
    setState(() => busy = true);
    try {
      await widget.api.send("DELETE", "/${project.id}", {}, requestKey());
      if (mounted) {
        Navigator.popUntil(context, (route) => route.isFirst);
      }
    } catch (_) {
      if (mounted) {
        setState(() {
          busy = false;
          error =
              "Deletion could not be verified. Restart the backend to retry pending file cleanup.";
        });
      }
    }
  }

  Future<void> record() async {
    player.stop();
    final result = await Navigator.push<(Uint8List, String)>(
      context,
      MaterialPageRoute(builder: (_) => Recording(project, widget.api)),
    );
    if (mounted && result != null) {
      setState(() => draft = result);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Practice interview'),
      actions: [
        IconButton(
          tooltip: 'Withdraw consent and delete project',
          onPressed: busy ? null : removeProject,
          icon: const Icon(Icons.delete_outline),
        ),
      ],
    ),
    body: Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 560),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Scripted questions. No speech recognition. Synthetic tests only.',
              ),
              if (presenter != null && state == 'QUESTION_READY')
                OutlinedButton.icon(
                  onPressed: busy ? null : listen,
                  icon: const Icon(Icons.volume_up_outlined),
                  label: Text('Hear ${presenter!.name} ask the question'),
                ),
              const SizedBox(height: 24),
              Semantics(
                liveRegion: true,
                child: Text(
                  state == 'PAUSED'
                      ? 'Paused'
                      : state == 'COMPLETE'
                      ? 'Interview complete'
                      : question,
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
              ),
              if (state == "COMPLETE")
                FilledButton(
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) =>
                          Review(project, widget.api, presenter: presenter),
                    ),
                  ),
                  child: const Text("Review programme"),
                ),
              if (busy) const LinearProgressIndicator(),
              if (error.isNotEmpty) Text(error),
              if (state == '' && !busy)
                TextButton(
                  onPressed: () => act('open'),
                  child: const Text('Retry'),
                ),
              if (state == 'QUESTION_READY') ...[
                TextField(
                  controller: answer,
                  maxLength: 4000,
                  maxLines: 3,
                  enabled: !busy,
                  decoration: InputDecoration(
                    labelText: draft == null
                        ? 'Typed answer'
                        : 'Optional transcript for review',
                  ),
                ),
                OutlinedButton(
                  onPressed: busy ? null : record,
                  child: Text(
                    draft == null ? 'Record answer' : 'Replace recording',
                  ),
                ),
                CheckboxListTile(
                  value: hidden,
                  onChanged: busy
                      ? null
                      : (v) => setState(() => hidden = v ?? false),
                  title: const Text('Keep this answer private'),
                ),
                FilledButton(
                  onPressed: busy ? null : () => act('confirm'),
                  child: const Text('Confirm answer'),
                ),
                TextButton(
                  onPressed: busy ? null : () => act('skip'),
                  child: const Text('Skip and discard draft'),
                ),
                TextButton(
                  onPressed: busy ? null : () => act('pause'),
                  child: const Text('Pause and discard draft'),
                ),
              ],
              if (state == 'PAUSED')
                FilledButton(
                  onPressed: busy ? null : () => act('resume'),
                  child: const Text('Resume'),
                ),
              if (state == 'QUESTION_READY' || state == 'PAUSED')
                TextButton(
                  onPressed: busy ? null : () => act('end'),
                  child: const Text('End and discard draft'),
                ),
            ],
          ),
        ),
      ),
    ),
  );
}

Future<void> reopen(BuildContext context, LocalApi api) async {
  try {
    final projects = await api.projects();
    if (!context.mounted) return;
    final selected = await showDialog<Project>(
      context: context,
      builder: (context) => SimpleDialog(
        title: const Text('Saved projects'),
        children: [
          if (projects.isEmpty) const Text('No projects yet.'),
          for (final p in projects)
            SimpleDialogOption(
              onPressed: () => Navigator.pop(context, p),
              child: Text(p.name),
            ),
        ],
      ),
    );
    if (context.mounted && selected != null) {
      await Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => Interview(selected, api)),
      );
    }
  } catch (_) {
    if (context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Check the session token and backend.')),
      );
    }
  }
}
