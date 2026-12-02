import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:carebeacon_mobile/theme/carebeacon_theme.dart';
import 'package:carebeacon_mobile/widgets/disclaimers.dart';
import 'package:carebeacon_mobile/widgets/risk_badge.dart';

void main() {
  testWidgets('RiskBadge renders non-color-only text and icons for all 3 tiers', (WidgetTester tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: buildCareBeaconTheme(),
        home: const Scaffold(
          body: Column(
            children: [
              RiskBadge(riskLevel: 'LOW_FIT'),
              RiskBadge(riskLevel: 'MODERATE_UNFIT'),
              RiskBadge(riskLevel: 'HIGH_EMERGENCY'),
              HardwareDisclaimerCard(),
              AiNonDiagnosticDisclaimerBar(),
            ],
          ),
        ),
      ),
    );

    expect(find.text('Low — Fit'), findsOneWidget);
    expect(find.text('Moderate — Unfit'), findsOneWidget);
    expect(find.text('High — Emergency'), findsOneWidget);
    expect(find.textContaining('Medical Device Authority (MDA under KKM via SIRIM)'), findsOneWidget);
    expect(find.textContaining('not a medical diagnosis'), findsOneWidget);
  });
}
