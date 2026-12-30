import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:life_in_eight_songs/api.dart';
import 'package:life_in_eight_songs/interview.dart';

class Fake extends LocalApi {
  Fake() : super('');
  int index = 0;
  @override
  Future<Map<String, dynamic>> send(
    String method,
    String path,
    Map<String, Object> body,
    String key,
  ) async {
    if (body['action'] == 'confirm') {
      index++;
    }
    return {
      'state': index == 3 ? 'COMPLETE' : 'QUESTION_READY',
      'revision': index + 2,
      'question': 'Question $index',
    };
  }
}

void main() {
  testWidgets('Three confirmed answers lead to completion', (tester) async {
    await tester.pumpWidget(
      MaterialApp(home: Interview(const Project('fixture', 2), Fake())),
    );
    await tester.pumpAndSettle();
    for (int i = 0; i < 3; i++) {
      expect(find.text('Question $i'), findsOneWidget);
      await tester.enterText(find.byType(TextField), 'Fixture');
      await tester.ensureVisible(find.text('Confirm answer'));
      await tester.tap(find.text('Confirm answer'));
      await tester.pumpAndSettle();
    }
    expect(find.text('Interview complete'), findsOneWidget);
  });
}
