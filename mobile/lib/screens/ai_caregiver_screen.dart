import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/carebeacon_theme.dart';
import '../widgets/disclaimers.dart';

class AiCaregiverScreen extends StatefulWidget {
  const AiCaregiverScreen({super.key});

  @override
  State<AiCaregiverScreen> createState() => _AiCaregiverScreenState();
}

class _AiCaregiverScreenState extends State<AiCaregiverScreen> {
  final _msgCtrl = TextEditingController();
  final List<Map<String, dynamic>> _messages = [];
  bool _sending = false;

  static const _suggestions = [
    'How has my heart rate changed this week?',
    'Why did my health status become Moderate?',
    'Compare my sleep over the past month.',
    'What can I do to improve my sleep habits?',
    'Explain my recent health readings.',
  ];

  @override
  void initState() {
    super.initState();
    _loadHistory();
  }

  Future<void> _loadHistory() async {
    try {
      final hist = await context.read<AppState>().api.request('GET', '/api/v1/ai/history') as List<dynamic>;
      if (mounted) {
        setState(() {
          _messages
            ..clear()
            ..addAll(hist.cast<Map<String, dynamic>>());
        });
      }
    } catch (_) {}
  }

  Future<void> _send(String text) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty || _sending) return;
    _msgCtrl.clear();
    setState(() {
      _messages.add({'sender': 'user', 'content': trimmed, 'is_emergency_escalation': false});
      _sending = true;
    });

    try {
      final res = await context.read<AppState>().api.request('POST', '/api/v1/ai/chat', body: {
        'message': trimmed,
      }) as Map<String, dynamic>;
      if (mounted) {
        setState(() {
          _messages.add({
            'sender': 'assistant',
            'content': res['reply'],
            'is_emergency_escalation': res['is_emergency_escalation'] == true,
          });
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _messages.add({
            'sender': 'assistant',
            'content': 'Unable to reach AI Virtual Caregiver right now: $e',
            'is_emergency_escalation': false,
          });
        });
      }
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _clearHistory() async {
    await context.read<AppState>().api.request('DELETE', '/api/v1/ai/history');
    if (mounted) setState(() => _messages.clear());
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 6),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('AI Virtual Caregiver', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
              TextButton.icon(
                onPressed: _messages.isEmpty ? null : _clearHistory,
                icon: const Icon(Icons.delete_outline, size: 18),
                label: const Text('Clear'),
              ),
            ],
          ),
        ),
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 16),
          child: AiNonDiagnosticDisclaimerBar(),
        ),
        Expanded(
          child: _messages.isEmpty
              ? ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    const Text(
                      'Ask a question about your health readings, sleep, or 30-day baseline:',
                      style: TextStyle(fontWeight: FontWeight.w600, color: CareBeaconColors.textSecondary),
                    ),
                    const SizedBox(height: 12),
                    ..._suggestions.map(
                      (s) => Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: OutlinedButton(
                          onPressed: () => _send(s),
                          child: Align(alignment: Alignment.centerLeft, child: Text(s)),
                        ),
                      ),
                    ),
                  ],
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: _messages.length + (_sending ? 1 : 0),
                  itemBuilder: (ctx, i) {
                    if (i == _messages.length) {
                      return const Align(
                        alignment: Alignment.centerLeft,
                        child: Padding(
                          padding: EdgeInsets.all(8),
                          child: Text('Reviewing your personal 30-day baseline...', style: TextStyle(fontStyle: FontStyle.italic)),
                        ),
                      );
                    }
                    final m = _messages[i];
                    final isUser = m['sender'] == 'user';
                    final isEmergency = m['is_emergency_escalation'] == true;

                    return Align(
                      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                      child: Container(
                        margin: const EdgeInsets.only(bottom: 10),
                        padding: const EdgeInsets.all(14),
                        constraints: BoxConstraints(maxWidth: MediaQuery.of(ctx).size.width * 0.82),
                        decoration: BoxDecoration(
                          color: isEmergency
                              ? CareBeaconColors.riskHighBg
                              : (isUser ? CareBeaconColors.navy : Colors.white),
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(
                            color: isEmergency ? CareBeaconColors.riskHighBorder : CareBeaconColors.border,
                          ),
                        ),
                        child: Text(
                          m['content']?.toString() ?? '',
                          style: TextStyle(
                            color: isEmergency
                                ? CareBeaconColors.riskHighInk
                                : (isUser ? Colors.white : CareBeaconColors.textPrimary),
                            fontWeight: isEmergency ? FontWeight.w700 : FontWeight.w400,
                            height: 1.4,
                          ),
                        ),
                      ),
                    );
                  },
                ),
        ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _msgCtrl,
                  decoration: const InputDecoration(hintText: 'Ask about your readings or wellness...'),
                  onSubmitted: _send,
                ),
              ),
              const SizedBox(width: 8),
              IconButton.filled(
                style: IconButton.styleFrom(
                  backgroundColor: CareBeaconColors.navy,
                  minimumSize: const Size(48, 48),
                ),
                onPressed: _sending ? null : () => _send(_msgCtrl.text),
                icon: const Icon(Icons.send, color: Colors.white),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
