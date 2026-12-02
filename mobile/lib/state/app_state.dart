import 'package:flutter/foundation.dart';
import '../services/api_service.dart';
import '../services/fcm_service.dart';
import '../services/health_connect_service.dart';
import '../services/sync_manager.dart';

class AppState extends ChangeNotifier {
  final ApiService api;
  final SyncManager syncManager;
  final HealthConnectService healthConnect;
  final FcmService fcm;

  Map<String, dynamic>? currentUser;
  Map<String, dynamic>? healthProfile;
  Map<String, dynamic>? latestMetrics;
  List<dynamic> baselines = [];
  Map<String, dynamic>? currentRisk;
  List<dynamic> riskHistory = [];
  List<dynamic> alerts = [];
  List<dynamic> caregiverLinks = [];
  bool isLoadingDashboard = false;
  String? errorMessage;

  AppState({
    required this.api,
    required this.syncManager,
    required this.healthConnect,
    required this.fcm,
  });

  Future<bool> tryRestoreSession() async {
    final token = await api.getAccessToken();
    if (token == null) return false;
    try {
      currentUser = await api.request('GET', '/api/v1/auth/me') as Map<String, dynamic>;
      await syncManager.initialize();
      await healthConnect.checkStatus();
      await fcm.initializeAndRegisterToken();
      await refreshAllData();
      notifyListeners();
      return true;
    } catch (_) {
      await api.clearTokens();
      return false;
    }
  }

  Future<void> login(String email, String password) async {
    final res = await api.request('POST', '/api/v1/auth/login', auth: false, body: {
      'email': email.trim(),
      'password': password,
    }) as Map<String, dynamic>;
    await api.saveTokens(res['access_token'] as String, res['refresh_token'] as String);
    currentUser = res['user'] as Map<String, dynamic>;
    await syncManager.initialize();
    await healthConnect.checkStatus();
    await fcm.initializeAndRegisterToken();
    await refreshAllData();
    notifyListeners();
  }

  Future<void> register(String fullName, String email, String password) async {
    final res = await api.request('POST', '/api/v1/auth/register', auth: false, body: {
      'full_name': fullName.trim(),
      'email': email.trim(),
      'password': password,
      'role': 'PRIMARY',
    }) as Map<String, dynamic>;
    await api.saveTokens(res['access_token'] as String, res['refresh_token'] as String);
    currentUser = res['user'] as Map<String, dynamic>;
    await syncManager.initialize();
    await healthConnect.checkStatus();
    notifyListeners();
  }

  Future<void> acknowledgeDisclaimers() async {
    currentUser = await api.request('POST', '/api/v1/auth/acknowledge-disclaimers', body: {
      'non_mda_disclaimer_ack': true,
      'ai_disclaimer_ack': true,
    }) as Map<String, dynamic>;
    notifyListeners();
  }

  Future<void> saveHealthProfile({
    required int age,
    required String sex,
    required String chronicCondition,
    required bool documentedRespiratoryBaseline,
    required String emergencyContact,
  }) async {
    healthProfile = await api.request('PUT', '/api/v1/profile', body: {
      'age': age,
      'sex': sex,
      'chronic_condition': chronicCondition,
      'documented_respiratory_baseline': documentedRespiratoryBaseline,
      'emergency_contact': emergencyContact,
    }) as Map<String, dynamic>;
    notifyListeners();
  }

  Future<void> refreshAllData() async {
    if (currentUser == null) return;
    isLoadingDashboard = true;
    errorMessage = null;
    notifyListeners();

    try {
      final results = await Future.wait([
        api.request('GET', '/api/v1/telemetry/latest'),
        api.request('GET', '/api/v1/baseline'),
        api.request('GET', '/api/v1/risk/current'),
        api.request('GET', '/api/v1/risk/history?limit=20'),
        api.request('GET', '/api/v1/alerts?limit=40'),
        api.request('GET', '/api/v1/caregiver/links'),
      ]);
      latestMetrics = results[0] as Map<String, dynamic>;
      baselines = results[1] as List<dynamic>;
      currentRisk = results[2] as Map<String, dynamic>;
      riskHistory = results[3] as List<dynamic>;
      alerts = results[4] as List<dynamic>;
      caregiverLinks = results[5] as List<dynamic>;

      try {
        healthProfile = await api.request('GET', '/api/v1/profile') as Map<String, dynamic>;
      } catch (_) {
        healthProfile = null;
      }
    } catch (e) {
      errorMessage = e.toString();
    } finally {
      isLoadingDashboard = false;
      notifyListeners();
    }
  }

  Future<void> logManualBloodPressure(int systolic, int diastolic) async {
    await api.request('POST', '/api/v1/telemetry/blood-pressure', body: {
      'systolic_bp': systolic,
      'diastolic_bp': diastolic,
      'device_source': 'manual_home_cuff',
    });
    await refreshAllData();
  }

  Future<void> triggerDemoScenario(String scenario) async {
    await api.request('POST', '/api/v1/demo/scenario/$scenario');
    await refreshAllData();
  }

  Future<void> respondToAlert(String alertId, String responseType) async {
    await api.request('PATCH', '/api/v1/alerts/$alertId/respond', body: {
      'response_type': responseType,
    });
    await refreshAllData();
  }

  Future<void> logout() async {
    final refresh = await api.getRefreshToken();
    if (refresh != null) {
      try {
        await api.request('POST', '/api/v1/auth/logout', body: {'refresh_token': refresh});
      } catch (_) {}
    }
    await api.clearTokens();
    currentUser = null;
    healthProfile = null;
    latestMetrics = null;
    notifyListeners();
  }
}
