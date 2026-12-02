import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/carebeacon_theme.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _busy = false;
  String? _error;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.read<AppState>().login(_emailCtrl.text, _passCtrl.text);
      if (!mounted) return;
      final user = context.read<AppState>().currentUser!;
      final acked = user['non_mda_disclaimer_ack'] == true && user['ai_disclaimer_ack'] == true;
      Navigator.of(context).pushReplacementNamed(acked ? '/home' : '/disclaimers');
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: 24),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                decoration: BoxDecoration(
                  color: CareBeaconColors.navy,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.shield_outlined, color: Color(0xFF99D5C9), size: 20),
                    SizedBox(width: 8),
                    Text('CareBeacon', style: TextStyle(color: Colors.white, fontWeight: FontWeight.w700, fontSize: 16)),
                  ],
                ),
              ),
              const SizedBox(height: 20),
              Text('Welcome back', style: Theme.of(context).textTheme.headlineSmall),
              const SizedBox(height: 6),
              Text(
                'Monitor your wearable health trends, personal 30-day baseline, and AI wellness guidance.',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 24),
              if (_error != null)
                Container(
                  margin: const EdgeInsets.only(bottom: 16),
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: CareBeaconColors.riskHighBg,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: CareBeaconColors.riskHighBorder),
                  ),
                  child: Text(_error!, style: const TextStyle(color: CareBeaconColors.riskHighInk)),
                ),
              TextField(
                controller: _emailCtrl,
                keyboardType: TextInputType.emailAddress,
                decoration: const InputDecoration(labelText: 'Email Address'),
              ),
              const SizedBox(height: 14),
              TextField(
                controller: _passCtrl,
                obscureText: true,
                decoration: const InputDecoration(labelText: 'Password'),
              ),
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: () => Navigator.pushNamed(context, '/forgot-password'),
                  child: const Text('Forgot Password?'),
                ),
              ),
              const SizedBox(height: 12),
              ElevatedButton(
                onPressed: _busy ? null : _submit,
                child: Text(_busy ? 'Signing in...' : 'Sign In'),
              ),
              const SizedBox(height: 16),
              OutlinedButton(
                onPressed: () {
                  _emailCtrl.text = 'ahmad.rahman@carebeacon.demo';
                  _passCtrl.text = 'CareBeacon123!';
                },
                child: const Text('Fill Demo Primary User (Ahmad)'),
              ),
              const SizedBox(height: 16),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Text('New to CareBeacon? '),
                  TextButton(
                    onPressed: () => Navigator.pushNamed(context, '/register'),
                    child: const Text('Create Account'),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _nameCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _busy = false;
  String? _error;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await context.read<AppState>().register(_nameCtrl.text, _emailCtrl.text, _passCtrl.text);
      if (!mounted) return;
      Navigator.of(context).pushReplacementNamed('/disclaimers');
    } catch (e) {
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Create Account')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_error != null)
              Container(
                margin: const EdgeInsets.only(bottom: 16),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: CareBeaconColors.riskHighBg,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: CareBeaconColors.riskHighBorder),
                ),
                child: Text(_error!, style: const TextStyle(color: CareBeaconColors.riskHighInk)),
              ),
            TextField(controller: _nameCtrl, decoration: const InputDecoration(labelText: 'Full Name')),
            const SizedBox(height: 14),
            TextField(
              controller: _emailCtrl,
              keyboardType: TextInputType.emailAddress,
              decoration: const InputDecoration(labelText: 'Email Address'),
            ),
            const SizedBox(height: 14),
            TextField(
              controller: _passCtrl,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'Password (min. 8 characters)'),
            ),
            const SizedBox(height: 24),
            ElevatedButton(
              onPressed: _busy ? null : _submit,
              child: Text(_busy ? 'Creating...' : 'Continue to Disclaimers'),
            ),
          ],
        ),
      ),
    );
  }
}

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  final _emailCtrl = TextEditingController();
  final _codeCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _codeSent = false;
  String? _msg;

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    return Scaffold(
      appBar: AppBar(title: const Text('Reset Password')),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_msg != null)
              Container(
                margin: const EdgeInsets.only(bottom: 16),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: CareBeaconColors.riskLowBg,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: Text(_msg!, style: const TextStyle(color: CareBeaconColors.riskLowInk)),
              ),
            if (!_codeSent) ...[
              TextField(controller: _emailCtrl, decoration: const InputDecoration(labelText: 'Account Email')),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () async {
                  final res = await api.request('POST', '/api/v1/auth/forgot-password', auth: false, body: {
                    'email': _emailCtrl.text.trim(),
                  });
                  setState(() {
                    _codeSent = true;
                    _msg = 'Reset code: ${res['demo_reset_code'] ?? 'Check email'}';
                  });
                },
                child: const Text('Send Reset Code'),
              ),
            ] else ...[
              TextField(controller: _codeCtrl, decoration: const InputDecoration(labelText: 'Reset Code')),
              const SizedBox(height: 12),
              TextField(controller: _passCtrl, obscureText: true, decoration: const InputDecoration(labelText: 'New Password')),
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: () async {
                  await api.request('POST', '/api/v1/auth/reset-password', auth: false, body: {
                    'reset_code': _codeCtrl.text.trim(),
                    'new_password': _passCtrl.text,
                  });
                  if (!context.mounted) return;
                  Navigator.pop(context);
                },
                child: const Text('Update Password'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
