import 'package:flutter/material.dart';

import 'setup.dart';

void main() => runApp(const LifeInEightSongs());

class LifeInEightSongs extends StatelessWidget {
  const LifeInEightSongs({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Life in Eight Songs',
    theme: ThemeData(fontFamily: 'Roboto'),
    debugShowCheckedModeBanner: false,
    home: Scaffold(
      backgroundColor: const Color(0xff143a39),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(32),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 580),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  ExcludeSemantics(
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [18, 36, 60, 28, 76, 46, 30, 14]
                          .map(
                            (height) => Container(
                              width: 7,
                              height: height.toDouble(),
                              margin: const EdgeInsets.symmetric(horizontal: 4),
                              decoration: BoxDecoration(
                                color: const Color(0xffffbb87),
                                borderRadius: BorderRadius.circular(5),
                              ),
                            ),
                          )
                          .toList(),
                    ),
                  ),
                  const SizedBox(height: 32),
                  Semantics(
                    header: true,
                    child: const Text(
                      'Life in Eight Songs',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontFamily: 'Georgia',
                        fontSize: 54,
                        height: 1.1,
                        color: Color(0xfffff4df),
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'Think of a song that takes you somewhere. Where are you, and who is there with you?',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 21,
                      height: 1.5,
                      color: Color(0xffe3efea),
                    ),
                  ),
                  const SizedBox(height: 44),
                  const Text(
                    'Local prototype',
                    style: TextStyle(
                      color: Color(0xffffbb87),
                      fontWeight: FontWeight.bold,
                      letterSpacing: 1.5,
                    ),
                  ),
                  Builder(
                    builder: (context) => FilledButton(
                      onPressed: () => Navigator.of(
                        context,
                      ).push(MaterialPageRoute(builder: (_) => const Setup())),
                      child: const Text('Choose a song'),
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'This page does not record. Use synthetic test data only.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: Color(0xffd0e1dc)),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}
