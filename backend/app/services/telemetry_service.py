from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import httpx
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import HealthMeasurement
from app.schemas import TelemetryRecordIn


def normalize_watch_brand(raw_brand: Optional[str], device_source: str) -> str:
    if not raw_brand:
        if "google_fit" in device_source.lower():
            return "Google Fit"
        if "manual" in device_source.lower():
            return "Home BP Cuff"
        return "Health Connect Device"
    cleaned = raw_brand.strip().lower()
    if "apple" in cleaned:
        return "Apple Watch"
    if "huawei" in cleaned:
        return "Huawei Watch"
    if "garmin" in cleaned:
        return "Garmin"
    if "samsung" in cleaned or "galaxy" in cleaned:
        return "Samsung Galaxy Watch"
    if "xiaomi" in cleaned or "amazfit" in cleaned:
        return "Xiaomi / Amazfit"
    if "fitbit" in cleaned or "google" in cleaned:
        return "Google / Fitbit"
    return raw_brand.strip()[:64]


def filter_telemetry_artifacts(records: List[TelemetryRecordIn]) -> Tuple[List[Dict], int]:
    """
    Uses Pandas and NumPy to filter motion artifacts, low-battery dropouts (<10%),
    and physiologically impossible sensor spikes across heterogeneous watch brands.
    Returns (cleaned_dicts, filtered_count).
    """
    if not records:
        return [], 0

    rows = [r.model_dump() for r in records]
    df = pd.DataFrame(rows)

    low_battery = df["battery_percent"].notna() & (df["battery_percent"] < 10)

    # Filter physiologically implausible wearable sensor spikes
    bad_hr = df["heart_rate_bpm"].notna() & ((df["heart_rate_bpm"] < 30) | (df["heart_rate_bpm"] > 230))
    bad_spo2 = df["spo2_percent"].notna() & ((df["spo2_percent"] < 50) | (df["spo2_percent"] > 100))
    bad_sleep = df["sleep_duration_hrs"].notna() & ((df["sleep_duration_hrs"] < 0) | (df["sleep_duration_hrs"] > 20))

    # Detect sudden single-point HR motion-artifact spikes (> 45 bpm jump in < 5 min) if sorted
    df = df.sort_values("recorded_at").reset_index(drop=True)
    hr_vals = df["heart_rate_bpm"].to_numpy(dtype=float)
    motion_spike = np.zeros(len(df), dtype=bool)
    if len(df) >= 3:
        ts_sec = pd.to_datetime(df["recorded_at"], utc=True).astype("int64").to_numpy() / 1e9
        for i in range(1, len(df) - 1):
            if not (np.isnan(hr_vals[i - 1]) or np.isnan(hr_vals[i]) or np.isnan(hr_vals[i + 1])):
                dt1 = abs(ts_sec[i] - ts_sec[i - 1])
                dt2 = abs(ts_sec[i + 1] - ts_sec[i])
                if dt1 <= 300 and dt2 <= 300:
                    if abs(hr_vals[i] - hr_vals[i - 1]) > 45 and abs(hr_vals[i] - hr_vals[i + 1]) > 45:
                        motion_spike[i] = True

    artifact_mask = low_battery | bad_hr | bad_spo2 | bad_sleep | pd.Series(motion_spike)
    filtered_count = int(artifact_mask.sum())

    cleaned: List[Dict] = []
    for idx, row in df.iterrows():
        item = row.to_dict()
        is_artifact = bool(artifact_mask.iloc[idx])
        item["is_artifact_filtered"] = is_artifact
        item["watch_brand"] = normalize_watch_brand(item.get("watch_brand"), item.get("device_source", "health_connect"))
        # Null out corrupted readings when marked as artifact so they never skew baselines
        if is_artifact:
            if low_battery.iloc[idx]:
                item["heart_rate_bpm"] = None
                item["spo2_percent"] = None
            if bad_hr.iloc[idx] or motion_spike[idx]:
                item["heart_rate_bpm"] = None
            if bad_spo2.iloc[idx]:
                item["spo2_percent"] = None
            if bad_sleep.iloc[idx]:
                item["sleep_duration_hrs"] = None
        cleaned.append(item)

    return cleaned, filtered_count


