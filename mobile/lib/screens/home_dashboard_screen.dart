import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/carebeacon_theme.dart';
import '../widgets/disclaimers.dart';
import '../widgets/risk_badge.dart';
import '../widgets/vital_card.dart';
import 'trends_and_bp_screen.dart';

class HomeDashboardScreen extends StatelessWidget {
  const HomeDashboardScreen({super.key});

  double? _baseMean(List<dynamic> baselines, String metric) {
    for (final b in baselines) {
      if (b['metric'] == metric && b['mean'] != null) return (b['mean'] as num).toDouble();
    }
    return null;
  }

  double? _baseStd(List<dynamic> baselines, String metric) {
    for (final b in baselines) {
      if (b['metric'] == metric && b['std_dev'] != null) return (b['std_dev'] as num).toDouble();
    }
    return null;
  }

  void _openMoodCheckIn(BuildContext context) {
    final noteCtrl = TextEditingController();
    String mood = 'Calm';
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => Padding(
          padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text('Optional Mood & Symptom Check-In', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                children: ['Calm', 'Happy', 'Tired', 'Anxious', 'Unwell'].map((m) {
                  return ChoiceChip(
                    label: Text(m),
                    selected: mood == m,
                    onSelected: (_) => setSheetState(() => mood = m),
                  );
                }).toList(),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: noteCtrl,
                maxLines: 2,
                decoration: const InputDecoration(
                  labelText: 'How are you feeling today? (Optional)',
                  hintText: 'e.g. Slight fatigue, or chest pain (triggers 999 warning)',
                ),
              ),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () async {
                  final res = await context.read<AppState>().api.request('POST', '/api/v1/checkins', body: {
                    'mood_tag': mood,
                    'symptom_tags': <String>[],
                    'free_text_note': noteCtrl.text.trim(),
                  });
                  if (!ctx.mounted) return;
                  Navigator.pop(ctx);
                  if (res['has_red_flag_symptom'] == true && context.mounted) {
                    showDialog(
                      context: context,
                      builder: (_) => AlertDialog(
                        title: const Text('URGENT: Seek Medical Help (999)', style: TextStyle(color: CareBeaconColors.riskHighInk)),
                        content: Text(res['emergency_advisory'] ?? 'Call 999 immediately.'),
                        actions: [
                          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Close')),
                        ],
                      ),
                    );
                  } else if (context.mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('Check-in saved for AI Virtual Caregiver context.')),
                    );
                  }
                },
                child: const Text('Save Check-In'),
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final risk = state.currentRisk;
    final latest = state.latestMetrics;
    final sync = state.syncManager;

    final hr = latest?['heart_rate'] as Map<String, dynamic>?;
    final spo2 = latest?['spo2'] as Map<String, dynamic>?;
    final bp = latest?['blood_pressure'] as Map<String, dynamic>?;
    final steps = latest?['steps'] as Map<String, dynamic>?;
    final stress = latest?['stress'] as Map<String, dynamic>?;
    final sleep = latest?['sleep'] as Map<String, dynamic>?;

