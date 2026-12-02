import 'package:flutter/material.dart';
import '../theme/carebeacon_theme.dart';

class HardwareDisclaimerCard extends StatelessWidget {
  const HardwareDisclaimerCard({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: CareBeaconColors.subtle,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: CareBeaconColors.border),
      ),
      child: const Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.watch_outlined, color: CareBeaconColors.navy, size: 20),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Hardware Limitation Notice: Consumer smartwatches are not certified by Malaysia\'s Medical Device Authority (MDA under KKM via SIRIM) as clinical medical devices. Readings are approximate and may be affected by device differences, movement, skin perfusion, SpO2 sensor accuracy, and battery condition.',
              style: TextStyle(fontSize: 12.5, color: CareBeaconColors.textPrimary, height: 1.4),
            ),
          ),
        ],
      ),
    );
  }
}

class AiNonDiagnosticDisclaimerBar extends StatelessWidget {
  const AiNonDiagnosticDisclaimerBar({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: CareBeaconColors.border),
      ),
      child: const Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.verified_user_outlined, color: CareBeaconColors.riskLowInk, size: 18),
          SizedBox(width: 8),
          Expanded(
            child: Text(
              'CareBeacon provides health awareness and wellness support. AI-generated information is not a medical diagnosis and must not replace advice from licensed healthcare professionals.',
              style: TextStyle(fontSize: 12, color: CareBeaconColors.textSecondary, height: 1.35),
            ),
          ),
        ],
      ),
    );
  }
}