def upsert_telemetry_batch(db: Session, user_id: str, records: List[TelemetryRecordIn]) -> Dict:
    cleaned, filtered_count = filter_telemetry_artifacts(records)
    inserted = 0
    skipped_duplicates = 0

    for item in cleaned:
        existing = (
            db.query(HealthMeasurement)
            .filter(
                HealthMeasurement.user_id == user_id,
                HealthMeasurement.client_record_id == item["client_record_id"],
            )
            .first()
        )
        if existing:
            skipped_duplicates += 1
            continue

        rec_at = item["recorded_at"]
        if rec_at.tzinfo is None:
            rec_at = rec_at.replace(tzinfo=timezone.utc)

        row = HealthMeasurement(
            user_id=user_id,
            client_record_id=item["client_record_id"],
            recorded_at=rec_at,
            heart_rate_bpm=item.get("heart_rate_bpm"),
            spo2_percent=item.get("spo2_percent"),
            systolic_bp=item.get("systolic_bp"),
            diastolic_bp=item.get("diastolic_bp"),
            step_count=item.get("step_count"),
            stress_score=item.get("stress_score"),
            sleep_duration_hrs=item.get("sleep_duration_hrs"),
            ecg_rhythm_flag=item.get("ecg_rhythm_flag"),
            device_source=item.get("device_source", "health_connect"),
            watch_brand=item.get("watch_brand"),
            battery_percent=item.get("battery_percent"),
            is_artifact_filtered=item.get("is_artifact_filtered", False),
            is_demo_data=item.get("is_demo_data", False),
        )
        db.add(row)
        inserted += 1

    db.commit()
    return {
        "inserted": inserted,
        "skipped_duplicates": skipped_duplicates,
        "artifacts_filtered": filtered_count,
    }


async def sync_from_google_fit_api(db: Session, user_id: str, access_token: str, days: int = 7) -> Dict:
    """
    Fetches wearable telemetry from Google Fit REST API (dataset:aggregate)
    using the user's OAuth2 access token and normalizes into HealthMeasurement.
    """
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    payload = {
        "aggregateBy": [
            {"dataTypeName": "com.google.heart_rate.bpm"},
            {"dataTypeName": "com.google.step_count.delta"},
            {"dataTypeName": "com.google.oxygen_saturation"},
            {"dataTypeName": "com.google.sleep.segment"},
        ],
        "bucketByTime": {"durationMillis": 86400000},
        "startTimeMillis": int(start.timestamp() * 1000),
        "endTimeMillis": int(now.timestamp() * 1000),
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            "https://www.googleapis.com/fitness/v1/users/me/dataset:aggregate",
            headers={"Authorization": f"Bearer {access_token}"},
            json=payload,
        )
        if resp.status_code != 200:
            raise ValueError(f"Google Fit API returned {resp.status_code}: {resp.text[:200]}")
        data = resp.json()

    records: List[TelemetryRecordIn] = []
    for bucket in data.get("bucket", []):
        start_ms = int(bucket.get("startTimeMillis", 0))
        rec_dt = datetime.fromtimestamp(start_ms / 1000.0, tz=timezone.utc)
        hr = None
        steps = None
        spo2 = None
        sleep_hrs = None

        for ds in bucket.get("dataset", []):
            ds_id = ds.get("dataSourceId", "")
            for pt in ds.get("point", []):
                vals = pt.get("value", [])
                if not vals:
                    continue
                if "heart_rate" in ds_id:
                    hr = vals[0].get("fpVal")
                elif "step_count" in ds_id:
                    steps = int(vals[0].get("intVal", 0))
                elif "oxygen_saturation" in ds_id:
                    spo2 = vals[0].get("fpVal")
                elif "sleep" in ds_id:
                    st = int(pt.get("startTimeNanos", 0))
                    en = int(pt.get("endTimeNanos", 0))
                    if en > st:
                        sleep_hrs = round((en - st) / 3.6e12, 2)

        if any(v is not None for v in (hr, steps, spo2, sleep_hrs)):
            records.append(
                TelemetryRecordIn(
                    client_record_id=f"gfit_{user_id}_{start_ms}",
                    recorded_at=rec_dt,
                    heart_rate_bpm=hr,
                    spo2_percent=spo2,
                    step_count=steps,
                    sleep_duration_hrs=sleep_hrs,
                    device_source="google_fit",
                    watch_brand="Google Fit",
                    is_demo_data=False,
                )
            )

    return upsert_telemetry_batch(db, user_id, records)


def get_sync_status(db: Session, user_id: str) -> Dict:
    settings = get_settings()
    latest = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.user_id == user_id)
        .order_by(HealthMeasurement.recorded_at.desc())
        .first()
    )
    total = db.query(HealthMeasurement).filter(HealthMeasurement.user_id == user_id).count()
    demo_count = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.user_id == user_id, HealthMeasurement.is_demo_data.is_(True))
        .count()
    )

    if not latest:
        return {
            "last_sync_at": None,
            "hours_since_last_sync": None,
            "is_stale": True,
            "connection_status": "Disconnected / No Data",
            "total_records": 0,
            "demo_records": 0,
        }

    rec_at = latest.recorded_at
    if rec_at.tzinfo is None:
        rec_at = rec_at.replace(tzinfo=timezone.utc)
    hours_since = round((datetime.now(timezone.utc) - rec_at).total_seconds() / 3600.0, 2)
    is_stale = hours_since >= settings.STALE_DATA_THRESHOLD_HOURS
    return {
        "last_sync_at": rec_at,
        "hours_since_last_sync": hours_since,
        "is_stale": is_stale,
        "connection_status": "Stale Data Warning" if is_stale else "Connected & Synced",
        "total_records": total,
        "demo_records": demo_count,
    }
