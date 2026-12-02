import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/carebeacon_theme.dart';
import '../widgets/disclaimers.dart';

class DisclaimersScreen extends StatefulWidget {
  const DisclaimersScreen({super.key});

  @override
  State<DisclaimersScreen> createState() => _DisclaimersScreenState();
}

class _DisclaimersScreenState extends State<DisclaimersScreen> {
  bool _ackHardware = false;
  bool _ackAi = false;
  bool _busy = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Safety Acknowledgements')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('Before you begin', style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 8),
            const Text('Please review and acknowledge both mandatory CareBeacon safety notices.'),
            const SizedBox(height: 16),
            const HardwareDisclaimerCard(),
            CheckboxListTile(
              value: _ackHardware,
              onChanged: (v) => setState(() => _ackHardware = v ?? false),
              title: const Text('I understand the consumer smartwatch hardware limitations (non-MDA/KKM/SIRIM).'),
              controlAffinity: ListTileControlAffinity.leading,
            ),
            const SizedBox(height: 12),
            const AiNonDiagnosticDisclaimerBar(),
            CheckboxListTile(
              value: _ackAi,
              onChanged: (v) => setState(() => _ackAi = v ?? false),
              title: const Text('I understand CareBeacon AI is non-diagnostic and does not replace a doctor.'),
              controlAffinity: ListTileControlAffinity.leading,
            ),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: (_ackHardware && _ackAi && !_busy)
                  ? () async {
                      setState(() => _busy = true);
                      await context.read<AppState>().acknowledgeDisclaimers();
                      if (!context.mounted) return;
                      Navigator.of(context).pushReplacementNamed('/profile-setup');
                    }
                  : null,
              child: Text(_busy ? 'Saving...' : 'Acknowledge & Continue'),
            ),
          ],
        ),
      ),
    );
  }
}

class HealthProfileSetupScreen extends StatefulWidget {
  final bool fromSettings;
  const HealthProfileSetupScreen({super.key, this.fromSettings = false});

  @override
  State<HealthProfileSetupScreen> createState() => _HealthProfileSetupScreenState();
}

class _HealthProfileSetupScreenState extends State<HealthProfileSetupScreen> {
  final _ageCtrl = TextEditingController(text: '64');
  final _contactCtrl = TextEditingController();
  String _sex = 'Male';
  String _condition = 'NONE';
  bool _respBaseline = false;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    final prof = context.read<AppState>().healthProfile;
    if (prof != null) {
      _ageCtrl.text = prof['age'].toString();
      _sex = prof['sex'] ?? 'Male';
      _condition = prof['chronic_condition'] ?? 'NONE';
      _respBaseline = prof['documented_respiratory_baseline'] == true;
      _contactCtrl.text = prof['emergency_contact'] ?? '';
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Health Profile Setup')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextField(
              controller: _ageCtrl,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Age'),
            ),
            const SizedBox(height: 14),
            DropdownButtonFormField<String>(
              initialValue: _sex,
              decoration: const InputDecoration(labelText: 'Biological Sex'),
              items: const [
                DropdownMenuItem(value: 'Male', child: Text('Male')),
                DropdownMenuItem(value: 'Female', child: Text('Female')),
                DropdownMenuItem(value: 'Other', child: Text('Other')),
              ],
              onChanged: (v) => setState(() => _sex = v ?? 'Male'),
            ),
            const SizedBox(height: 14),
            DropdownButtonFormField<String>(
              initialValue: _condition,
              decoration: const InputDecoration(labelText: 'Chronic Condition'),
              items: const [
                DropdownMenuItem(value: 'NONE', child: Text('None')),
                DropdownMenuItem(value: 'DIABETES_MELLITUS', child: Text('Diabetes Mellitus')),
                DropdownMenuItem(value: 'HYPERTENSION', child: Text('Hypertension')),
                DropdownMenuItem(value: 'DYSLIPIDEMIA', child: Text('Dyslipidemia')),
              ],
              onChanged: (v) => setState(() => _condition = v ?? 'NONE'),
            ),
            const SizedBox(height: 10),
            SwitchListTile(
              value: _respBaseline,
              onChanged: (v) => setState(() => _respBaseline = v),
              title: const Text('Documented Respiratory Baseline'),
              subtitle: const Text('Enable only if a doctor documented a chronic lower SpO2 baseline.'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _contactCtrl,
              decoration: const InputDecoration(
                labelText: 'Emergency Contact (Name & Phone)',
                hintText: 'e.g. Aisyah (+60 12-345 6789)',
              ),
            ),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: _busy
                  ? null
                  : () async {
                      setState(() => _busy = true);
                      await context.read<AppState>().saveHealthProfile(
                            age: int.tryParse(_ageCtrl.text) ?? 60,
                            sex: _sex,
                            chronicCondition: _condition,
                            documentedRespiratoryBaseline: _respBaseline,
                            emergencyContact: _contactCtrl.text.isEmpty ? 'Family Contact' : _contactCtrl.text,
                          );
                      if (!context.mounted) return;
                      if (widget.fromSettings) {
                        Navigator.pop(context);
                      } else {
                        Navigator.of(context).pushReplacementNamed('/wearable-setup');
                      }
                    },
              child: Text(_busy ? 'Saving...' : 'Save Health Profile'),
            ),
          ],
        ),
      ),
    );
  }
}

class WearableSetupScreen extends StatelessWidget {
  const WearableSetupScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final hc = state.healthConnect;
    return Scaffold(
      appBar: AppBar(title: const Text('Wearable & Google Fit Setup')),
      body: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Android Health Connect', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 6),
                    Text(hc.statusMessage ?? 'Connect Health Connect to read smartwatch Heart Rate, SpO2, Steps, and Sleep.'),
                    const SizedBox(height: 14),
                    ElevatedButton.icon(
                      onPressed: () async {
                        final ok = await hc.requestPermissions();
                        if (ok) await hc.syncHealthConnect();
                      },
                      icon: const Icon(Icons.health_and_safety_outlined),
                      label: const Text('Grant Health Connect Permissions'),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 14),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Google Fit Integration', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 6),
                    const Text('Sync compatible fitness & heart rate data directly from your Google Fit account.'),
                    const SizedBox(height: 14),
                    OutlinedButton.icon(
                      onPressed: () => hc.connectAndSyncGoogleFit(),
                      icon: const Icon(Icons.fitness_center),
                      label: Text(hc.googleFitConnected ? 'Connected: ${hc.googleFitAccountEmail}' : 'Connect Google Fit'),
                    ),
                  ],
                ),
              ),
            ),
            const Spacer(),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: CareBeaconColors.riskLowInk),
              onPressed: () => Navigator.of(context).pushReplacementNamed('/home'),
              child: const Text('Go to Health Dashboard'),
            ),
          ],
        ),
      ),
    );
  }
}
