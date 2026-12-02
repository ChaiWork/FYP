import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/carebeacon_theme.dart';

class HealthTrendsScreen extends StatefulWidget {
  const HealthTrendsScreen({super.key});

  @override
  State<HealthTrendsScreen> createState() => _HealthTrendsScreenState();
}

class _HealthTrendsScreenState extends State<HealthTrendsScreen> {
  String _horizon = 'weekly';
  String _selectedMetric = 'heart_rate_bpm';
  List<dynamic> _history = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _loadHistory();
  }

  Future<void> _loadHistory() async {
    setState(() => _loading = true);
    try {
      final res = await context.read<AppState>().api.request(
        'GET',
        '/api/v1/telemetry/history?horizon=$_horizon&limit=120',
      );
      setState(() => _history = res as List<dynamic>);
    } catch (_) {}
    if (mounted) setState(() => _loading = false);
  }

  @override
  Widget build(BuildContext context) {
    final spots = <FlSpot>[];
    for (int i = 0; i < _history.length; i++) {
      final v = _history[i][_selectedMetric];
      if (v != null) {
        spots.add(FlSpot(i.toDouble(), (v as num).toDouble()));
      }
    }

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('Health Trends vs. 30-Day Baseline', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
        const SizedBox(height: 12),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'daily', label: Text('Daily')),
            ButtonSegment(value: 'weekly', label: Text('Weekly')),
            ButtonSegment(value: 'monthly', label: Text('Monthly')),
          ],
          selected: {_horizon},
          onSelectionChanged: (s) {
            _horizon = s.first;
            _loadHistory();
          },
        ),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          initialValue: _selectedMetric,
          decoration: const InputDecoration(labelText: 'Select Health Metric'),
          items: const [
            DropdownMenuItem(value: 'heart_rate_bpm', child: Text('Heart Rate (bpm)')),
            DropdownMenuItem(value: 'spo2_percent', child: Text('Blood Oxygen SpO2 (%)')),
            DropdownMenuItem(value: 'systolic_bp', child: Text('Systolic Blood Pressure (mmHg)')),
            DropdownMenuItem(value: 'step_count', child: Text('Daily Steps')),
            DropdownMenuItem(value: 'stress_score', child: Text('Stress Score (0–100)')),
            DropdownMenuItem(value: 'sleep_duration_hrs', child: Text('Sleep Duration (hours)')),
          ],
          onChanged: (v) => setState(() => _selectedMetric = v ?? 'heart_rate_bpm'),
        ),
        const SizedBox(height: 16),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: SizedBox(
              height: 240,
              child: _loading
                  ? const Center(child: Text('Loading chart...'))
                  : spots.isEmpty
                      ? const Center(child: Text('No readings available for this metric and timeframe.'))
                      : LineChart(
                          LineChartData(
                            gridData: const FlGridData(show: true),
                            titlesData: const FlTitlesData(
                              topTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
                              rightTitles: AxisTitles(sideTitles: SideTitles(showTitles: false)),
                            ),
                            borderData: FlBorderData(show: false),
                            lineBarsData: [
                              LineChartBarData(
                                spots: spots,
                                isCurved: true,
                                color: CareBeaconColors.navy,
                                barWidth: 3,
                                dotData: const FlDotData(show: true),
                              ),
                            ],
                          ),
                        ),
            ),
          ),
        ),
        const SizedBox(height: 16),
        ElevatedButton.icon(
          onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const ManualBpScreen())),
          icon: const Icon(Icons.add),
          label: const Text('Enter Home Blood Pressure Cuff Reading'),
        ),
      ],
    );
  }
}

class ManualBpScreen extends StatefulWidget {
  const ManualBpScreen({super.key});

  @override
  State<ManualBpScreen> createState() => _ManualBpScreenState();
}

class _ManualBpScreenState extends State<ManualBpScreen> {
  final _sysCtrl = TextEditingController();
  final _diaCtrl = TextEditingController();
  bool _busy = false;
  String? _error;

  Future<void> _save() async {
    final sys = int.tryParse(_sysCtrl.text.trim());
    final dia = int.tryParse(_diaCtrl.text.trim());
    if (sys == null || dia == null || sys < 60 || sys > 260 || dia < 40 || dia > 160) {
      setState(() => _error = 'Enter valid Systolic (60–260) and Diastolic (40–160) mmHg values.');
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.read<AppState>().logManualBloodPressure(sys, dia);
      if (!mounted) return;
      Navigator.pop(context);
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Log Blood Pressure')),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Enter readings measured from a home or clinical blood pressure cuff monitor. Standard smartwatches cannot measure BP without a cuff.',
              style: TextStyle(fontSize: 13.5, color: CareBeaconColors.textSecondary),
            ),
            const SizedBox(height: 16),
            if (_error != null)
              Container(
                margin: const EdgeInsets.only(bottom: 12),
                padding: const EdgeInsets.all(10),
                color: CareBeaconColors.riskHighBg,
                child: Text(_error!, style: const TextStyle(color: CareBeaconColors.riskHighInk)),
              ),
            TextField(
              controller: _sysCtrl,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Systolic (mmHg)', hintText: 'e.g. 122'),
            ),
            const SizedBox(height: 14),
            TextField(
              controller: _diaCtrl,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Diastolic (mmHg)', hintText: 'e.g. 78'),
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: _busy ? null : _save,
              child: Text(_busy ? 'Saving...' : 'Save Blood Pressure Reading'),
            ),
          ],
        ),
      ),
    );
  }
}
