import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';

class LocalDbService {
  Database? _db;

  Future<Database> get database async {
    if (_db != null) return _db!;
    final dbPath = await getDatabasesPath();
    _db = await openDatabase(
      join(dbPath, 'carebeacon_offline.db'),
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE offline_telemetry (
            client_record_id TEXT PRIMARY KEY,
            recorded_at TEXT NOT NULL,
            heart_rate_bpm REAL,
            spo2_percent REAL,
            systolic_bp INTEGER,
            diastolic_bp INTEGER,
            step_count INTEGER,
            stress_score REAL,
            sleep_duration_hrs REAL,
            ecg_rhythm_flag TEXT,
            device_source TEXT NOT NULL,
            watch_brand TEXT,
            battery_percent INTEGER,
            is_demo_data INTEGER NOT NULL DEFAULT 0,
            synced INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
          )
        ''');
      },
    );
    return _db!;
  }

  Future<void> cacheTelemetryRecord(Map<String, dynamic> record, {bool synced = false}) async {
    final db = await database;
    await db.insert(
      'offline_telemetry',
      {
        'client_record_id': record['client_record_id'],
        'recorded_at': record['recorded_at'],
        'heart_rate_bpm': record['heart_rate_bpm'],
        'spo2_percent': record['spo2_percent'],
        'systolic_bp': record['systolic_bp'],
        'diastolic_bp': record['diastolic_bp'],
        'step_count': record['step_count'],
        'stress_score': record['stress_score'],
        'sleep_duration_hrs': record['sleep_duration_hrs'],
        'ecg_rhythm_flag': record['ecg_rhythm_flag'],
        'device_source': record['device_source'] ?? 'health_connect',
        'watch_brand': record['watch_brand'],
        'battery_percent': record['battery_percent'],
        'is_demo_data': (record['is_demo_data'] == true) ? 1 : 0,
        'synced': synced ? 1 : 0,
        'created_at': DateTime.now().toUtc().toIso8601String(),
      },
      conflictAlgorithm: ConflictAlgorithm.ignore,
    );
    await pruneOlderThanSevenDays();
  }

  Future<List<Map<String, dynamic>>> getPendingSyncRecords() async {
    final db = await database;
    final rows = await db.query('offline_telemetry', where: 'synced = 0', orderBy: 'recorded_at ASC');
    return rows.map((r) {
      return {
        'client_record_id': r['client_record_id'],
        'recorded_at': r['recorded_at'],
        'heart_rate_bpm': r['heart_rate_bpm'],
        'spo2_percent': r['spo2_percent'],
        'systolic_bp': r['systolic_bp'],
        'diastolic_bp': r['diastolic_bp'],
        'step_count': r['step_count'],
        'stress_score': r['stress_score'],
        'sleep_duration_hrs': r['sleep_duration_hrs'],
        'ecg_rhythm_flag': r['ecg_rhythm_flag'],
        'device_source': r['device_source'],
        'watch_brand': r['watch_brand'],
        'battery_percent': r['battery_percent'],
        'is_demo_data': r['is_demo_data'] == 1,
      };
    }).toList();
  }

  Future<int> getPendingCount() async {
    final db = await database;
    final res = await db.rawQuery('SELECT COUNT(*) as c FROM offline_telemetry WHERE synced = 0');
    return Sqflite.firstIntValue(res) ?? 0;
  }

  Future<void> markSynced(List<String> clientIds) async {
    if (clientIds.isEmpty) return;
    final db = await database;
    final placeholders = List.filled(clientIds.length, '?').join(',');
    await db.rawUpdate('UPDATE offline_telemetry SET synced = 1 WHERE client_record_id IN ($placeholders)', clientIds);
  }

  /// Retains at least 7 days of synced telemetry locally while preserving any unsynced records.
  Future<void> pruneOlderThanSevenDays() async {
    final db = await database;
    final cutoff = DateTime.now().toUtc().subtract(const Duration(days: 7)).toIso8601String();
    await db.delete('offline_telemetry', where: 'synced = 1 AND recorded_at < ?', whereArgs: [cutoff]);
  }
}
