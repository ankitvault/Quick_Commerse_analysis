"""Tests for SQL Server reconciliation, EDA outputs, and business KPI definitions."""

from __future__ import annotations

import pandas as pd

from python.config import DATA_EXPORTS_DIR, REPORTS_EDA_DIR
from python.validate_data import reconcile_csv_vs_sql


def test_python_vs_sql_reconciliation() -> None:
    """Verify exact numeric parity between processed CSVs and SQL Server views."""
    results = reconcile_csv_vs_sql()
    failures = [r for r in results if r["status"] != "PASS"]
    assert not failures, f"SQL reconciliation mismatches: {failures}"


def test_eda_charts_and_exports_exist() -> None:
    """Verify at least 12 EDA PNG charts and SQL feature exports were generated."""
    charts = list(REPORTS_EDA_DIR.glob("*.png"))
    assert len(charts) >= 12, f"Expected >= 12 charts, found {len(charts)}"

    kpi_path = DATA_EXPORTS_DIR / "sql_kpi_summary.csv"
    assert kpi_path.exists()
    kpis = pd.read_csv(kpi_path).set_index("metric_name")["metric_value"]

    assert round(float(kpis["Total Revenue"]), 2) == 6310964.95
    assert round(float(kpis["Total Profit"]), 2) == 1278511.95
    assert int(kpis["Delivered Orders"]) == 45243
    assert int(kpis["Cancelled Orders"]) == 4757
