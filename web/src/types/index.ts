export type UserRole = "PRIMARY" | "CAREGIVER" | "ADMIN";

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  account_status: string;
  non_mda_disclaimer_ack: boolean;
  ai_disclaimer_ack: boolean;
  created_at: string;
}

export interface CaregiverLink {
  id: string;
  primary_user_id: string;
  primary_user_name?: string;
  caregiver_id?: string;
  caregiver_name?: string;
  caregiver_email?: string;
  pairing_code: string;
  expires_at: string;
  permission: string;
  is_active: boolean;
  created_at: string;
}

export interface MetricLatest {
  value: number | null;
  previous: number | null;
  recorded_at: string | null;
  is_demo_data: boolean;
}

export interface LatestMetricsResponse {
  user_id: string;
  heart_rate: MetricLatest;
  spo2: MetricLatest;
  blood_pressure: {
    systolic: number | null;
    diastolic: number | null;
    previous_systolic: number | null;
    previous_diastolic: number | null;
    recorded_at: string | null;
    source: string | null;
  };
  steps: MetricLatest;
  stress: MetricLatest;
  sleep: MetricLatest;
  ecg: { flag: string; recorded_at: string } | null;
}

export interface TelemetryRecord {
  id: string;
  recorded_at: string;
  heart_rate_bpm: number | null;
  spo2_percent: number | null;
  systolic_bp: number | null;
  diastolic_bp: number | null;
  step_count: number | null;
  stress_score: number | null;
  sleep_duration_hrs: number | null;
  ecg_rhythm_flag: string | null;
  device_source: string;
  watch_brand: string | null;
  is_demo_data: boolean;
}

export interface BaselineItem {
  metric: string;
  rolling_window_days: number;
  mean: number | null;
  median: number | null;
  std_dev: number | null;
  sample_count: number;
  distinct_days: number;
  status: string;
  last_recalibrated_at: string | null;
}

export interface RiskAssessment {
  id: string;
  user_id: string;
  risk_level: "LOW_FIT" | "MODERATE_UNFIT" | "HIGH_EMERGENCY";
  triggering_metrics: string[];
  anomaly_duration_hrs: number;
  daily_alert_count: number;
  spo2_critical_flag: boolean;
  ml_anomaly_score: number | null;
  explanation_text: string;
  evaluated_at: string;
}

export interface AlertItem {
  id: string;
  user_id: string;
  alert_type: "RISK" | "STALE_DATA" | "RED_FLAG";
  risk_severity: "LOW" | "MODERATE" | "HIGH" | "URGENT";
  message: string;
  status: string;
  response_type: "PENDING" | "SEEKING_HELP" | "IGNORE";
  responded_by_actor_id: string | null;
  responded_at: string | null;
  consecutive_ignore_count: number;
  escalation_required: boolean;
  created_at: string;
}

export interface SyncStatus {
  last_sync_at: string | null;
  hours_since_last_sync: number | null;
  is_stale: boolean;
  connection_status: string;
  total_records: number;
  demo_records: number;
}

export interface ReportItem {
  id: string;
  user_id: string;
  date_range_start: string;
  date_range_end: string;
  includes_non_mda_header: boolean;
  created_at: string;
}

export interface SystemHealth {
  service: string;
  status: string;
  uptime_seconds: number;
  database_status: string;
  pgvector_status: string;
  vector_document_count: number;
  phi_exposed: boolean;
}

export interface AuditLogItem {
  id: string;
  actor_id: string | null;
  event_type: string;
  timestamp: string;
  metadata: Record<string, unknown>;
  contains_phi: boolean;
}
