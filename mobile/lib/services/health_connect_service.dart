import 'package:flutter/foundation.dart';
import 'package:google_sign_in/google_sign_in.dart';
import 'package:health/health.dart';
import 'api_service.dart';
import 'sync_manager.dart';

enum WearableConnectionState {
  unknown,
  connected,
  disconnected,
  permissionsRevoked,
  healthConnectUnavailable,
}

class HealthConnectService extends ChangeNotifier {
  final Health _health = Health();
  final GoogleSignIn _googleSignIn = GoogleSignIn(
    scopes: <String>[
      'https://www.googleapis.com/auth/fitness.activity.read',
      'https://www.googleapis.com/auth/fitness.heart_rate.read',
      'https://www.googleapis.com/auth/fitness.oxygen_saturation.read',
      'https://www.googleapis.com/auth/fitness.sleep.read',
    ],
  );

  final ApiService api;
  final SyncManager syncManager;

  WearableConnectionState connectionState = WearableConnectionState.unknown;
  bool googleFitConnected = false;
  String? googleFitAccountEmail;
  String? statusMessage;
  DateTime? lastSyncTime;

  static final List<HealthDataType> _readTypes = [
    HealthDataType.HEART_RATE,
    HealthDataType.RESTING_HEART_RATE,
    HealthDataType.BLOOD_OXYGEN,
    HealthDataType.STEPS,
    HealthDataType.SLEEP_ASLEEP,
  ];

  HealthConnectService({required this.api, required this.syncManager});

  Future<void> checkStatus() async {
    try {
      await _health.configure();
      final available = await _health.isHealthConnectAvailable();
      if (!available) {
        connectionState = WearableConnectionState.healthConnectUnavailable;
        statusMessage = 'Android Health Connect is not installed or enabled on this device.';
        notifyListeners();
        return;
      }

      final hasPerms = await _health.hasPermissions(_readTypes);
      if (hasPerms == true) {
        connectionState = WearableConnectionState.connected;
        statusMessage = 'Android Health Connect permissions active.';
      } else {
        connectionState = WearableConnectionState.disconnected;
        statusMessage = 'Grant Health Connect permissions to sync smartwatch & Google Fit data.';
      }
    } catch (e) {
      connectionState = WearableConnectionState.disconnected;
      statusMessage = 'Health Connect check unavailable on this environment.';
    }
    notifyListeners();
  }

  Future<bool> requestPermissions() async {
    try {
      await _health.configure();
      final available = await _health.isHealthConnectAvailable();
      if (!available) {
        connectionState = WearableConnectionState.healthConnectUnavailable;
        statusMessage = 'Install Android Health Connect from Google Play to connect your wearable.';
        notifyListeners();
        return false;
      }
      final granted = await _health.requestAuthorization(_readTypes);
      if (granted) {
        connectionState = WearableConnectionState.connected;
        statusMessage = 'Connected to Android Health Connect.';
      } else {
        connectionState = WearableConnectionState.permissionsRevoked;
        statusMessage = 'Health Connect permissions were denied or revoked.';
      }
      notifyListeners();
      return granted;
    } catch (e) {
      connectionState = WearableConnectionState.disconnected;
      statusMessage = 'Could not request Health Connect permissions: $e';
      notifyListeners();
      return false;
    }
  }

  /// Incrementally reads real wearable metrics from Android Health Connect (including Google Fit
  /// records bridged into Health Connect) and queues them for idempotent backend sync.
  /// Never fabricates missing metrics.
  Future<int> syncHealthConnect({int days = 7}) async {
    final hasPerms = await _health.hasPermissions(_readTypes);
    if (hasPerms != true) {
      connectionState = WearableConnectionState.permissionsRevoked;
      statusMessage = 'Health Connect permissions are missing or revoked.';
      notifyListeners();
      return 0;
    }

    final now = DateTime.now();
    final start = lastSyncTime ?? now.subtract(Duration(days: days));

    final points = await _health.getHealthDataFromTypes(
      types: _readTypes,
      startTime: start,
      endTime: now,
    );

    if (points.isEmpty) {
      statusMessage = 'No new wearable readings found since last sync.';
      notifyListeners();
      return 0;
    }

    // Group points by hour bucket to normalize heterogeneous smartwatch brands
    final Map<String, Map<String, dynamic>> buckets = {};
    for (final p in points) {
      final dt = p.dateTo.toUtc();
      final bucketKey = '${dt.year}-${dt.month}-${dt.day}-${dt.hour}';
      final entry = buckets.putIfAbsent(bucketKey, () {
        return {
          'client_record_id': 'hc_${p.sourceName}_$bucketKey',
          'recorded_at': dt.toIso8601String(),
          'device_source': 'health_connect',
          'watch_brand': p.sourceName.isNotEmpty ? p.sourceName : 'Health Connect',
          'is_demo_data': false,
        };
      });

      final val = p.value;
      if (val is NumericHealthValue) {
        final numVal = val.numericValue.toDouble();
        if (p.type == HealthDataType.HEART_RATE || p.type == HealthDataType.RESTING_HEART_RATE) {
          entry['heart_rate_bpm'] = numVal;
        } else if (p.type == HealthDataType.BLOOD_OXYGEN) {
          entry['spo2_percent'] = numVal <= 1.0 ? numVal * 100.0 : numVal;
        } else if (p.type == HealthDataType.STEPS) {
          entry['step_count'] = ((entry['step_count'] as int?) ?? 0) + numVal.toInt();
        } else if (p.type == HealthDataType.SLEEP_ASLEEP) {
          final hrs = p.dateTo.difference(p.dateFrom).inMinutes / 60.0;
          entry['sleep_duration_hrs'] = ((entry['sleep_duration_hrs'] as double?) ?? 0.0) + hrs;
        }
      }
    }

    final normalized = buckets.values.toList();
    await syncManager.queueAndSync(normalized);
    lastSyncTime = now;
    statusMessage = 'Synced ${normalized.length} normalized Health Connect record(s).';
    notifyListeners();
    return normalized.length;
  }

  /// Connects directly to Google Fit via OAuth2 and triggers backend Google Fit REST sync.
  Future<bool> connectAndSyncGoogleFit({int days = 7}) async {
    try {
      final account = await _googleSignIn.signIn();
      if (account == null) {
        statusMessage = 'Google Fit sign-in was cancelled.';
        notifyListeners();
        return false;
      }
      final auth = await account.authentication;
      final accessToken = auth.accessToken;
      if (accessToken == null) {
        statusMessage = 'Google Fit access token unavailable.';
        notifyListeners();
        return false;
      }

      googleFitConnected = true;
      googleFitAccountEmail = account.email;
      await api.request('POST', '/api/v1/telemetry/google-fit/sync', body: {
        'access_token': accessToken,
        'days': days,
      });
      lastSyncTime = DateTime.now();
      statusMessage = 'Synced Google Fit data for ${account.email}.';
      notifyListeners();
      return true;
    } catch (e) {
      statusMessage = 'Google Fit sync unavailable: $e';
      notifyListeners();
      return false;
    }
  }
}