    return RefreshIndicator(
      onRefresh: () => state.refreshAllData(),
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Offline / Sync status bar
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            decoration: BoxDecoration(
              color: sync.isOnline ? Colors.white : CareBeaconColors.riskModBg,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: sync.isOnline ? CareBeaconColors.border : CareBeaconColors.riskModBorder),
            ),
            child: Row(
              children: [
                Icon(
                  sync.isOnline ? Icons.cloud_done_outlined : Icons.cloud_off_outlined,
                  size: 18,
                  color: sync.isOnline ? CareBeaconColors.riskLowInk : CareBeaconColors.riskModInk,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    sync.isOnline
                        ? 'Online · Offline queue: ${sync.pendingQueueCount} record(s)'
                        : 'Offline mode · ${sync.pendingQueueCount} record(s) cached in SQLite',
                    style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                  ),
                ),
                TextButton(
                  onPressed: () async {
                    await state.healthConnect.syncHealthConnect();
                    await state.refreshAllData();
                  },
                  child: const Text('Sync Now'),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),

          // Overall Health Status Hero Card
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('Overall Health Status', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                      RiskBadge(riskLevel: risk?['risk_level']?.toString() ?? 'LOW_FIT'),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Text(
                    risk?['explanation_text']?.toString() ?? 'Sync wearable measurements to evaluate your health status.',
                    style: const TextStyle(fontSize: 14, height: 1.45, color: CareBeaconColors.textPrimary),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Quick Action Buttons (Large touch targets for older adults)
          Row(
            children: [
              Expanded(
                child: ElevatedButton.icon(
                  onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ManualBpScreen())),
                  icon: const Icon(Icons.favorite_outline, size: 18),
                  label: const Text('Log BP Cuff'),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _openMoodCheckIn(context),
                  icon: const Icon(Icons.mood_outlined, size: 18),
                  label: const Text('Mood Check-In'),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Six Core Health Metrics
          VitalCard(
            title: 'Heart Rate',
            valueText: hr?['value'] != null ? (hr!['value'] as num).toStringAsFixed(0) : '—',
            unit: 'bpm',
            numericValue: (hr?['value'] as num?)?.toDouble(),
            previousValue: (hr?['previous'] as num?)?.toDouble(),
            recordedAt: hr?['recorded_at']?.toString(),
            baselineMean: _baseMean(state.baselines, 'heart_rate'),
            baselineStd: _baseStd(state.baselines, 'heart_rate'),
            minScale: 40,
            maxScale: 140,
            isDemoData: hr?['is_demo_data'] == true,
          ),
          const SizedBox(height: 10),
          VitalCard(
            title: 'Blood Oxygen (SpO2)',
            valueText: spo2?['value'] != null ? (spo2!['value'] as num).toStringAsFixed(1) : '—',
            unit: '%',
            numericValue: (spo2?['value'] as num?)?.toDouble(),
            previousValue: (spo2?['previous'] as num?)?.toDouble(),
            recordedAt: spo2?['recorded_at']?.toString(),
            baselineMean: _baseMean(state.baselines, 'spo2'),
            baselineStd: _baseStd(state.baselines, 'spo2'),
            minScale: 88,
            maxScale: 100,
            statusColor: ((spo2?['value'] as num?)?.toDouble() ?? 98) < 95
                ? CareBeaconColors.riskHighInk
                : CareBeaconColors.riskLowInk,
            isDemoData: spo2?['is_demo_data'] == true,
          ),
          const SizedBox(height: 10),
          VitalCard(
            title: 'Blood Pressure (Manual Cuff)',
            valueText: (bp?['systolic'] != null && bp?['diastolic'] != null)
                ? '${bp!['systolic']}/${bp['diastolic']}'
                : '—',
            unit: 'mmHg',
            numericValue: (bp?['systolic'] as num?)?.toDouble(),
            previousValue: (bp?['previous_systolic'] as num?)?.toDouble(),
            recordedAt: bp?['recorded_at']?.toString(),
            minScale: 80,
            maxScale: 180,
            statusColor: CareBeaconColors.navy,
          ),
          const SizedBox(height: 10),
          VitalCard(
            title: 'Daily Steps',
            valueText: steps?['value'] != null ? (steps!['value'] as num).toInt().toString() : '—',
            unit: 'steps',
            numericValue: (steps?['value'] as num?)?.toDouble(),
            previousValue: (steps?['previous'] as num?)?.toDouble(),
            recordedAt: steps?['recorded_at']?.toString(),
            baselineMean: _baseMean(state.baselines, 'steps'),
            baselineStd: _baseStd(state.baselines, 'steps'),
            minScale: 0,
            maxScale: 12000,
            isDemoData: steps?['is_demo_data'] == true,
          ),
          const SizedBox(height: 10),
          VitalCard(
            title: 'Stress Level',
            valueText: stress?['value'] != null ? (stress!['value'] as num).toStringAsFixed(0) : '—',
            unit: '/ 100',
            numericValue: (stress?['value'] as num?)?.toDouble(),
            previousValue: (stress?['previous'] as num?)?.toDouble(),
            recordedAt: stress?['recorded_at']?.toString(),
            baselineMean: _baseMean(state.baselines, 'stress'),
            baselineStd: _baseStd(state.baselines, 'stress'),
            minScale: 0,
            maxScale: 100,
            statusColor: ((stress?['value'] as num?)?.toDouble() ?? 30) >= 75
                ? CareBeaconColors.riskModInk
                : CareBeaconColors.riskLowInk,
            isDemoData: stress?['is_demo_data'] == true,
          ),
          const SizedBox(height: 10),
          VitalCard(
            title: 'Sleep Duration',
            valueText: sleep?['value'] != null ? (sleep!['value'] as num).toStringAsFixed(1) : '—',
            unit: 'hours',
            numericValue: (sleep?['value'] as num?)?.toDouble(),
            previousValue: (sleep?['previous'] as num?)?.toDouble(),
            recordedAt: sleep?['recorded_at']?.toString(),
            baselineMean: _baseMean(state.baselines, 'sleep'),
            baselineStd: _baseStd(state.baselines, 'sleep'),
            minScale: 3,
            maxScale: 11,
            isDemoData: sleep?['is_demo_data'] == true,
          ),
          const SizedBox(height: 14),

          // Clearly Labelled Academic Demo Scenarios
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Demonstration Scenarios (Sample Data)', style: TextStyle(fontWeight: FontWeight.w700)),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      OutlinedButton(
                        onPressed: () => state.triggerDemoScenario('A'),
                        child: const Text('Scenario A: Fit'),
                      ),
                      OutlinedButton(
                        onPressed: () => state.triggerDemoScenario('B'),
                        child: const Text('Scenario B: Moderate'),
                      ),
                      OutlinedButton(
                        onPressed: () => state.triggerDemoScenario('C'),
                        child: const Text('Scenario C: SpO2 < 95%'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          const HardwareDisclaimerCard(),
          const SizedBox(height: 8),
          const AiNonDiagnosticDisclaimerBar(),
        ],
      ),
    );
  }
}
