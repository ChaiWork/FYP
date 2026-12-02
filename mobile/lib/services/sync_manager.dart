import 'dart:async';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart';
import 'api_service.dart';
import 'local_db_service.dart';

class SyncManager extends ChangeNotifier {
  final ApiService api;
  final LocalDbService localDb;
  StreamSubscription<List<ConnectivityResult>>? _sub;
  Timer? _retryTimer;

  bool isOnline = true;
  bool isSyncing = false;
  int pendingQueueCount = 0;
  DateTime? lastSyncAt;
  String? lastSyncError;

  SyncManager({required this.api, required this.localDb});

  Future<void> initialize() async {
    pendingQueueCount = await localDb.getPendingCount();
    final initial = await Connectivity().checkConnectivity();
    isOnline = !initial.contains(ConnectivityResult.none);

    _sub = Connectivity().onConnectivityChanged.listen((results) {
      final nowOnline = !results.contains(ConnectivityResult.none);
      if (nowOnline && !isOnline) {
        // Automatically synchronize within ~5-15s (well within 30s requirement)
        _retryTimer?.cancel();
        _retryTimer = Timer(const Duration(seconds: 3), () => flushPendingQueue());
      }
      isOnline = nowOnline;
      notifyListeners();
    });
    notifyListeners();
  }

  Future<void> queueAndSync(List<Map<String, dynamic>> records) async {
    for (final rec in records) {
      await localDb.cacheTelemetryRecord(rec, synced: false);
    }
    pendingQueueCount = await localDb.getPendingCount();
    notifyListeners();
    await flushPendingQueue();
  }

  Future<bool> flushPendingQueue() async {
    if (isSyncing) return false;
    final pending = await localDb.getPendingSyncRecords();
    pendingQueueCount = pending.length;
    if (pending.isEmpty) {
      notifyListeners();
      return true;
    }

    isSyncing = true;
    lastSyncError = null;
    notifyListeners();

    try {
      await api.request('POST', '/api/v1/telemetry/sync', body: {'records': pending});
      await localDb.markSynced(pending.map((e) => e['client_record_id'] as String).toList());
      pendingQueueCount = await localDb.getPendingCount();
      lastSyncAt = DateTime.now();
      return true;
    } catch (e) {
      lastSyncError = e.toString();
      return false;
    } finally {
      isSyncing = false;
      notifyListeners();
    }
  }

  @override
  void dispose() {
    _sub?.cancel();
    _retryTimer?.cancel();
    super.dispose();
  }
}
