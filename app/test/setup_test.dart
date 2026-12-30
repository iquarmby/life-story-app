import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:life_in_eight_songs/setup.dart';
import 'package:life_in_eight_songs/presenter.dart';

void main() {
  testWidgets('Only Lily and Lewis can be selected', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: Setup()));
    final choices = find.byType(RadioListTile<Presenter>);
    expect(choices, findsNWidgets(2));
    expect(find.text('Hear Lily'), findsOneWidget);
    expect(find.text('Hear Lewis'), findsOneWidget);
    expect(
      tester.widget<RadioListTile<Presenter>>(choices.first).groupValue,
      Presenter.lily,
    );
    await tester.ensureVisible(find.text('Male'));
    await tester.tap(find.text('Male'));
    await tester.pumpAndSettle();
    expect(
      tester.widget<RadioListTile<Presenter>>(choices.last).groupValue,
      Presenter.lewis,
    );
  });

  testWidgets('Requires affirmative consent and mandatory fields', (
    tester,
  ) async {
    await tester.pumpWidget(const MaterialApp(home: Setup()));
    final save = find.byType(FilledButton);
    expect(tester.widget<FilledButton>(save).onPressed, isNull);
    await tester.ensureVisible(find.byType(Checkbox));
    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    await tester.ensureVisible(save);
    await tester.tap(save);
    await tester.pumpAndSettle();
    expect(find.text('Required'), findsNWidgets(4));
    expect(find.textContaining('No cloud'), findsOneWidget);
  });
}
