"""Alarm report from an RMS-per-zone table (CSV or DataFrame).

Input: a timestamp index and one column per zone, in mm/s RMS (synthetic here).
Output: per zone, minutes at alert and alarm level, first crossings and peak.
Thresholds come from rms_alarms (illustrative, not from any real machine).
"""
from __future__ import annotations

import io

import pandas as pd

from rms_alarms import ALARM_MM_S, ALERT_MM_S, classify, first_crossings, synthetic_rms


def load_rms_csv(source) -> pd.DataFrame:
    """Read a CSV whose first column is the timestamp; the rest are zones."""
    df = pd.read_csv(source, index_col=0, parse_dates=True)
    if df.empty or not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("expected a timestamp in the first column and at least one row")
    return df.sort_index()


def build_report(df: pd.DataFrame, window: str = "10min") -> pd.DataFrame:
    level = classify(df, window)
    step = df.index.to_series().diff().median()
    minutes = step / pd.Timedelta(minutes=1)
    crossings = first_crossings(level)
    rows = []
    for z in df.columns:
        rows.append(
            {
                "zone": z,
                "peak_mm_s": round(float(df[z].max()), 2),
                "alert_minutes": int((level[z] >= 1).sum() * minutes),
                "alarm_minutes": int((level[z] >= 2).sum() * minutes),
                "first_alert": crossings[z]["alert"],
                "first_alarm": crossings[z]["alarm"],
            }
        )
    return pd.DataFrame(rows).set_index("zone")


def to_markdown(report: pd.DataFrame) -> str:
    lines = [
        f"Thresholds: alert {ALERT_MM_S} mm/s, alarm {ALARM_MM_S} mm/s RMS (illustrative)",
        "",
        "| zone | peak mm/s | alert min | alarm min | first alert | first alarm |",
        "|---|---|---|---|---|---|",
    ]
    for z, r in report.iterrows():
        lines.append(
            f"| {z} | {r.peak_mm_s} | {r.alert_minutes} | {r.alarm_minutes} | "
            f"{'-' if pd.isna(r.first_alert) else r.first_alert} | {'-' if pd.isna(r.first_alarm) else r.first_alarm} |"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    buf = io.StringIO()
    synthetic_rms().to_csv(buf)
    buf.seek(0)
    print(to_markdown(build_report(load_rms_csv(buf))))
