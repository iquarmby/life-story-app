import 'package:flutter_test/flutter_test.dart';
import 'package:life_in_eight_songs/main.dart';
import 'dart:ui';

void main() {
  for (final width in [320.0, 1280.0]) {
    testWidgets('Landing page at width $width', (tester) async {
      await tester.binding.setSurfaceSize(Size(width, 640));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(const LifeInEightSongs());
      expect(find.text('Life in Eight Songs'), findsOneWidget);
      expect(find.text('Local prototype'), findsOneWidget);
      expect(find.textContaining('does not record'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}
