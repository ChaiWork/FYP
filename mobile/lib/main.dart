import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'screens/ai_caregiver_screen.dart';
import 'screens/alerts_and_profile_screens.dart';
import 'screens/auth_screens.dart';
import 'screens/home_dashboard_screen.dart';
import 'screens/onboarding_screens.dart';
import 'screens/trends_and_bp_screen.dart';
import 'services/api_service.dart';
import 'services/fcm_service.dart';
import 'services/health_connect_service.dart';
import 'services/local_db_service.dart';
import 'services/sync_manager.dart';
import 'state/app_state.dart';
import 'theme/carebeacon_theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final api = ApiService();
  final localDb = LocalDbService();
  final syncManager = SyncManager(api: api, localDb: localDb);
  final healthConnect = HealthConnectService(api: api, syncManager: syncManager);
  final fcm = FcmService(api);

  runApp(
    ChangeNotifierProvider(
      create: (_) => AppState(
        api: api,
        syncManager: syncManager,
        healthConnect: healthConnect,
        fcm: fcm,
      ),
      child: const CareBeaconApp(),
    ),
  );
}

class CareBeaconApp extends StatelessWidget {
  const CareBeaconApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'CareBeacon',
      debugShowCheckedModeBanner: false,
      theme: buildCareBeaconTheme(),
      initialRoute: '/',
      routes: {
        '/': (_) => const SplashGateScreen(),
        '/login': (_) => const LoginScreen(),
        '/register': (_) => const RegisterScreen(),
        '/forgot-password': (_) => const ForgotPasswordScreen(),
        '/disclaimers': (_) => const DisclaimersScreen(),
        '/profile-setup': (_) => const HealthProfileSetupScreen(),
        '/wearable-setup': (_) => const WearableSetupScreen(),
        '/home': (_) => const MainShellScreen(),
      },
    );
  }
}

class SplashGateScreen extends StatefulWidget {
  const SplashGateScreen({super.key});

  @override
  State<SplashGateScreen> createState() => _SplashGateScreenState();
}

class _SplashGateScreenState extends State<SplashGateScreen> {
  @override
  void initState() {
    super.initState();
    _boot();
  }

  Future<void> _boot() async {
    final restored = await context.read<AppState>().tryRestoreSession();
    if (!mounted) return;
    Navigator.of(context).pushReplacementNamed(restored ? '/home' : '/login');
  }

  @override
  Widget build(BuildContext context) {
    return const Scaffold(
      backgroundColor: CareBeaconColors.navy,
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.shield_outlined, size: 56, color: Color(0xFF99D5C9)),
            SizedBox(height: 14),
            Text('CareBeacon', style: TextStyle(color: Colors.white, fontSize: 28, fontWeight: FontWeight.w700)),
            SizedBox(height: 6),
            Text('AI Wearable Health Monitoring', style: TextStyle(color: Colors.white70, fontSize: 14)),
          ],
        ),
      ),
    );
  }
}

class MainShellScreen extends StatefulWidget {
  const MainShellScreen({super.key});

  @override
  State<MainShellScreen> createState() => _MainShellScreenState();
}

class _MainShellScreenState extends State<MainShellScreen> {
  int _tabIndex = 0;

  static const _screens = [
    HomeDashboardScreen(),
    HealthTrendsScreen(),
    AiCaregiverScreen(),
    AlertsScreen(),
    ProfileSettingsScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('CareBeacon')),
      body: _screens[_tabIndex],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (i) => setState(() => _tabIndex = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.show_chart), label: 'Trends'),
          NavigationDestination(icon: Icon(Icons.chat_bubble_outline), label: 'AI Caregiver'),
          NavigationDestination(icon: Icon(Icons.notifications_outlined), label: 'Alerts'),
          NavigationDestination(icon: Icon(Icons.person_outline), label: 'Profile'),
        ],
      ),
    );
  }
}
