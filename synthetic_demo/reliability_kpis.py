"""MTBF, MTTR and availability from labeled failure/repair events.

Input: a table with one row per outage: `failure` and `repair` timestamps
(equipment down from failure until repair is finished) and an observation
window. All data here is synthetic and illustrative; no plant data is used.

Definitions (state them in any report that uses these numbers):
  MTTR         = mean of (repair - failure) over completed outages
  MTBF         = uptime in the window / number of failures
  availability = uptime / window length
Outages still open at the window end count as downtime up to that end, count
as a failure for MTBF, and are excluded from MTTR (not repaired yet).
"""
from __future__ import annotations

import pandas as pd


def kpis(events: pd.DataFrame, start, end) -> dict:
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end <= start:
        raise ValueError("end must be after start")
    ev = events.copy()
    ev["failure"] = pd.to_datetime(ev["failure"])
    ev["repair"] = pd.to_datetime(ev["repair"])
    if (ev["repair"] < ev["failure"]).any():
        raise ValueError("repair before failure")
    ev = ev[(ev["failure"] < end) & (ev["repair"].isna() | (ev["repair"] > start))]
    down_start = ev["failure"].clip(lower=start)
    down_end = ev["repair"].fillna(end).clip(upper=end)
    downtime = (down_end - down_start).sum()
    window = end - start
    uptime = window - downtime
    n = len(ev)
    done = ev[ev["repair"].notna() & (ev["repair"] <= end)]
    h = lambda td: round(td / pd.Timedelta(hours=1), 2)  # noqa: E731
    return {
        "failures": n,
        "window_h": h(window),
        "downtime_h": h(downtime),
        "availability_pct": round(100 * uptime / window, 2),
        "mtbf_h": h(uptime / n) if n else None,
        "mttr_h": h((done["repair"] - done["failure"]).mean()) if len(done) else None,
    }


def synthetic_events() -> pd.DataFrame:
    """Three labeled outages on a 30-day synthetic window (2026-01-01..31)."""
    return pd.DataFrame(
        {
            "failure": ["2026-01-05 08:00", "2026-01-14 22:30", "2026-01-26 03:00"],
            "repair": ["2026-01-05 14:00", "2026-01-15 06:30", "2026-01-26 05:00"],
        }
    )


def to_markdown(k: dict) -> str:
    cells = {key: ("-" if v is None else v) for key, v in k.items()}
    return (
        "| failures | window h | downtime h | availability % | MTBF h | MTTR h |\n"
        "|---|---|---|---|---|---|\n"
        f"| {cells['failures']} | {cells['window_h']} | {cells['downtime_h']} | "
        f"{cells['availability_pct']} | {cells['mtbf_h']} | {cells['mttr_h']} |"
    )


if __name__ == "__main__":
    print(to_markdown(kpis(synthetic_events(), "2026-01-01", "2026-01-31")))
