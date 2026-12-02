import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../theme/carebeacon_theme.dart';
import 'baseline_range_track.dart';

class VitalCard extends StatelessWidget {
  final String title;
  final String valueText;
  final String unit;
  final double? numericValue;
  final double? previousValue;
  final String? recordedAt;
  final double? baselineMean;
  final double? baselineStd;
  final double minScale;
  final double maxScale;
  final Color statusColor;
  final bool isDemoData;
  final VoidCallback? onTap;

  const VitalCard({
    super.key,
    required this.title,
    required this.valueText,
    required this.unit,
    required this.numericValue,
    this.previousValue,
    this.recordedAt,
    this.baselineMean,
    this.baselineStd,
    required this.minScale,
    required this.maxScale,
    this.statusColor = CareBeaconColors.riskLowInk,
    this.isDemoData = false,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final delta = (numericValue != null && previousValue != null) ? numericValue! - previousValue! : null;
    String timeLabel = 'No reading yet';
    if (recordedAt != null) {
      final parsed = DateTime.tryParse(recordedAt!);
      if (parsed != null) {
        timeLabel = DateFormat('MMM d, HH:mm').format(parsed.toLocal());
      }
    }

    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Text(
                      title,
                      style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: CareBeaconColors.textSecondary),
                    ),
                  ),
                  if (isDemoData)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: CareBeaconColors.subtle,
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: const Text('Demo', style: TextStyle(fontSize: 11, color: CareBeaconColors.textSecondary)),
                    ),
                ],
              ),
              const SizedBox(height: 8),
              Row(
                crossAxisAlignment: CrossAxisAlignment.baseline,
                textBaseline: TextBaseline.alphabetic,
                children: [
                  Text(
                    valueText,
                    style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w700, color: CareBeaconColors.textPrimary),
                  ),
                  const SizedBox(width: 6),
                  Text(unit, style: const TextStyle(fontSize: 14, color: CareBeaconColors.textSecondary)),
                  const Spacer(),
                  if (delta != null)
                    Row(
                      children: [
                        Icon(
                          delta > 0 ? Icons.north_east : (delta < 0 ? Icons.south_east : Icons.remove),
                          size: 14,
                          color: CareBeaconColors.textSecondary,
                        ),
                        Text(
                          delta > 0 ? '+${delta.toStringAsFixed(1)}' : delta.toStringAsFixed(1),
                          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: CareBeaconColors.textSecondary),
                        ),
                      ],
                    ),
                ],
              ),
              const SizedBox(height: 10),
              BaselineRangeTrack(
                value: numericValue,
                minScale: minScale,
                maxScale: maxScale,
                baselineMean: baselineMean,
                baselineStd: baselineStd,
                dotColor: statusColor,
                unit: unit.isNotEmpty ? ' $unit' : '',
              ),
              const SizedBox(height: 8),
              Text('Collected: $timeLabel', style: const TextStyle(fontSize: 12, color: CareBeaconColors.textSecondary)),
            ],
          ),
        ),
      ),
    );
  }
}
