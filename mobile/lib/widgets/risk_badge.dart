import 'package:flutter/material.dart';
import '../theme/carebeacon_theme.dart';

class RiskBadge extends StatelessWidget {
  final String riskLevel;
  final bool large;

  const RiskBadge({super.key, required this.riskLevel, this.large = false});

  @override
  Widget build(BuildContext context) {
    final norm = riskLevel.toUpperCase();
    final isHigh = norm.contains('HIGH') || norm.contains('URGENT');
    final isMod = norm.contains('MODERATE');

    final Color bg = isHigh
        ? CareBeaconColors.riskHighBg
        : isMod
            ? CareBeaconColors.riskModBg
            : CareBeaconColors.riskLowBg;
    final Color ink = isHigh
        ? CareBeaconColors.riskHighInk
        : isMod
            ? CareBeaconColors.riskModInk
            : CareBeaconColors.riskLowInk;
    final Color border = isHigh
        ? CareBeaconColors.riskHighBorder
        : isMod
            ? CareBeaconColors.riskModBorder
            : CareBeaconColors.riskLowBorder;
    final IconData icon = isHigh
        ? Icons.error_outline_rounded
        : isMod
            ? Icons.warning_amber_rounded
            : Icons.check_circle_outline_rounded;
    final String label = isHigh
        ? 'High — Emergency'
        : isMod
            ? 'Moderate — Unfit'
            : 'Low — Fit';

    return Container(
      padding: EdgeInsets.symmetric(horizontal: large ? 14 : 10, vertical: large ? 8 : 5),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: border),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: large ? 18 : 15, color: ink),
          const SizedBox(width: 6),
          Text(
            label,
            style: TextStyle(
              color: ink,
              fontWeight: FontWeight.w700,
              fontSize: large ? 14 : 12,
            ),
          ),
        ],
      ),
    );
  }
}
