import 'package:flutter/material.dart';
import 'api.dart';
import 'presenter.dart';
import 'interview.dart';

class Setup extends StatefulWidget {
  const Setup({super.key});
  @override
  State<Setup> createState() => _SetupState();
}

class _SetupState extends State<Setup> {
  final fields = List.generate(6, (_) => TextEditingController());
  final form = GlobalKey<FormState>();
  bool consent = false, busy = false;
  Project? project;
  String message = '';
  Presenter presenter = Presenter.lily;
  final player = PresenterPlayer();
  String? name;
  Future<void> listen(Presenter choice) async {
    final token = fields.first.text.trim();
    if (token.isEmpty) {
      setState(() => message = 'Enter the session token to listen.');
      return;
    }
    setState(() => message = '');
    try {
      await player.play(LocalApi(token), choice, 0);
    } catch (_) {
      if (mounted) {
        setState(
          () => message =
              'Sample unavailable. Check the token and local presenter files.',
        );
      }
    }
  }

  String createKey = requestKey(), songKey = requestKey(), previous = '';
  @override
  void dispose() {
    player.stop();
    for (final field in fields) {
      field.dispose();
    }
    super.dispose();
  }

  Future<void> save() async {
    if (!consent || busy || !form.currentState!.validate()) return;
    setState(() {
      busy = true;
      message = 'Saving locally...';
    });
    player.stop();
    final values = fields.map((f) => f.text.trim()).toList();
    final api = LocalApi(values[0]);
    try {
      if (project == null) {
        if (name != values[1]) {
          name = values[1];
          createKey = requestKey();
        }
        final result = await api.send('POST', '', {
          'name': values[1],
          'recording': true,
          'voice': presenter.id,
        }, createKey);
        project = Project(result['id'], result['revision']);
      }
      final p = project!;
      final data = {
        'title': values[2],
        'artist': values[3],
        'version': values[4],
        'seed': values[5],
        'revision': p.revision,
      };
      if (previous != data.toString()) {
        songKey = requestKey();
        previous = data.toString();
      }
      final result = await api.send('PUT', '/${p.id}/song', data, songKey);
      project = Project(p.id, result['revision']);
      message = 'Song saved on this computer.';
    } catch (_) {
      message =
          'Could not save. Check the backend, token and project revision before retrying.';
    } finally {
      if (mounted) {
        setState(() {
          busy = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Choose one song')),
    body: Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 520),
          child: Form(
            key: form,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'Local test only',
                  style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
                ),
                const Text(
                  'Use fictional details only. Your project stays on this PC until deleted. Use the bin in the interview to withdraw consent and delete. No cloud services or music downloads. The AI interviewer is simulated.',
                ),
                for (int i = 0; i < 6; i++)
                  TextFormField(
                    controller: fields[i],
                    enabled: !busy && (i != 1 || project == null),
                    obscureText: i == 0,
                    enableSuggestions: false,
                    autocorrect: false,
                    maxLength: [64, 100, 150, 150, 100, 500][i],
                    decoration: InputDecoration(
                      labelText: [
                        'Session token',
                        'Project name',
                        'Song title',
                        'Artist',
                        'Version or year (optional)',
                        'Why this song? (optional)',
                      ][i],
                    ),
                    validator: (value) => i < 4 && (value ?? '').trim().isEmpty
                        ? 'Required'
                        : null,
                  ),
                TextButton(
                  onPressed: busy
                      ? null
                      : () {
                          player.stop();
                          reopen(context, LocalApi(fields[0].text.trim()));
                        },
                  child: const Text("Open saved project with token"),
                ),
                const SizedBox(height: 12),
                Text(
                  'Presenter voice',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const Text(
                  'Choose a British English AI voice for the interview and programme. The choice is saved with this project.',
                ),
                for (final choice in Presenter.values)
                  Row(
                    children: [
                      Expanded(
                        child: RadioListTile<Presenter>(
                          contentPadding: EdgeInsets.zero,
                          title: Text(choice.label),
                          subtitle: Text(choice.name),
                          value: choice,
                          groupValue: presenter,
                          onChanged: busy || project != null
                              ? null
                              : (v) {
                                  player.stop();
                                  setState(() {
                                    presenter = v!;
                                    createKey = requestKey();
                                  });
                                },
                        ),
                      ),
                      TextButton.icon(
                        onPressed: busy ? null : () => listen(choice),
                        icon: const Icon(Icons.volume_up_outlined),
                        label: Text('Hear ${choice.name}'),
                      ),
                    ],
                  ),
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text(
                    'I agree to record and store audio locally. Recording starts only when I press Record.',
                  ),
                  value: consent,
                  onChanged: busy || project != null
                      ? null
                      : (v) => setState(() => consent = v ?? false),
                ),
                FilledButton(
                  onPressed: consent && !busy ? save : null,
                  child: Text(project == null ? 'Save song' : 'Update song'),
                ),
                if (project != null && project!.revision > 1)
                  OutlinedButton(
                    onPressed: busy
                        ? null
                        : () {
                            player.stop();
                            Navigator.push(
                              context,
                              MaterialPageRoute(
                                builder: (_) => Interview(
                                  project!,
                                  LocalApi(fields[0].text.trim()),
                                ),
                              ),
                            );
                          },
                    child: const Text("Start interview"),
                  ),
                Semantics(liveRegion: true, child: Text(message)),
              ],
            ),
          ),
        ),
      ),
    ),
  );
}
