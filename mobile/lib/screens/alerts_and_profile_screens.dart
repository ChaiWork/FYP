import 'dart:io';
import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:provider/provider.dart';
import 'package:share_plus/share_plus.dart';
import '../state/app_state.dart';
import '../theme/carebeacon_theme.dart';
import '../widgets/risk_badge.dart';
import 'onboarding_screens.dart';

class AlertsScreen extends StatelessWidget {
  const AlertsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final alerts = state.alerts;

    return RefreshIndicator(
      onRefresh: () => state.refreshAllData(),
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('Health Alerts', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          const Text(
            'Respond using "Seeking Help" or "Ignore" so your caregiver stays informed.',
            style: TextStyle(color: CareBeaconColors.textSecondary),
          ),
          const SizedBox(height: 14),
          if (alerts.isEmpty)
            const Card(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Center(child: Text('No alerts recorded yet.')),
              ),
            )
          else
            ...alerts.map((a) {
              final alertId = a['id'] as String;
              final resp = a['response_type']?.toString() ?? 'PENDING';
              return Card(
                margin: const EdgeInsets.only(bottom: 12),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          RiskBadge(riskLevel: a['risk_severity']?.toString() ?? 'MODERATE'),
                          Text(
                            resp.replaceAll('_', ' '),
                            style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      Text(a['message']?.toString() ?? ''),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: ElevatedButton(
                              style: ElevatedButton.styleFrom(
                                backgroundColor: CareBeaconColors.riskLowInk,
                                minimumSize: const Size(48, 44),
                              ),
                              onPressed: () => state.respondToAlert(alertId, 'SEEKING_HELP'),
                              child: const Text('Seeking Help'),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: OutlinedButton(
                              onPressed: () => state.respondToAlert(alertId, 'IGNORE'),
                              child: const Text('Ignore'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              );
            }),
        ],
      ),
    );
  }
}

class ProfileSettingsScreen extends StatefulWidget {
  const ProfileSettingsScreen({super.key});

  @override
  State<ProfileSettingsScreen> createState() => _ProfileSettingsScreenState();
}

class _ProfileSettingsScreenState extends State<ProfileSettingsScreen> {
  String? _latestCode;
  bool _busy = false;

  Future<void> _generateCode() async {
    setState(() => _busy = true);
    try {
      final state = context.read<AppState>();
      final res = await state.api.request('POST', '/api/v1/caregiver/invite');
      if (!mounted) return;
      setState(() => _latestCode = res['pairing_code']?.toString());
      await state.refreshAllData();
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _exportPdf() async {
    setState(() => _busy = true);
    try {
      final api = context.read<AppState>().api;
      final rep = await api.request('POST', '/api/v1/reports/generate', body: {'days': 30});
      final bytes = await api.downloadPdfBytes(rep['id'] as String);
      final dir = await getTemporaryDirectory();
      final file = File('${dir.path}/carebeacon_clinic_summary.pdf');
      await file.writeAsBytes(bytes);
      await Share.shareXFiles([XFile(file.path)], text: 'CareBeacon Clinic Health Summary');
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('PDF export failed: $e')));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final user = state.currentUser;
    final profile = state.healthProfile;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: ListTile(
            leading: const CircleAvatar(backgroundColor: CareBeaconColors.navy, child: Icon(Icons.person, color: Colors.white)),
            title: Text(user?['full_name']?.toString() ?? 'Primary User', style: const TextStyle(fontWeight: FontWeight.w700)),
            subtitle: Text(user?['email']?.toString() ?? ''),
          ),
        ),
        const SizedBox(height: 12),

        // Health Profile & Recalibration
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Health Profile & Baseline', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                const SizedBox(height: 8),
                Text(
                  profile != null
                      ? 'Age: ${profile['age']} · Sex: ${profile['sex']} · Condition: ${profile['chronic_condition']}'
                      : 'Health profile not yet configured.',
                ),
                const SizedBox(height: 12),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton(
                      onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const HealthProfileSetupScreen(fromSettings: true)),
                      ),
                      child: const Text('Edit Health Profile'),
                    ),
                    OutlinedButton(
                      onPressed: () async {
                        await state.api.request('POST', '/api/v1/baseline/recalibrate-recovery');
                        await state.refreshAllData();
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(content: Text('30-day baseline recalibrated for post-illness recovery.')),
                          );
                        }
                      },
                      child: const Text('Recalibrate Baseline'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),

        // Wearable & Google Fit
        Card(
          child: ListTile(
            leading: const Icon(Icons.watch_outlined, color: CareBeaconColors.navy),
            title: const Text('Health Connect & Google Fit'),
            subtitle: Text(state.healthConnect.statusMessage ?? 'Manage smartwatch & Google Fit permissions'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const WearableSetupScreen())),
          ),
        ),
        const SizedBox(height: 12),

        // Caregiver Access Management
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Caregiver Access (Strictly View-Only)', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
                const SizedBox(height: 8),
                if (_latestCode != null)
                  Container(
                    margin: const EdgeInsets.only(bottom: 10),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: CareBeaconColors.riskLowBg,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text('Share Pairing Code: $_latestCode (expires in 24h)', style: const TextStyle(fontWeight: FontWeight.w700)),
                  ),
                ElevatedButton(
                  onPressed: _busy ? null : _generateCode,
                  child: const Text('Invite Caregiver (Generate Code)'),
                ),
                const SizedBox(height: 10),
                ...state.caregiverLinks.where((l) => l['is_active'] == true).map(
                  (l) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(l['caregiver_name']?.toString() ?? 'Pending Invite (${l['pairing_code']})'),
                    subtitle: Text('Permission: ${l['permission']}'),
                    trailing: TextButton(
                      onPressed: () async {
                        await state.api.request('DELETE', '/api/v1/caregiver/links/${l['id']}');
                        await state.refreshAllData();
                      },
                      child: const Text('Revoke', style: TextStyle(color: CareBeaconColors.riskHighInk)),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),

        // Clinic PDF Export
        ElevatedButton.icon(
          onPressed: _busy ? null : _exportPdf,
          icon: const Icon(Icons.picture_as_pdf_outlined),
          label: const Text('Export 30-Day Clinic PDF Summary'),
        ),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: () async {
            await state.logout();
            if (!context.mounted) return;
            Navigator.of(context).pushReplacementNamed('/login');
          },
          icon: const Icon(Icons.logout),
          label: const Text('Sign Out'),
        ),
      ],
    );
  }
}
