import 'package:flutter/material.dart';
import '../theme/carebeacon_theme.dart';

class BaselineRangeTrack extends StatelessWidget {
  final double? value;
  final double minScale;
  final double maxScale;
  final double? baselineMean;
  final double? baselineStd;
  final Color dotColor;
  final String unit;

  const BaselineRangeTrack({
    super.key,
    required this.value,
    required this.minScale,
    required this.maxScale,
    this.baselineMean,
    this.baselineStd,
    this.dotColor = CareBeaconColors.riskLowInk,
    this.unit = '',
  });

  double _pct(double v) => ((v - minScale) / (maxScale - minScale)).clamp(0.02, 0.98);

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        LayoutBuilder(
          builder: (context, constraints) {
            final w = constraints.maxWidth;
            final sd = (baselineStd != null && baselineStd! > 0) ? baselineStd! : (maxScale - minScale) * 0.08;
            return SizedBox(
              height: 16,
              child: Stack(
                alignment: Alignment.centerLeft,
                children: [
                  Container(
                    height: 8,
                    width: w,
                    decoration: BoxDecoration(
                      color: CareBeaconColors.subtle,
                      borderRadius: BorderRadius.circular(4),
                    ),
                  ),
                  if (baselineMean != null) ...[
                    Positioned(
                      left: w * _pct(baselineMean! - sd),
                      width: (w * (_pct(baselineMean! + sd) - _pct(baselineMean! - sd))).clamp(10, w),
                      child: Container(
                        height: 8,
                        decoration: BoxDecoration(
                          color: const Color(0xFFCBE4DD),
                          borderRadius: BorderRadius.circular(4),
                        ),
                      ),
                    ),
                    Positioned(
                      left: w * _pct(baselineMean!),
                      child: Container(
                        width: 2,
                        height: 12,
                        color: CareBeaconColors.textSecondary,
                      ),
                    ),
                  ],
                  if (value != null)
                    Positioned(
                      left: (w * _pct(value!) - 7).clamp(0, w - 14),
                      child: Container(
                        width: 14,
                        height: 14,
                        decoration: BoxDecoration(
                          color: dotColor,
                          shape: BoxShape.circle,
                          border: Border.all(color: Colors.white, width: 2),
                        ),
                      ),
                    ),
                ],
              ),
            );
          },
        ),
        const SizedBox(height: 4),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              baselineMean != null ? '30d baseline: ${baselineMean!.toStringAsFixed(1)}$unit' : 'Building 30d baseline',
              style: const TextStyle(fontSize: 11, color: CareBeaconColors.textSecondary),
            ),
            Text(
              '${minScale.toInt()}–${maxScale.toInt()}$unit',
              style: const TextStyle(fontSize: 11, color: CareBeaconColors.textSecondary),
            ),
          ],
        ),
      ],
    );
  }
}
