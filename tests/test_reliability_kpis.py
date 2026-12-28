import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "synthetic_demo"))
from reliability_kpis import kpis, synthetic_events  # noqa: E402


def test_hand_computed_example():
    # 720 h window; outages of 6 h, 8 h, 2 h -> 16 h down, 704 h up.
    k = kpis(synthetic_events(), "2026-01-01", "2026-01-31")
    assert k["failures"] == 3
    assert k["downtime_h"] == 16.0
    assert k["mttr_h"] == pytest.approx(5.33, abs=0.01)
    assert k["mtbf_h"] == pytest.approx(704 / 3, abs=0.01)
    assert k["availability_pct"] == pytest.approx(100 * 704 / 720, abs=0.01)


def test_no_failures():
    k = kpis(pd.DataFrame({"failure": [], "repair": []}), "2026-01-01", "2026-01-02")
    assert k["availability_pct"] == 100.0 and k["mtbf_h"] is None and k["mttr_h"] is None


def test_open_outage_counts_as_downtime_not_mttr():
    ev = pd.DataFrame({"failure": ["2026-01-01 12:00"], "repair": [None]})
    k = kpis(ev, "2026-01-01", "2026-01-02")
    assert k["downtime_h"] == 12.0 and k["mttr_h"] is None and k["failures"] == 1


def test_outage_clipped_to_window():
    ev = pd.DataFrame({"failure": ["2025-12-31 20:00"], "repair": ["2026-01-01 04:00"]})
    assert kpis(ev, "2026-01-01", "2026-01-02")["downtime_h"] == 4.0


def test_rejects_repair_before_failure():
    ev = pd.DataFrame({"failure": ["2026-01-02"], "repair": ["2026-01-01"]})
    with pytest.raises(ValueError):
        kpis(ev, "2026-01-01", "2026-01-05")
