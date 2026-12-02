import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "synthetic_demo"))
from alarm_report import build_report, load_rms_csv, to_markdown  # noqa: E402
from rms_alarms import synthetic_rms  # noqa: E402


def _roundtrip(df):
    buf = io.StringIO()
    df.to_csv(buf)
    buf.seek(0)
    return load_rms_csv(buf)


def test_only_fault_zone_has_alarm_minutes():
    rep = build_report(_roundtrip(synthetic_rms(fault_zone="C")))
    assert rep.loc["C", "alarm_minutes"] > 0
    assert rep.loc["C", "alert_minutes"] >= rep.loc["C", "alarm_minutes"]
    assert (rep.drop("C")["alarm_minutes"] == 0).all()
    assert rep.loc["C", "first_alert"] < rep.loc["C", "first_alarm"]


def test_markdown_lists_every_zone():
    md = to_markdown(build_report(synthetic_rms(days=3)))
    for z in "ABCD":
        assert f"| {z} |" in md


def test_empty_csv_rejected():
    with pytest.raises(Exception):
        load_rms_csv(io.StringIO("timestamp,A\n"))


def test_markdown_dash_when_no_crossing():
    md = to_markdown(build_report(synthetic_rms(days=3)))
    assert "NaT" not in md
