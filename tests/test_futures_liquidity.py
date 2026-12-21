"""Tests for metrics.futures_liquidity; FUTURES_LIQUIDITY_ARCHIVE also runs the real archive."""
from __future__ import annotations

import math
import os
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from harmonise.zones import resolve_zone
from metrics.futures_liquidity import (
    COLUMNS,
    EEX_AREAS,
    FUTURES_AREA_OF,
    LOTS_COLUMNS,
    PEAK_COLUMNS,
    build,
    delivery_hours,
    main,
)

SEP = ["2026-09-01", "2026-09-02", "2026-09-03", "2026-09-04"]
OCT = ["2026-10-01"]
_COLS = ["source", "trade_date", "bidding_zone", "zone_kind", "product", "maturity_type",
         "delivery_label", "volume_mwh", "open_interest_mwh", "volume_lots", "open_interest_lots",
         "source_timestamp", "retrieved_at_utc"]
_MATURITY = {"Cal-2027": "Year", "Cal-2036": "Year", "Q1-2027": "Quarter", "Dec-2026": "Month"}
OK_RUN = ("EEX", "2026-09-01T20:00:00+00:00", "ok")


def row(date, area, volume, label="Cal-2027", product="Base", oi=1000.0, source="EEX"):
    kind = "system" if area == "NORDIC" else "zonal"
    return dict(zip(_COLS, (source, date, area, kind, product, _MATURITY[label], label, volume, oi,
                            None, None, "", "")))


def eu_row(date, area, lots, stamp="16:00", label="Cal-2027", stamp_date=None, retrieved=""):
    """A Euronext reading in lots, stamped on the exchange clock."""
    kind = "system" if area == "NORDIC" else "epad"
    return dict(zip(_COLS, ("EURONEXT", date, area, kind, "Base", _MATURITY[label], label, None, None,
                            lots, 50.0, f"{stamp_date or date}T{stamp}", retrieved)))


def write_snapshot(raw: Path, name: str, rows: list[dict]) -> None:
    (raw / "2026").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=_COLS).to_csv(raw / "2026" / f"{name}_euronext.csv", index=False)


def base_rows(dates=SEP + OCT, volume=1000.0, areas=EEX_AREAS, **kw) -> list[dict]:
    """Every EEX area lists Cal-2027 Base on every date with ``volume``."""
    return [row(d, a, volume, **kw) for d in dates for a in areas]


def make_archive(tmp: Path, rows: list[dict], runs=(OK_RUN,)) -> Path:
    db = tmp / "power_futures.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute(f"CREATE TABLE observations ({', '.join(_COLS)})")
        conn.executemany(f"INSERT INTO observations VALUES ({', '.join('?' * len(_COLS))})",
                         [tuple(r[c] for c in _COLS) for r in rows])
        conn.execute("CREATE TABLE runs (source, started_at_utc, status, units_failed)")
        conn.executemany("INSERT INTO runs VALUES (?, ?, ?, 0)", list(runs))
    return db


def replace(rows, area, volumes: dict[str, float | None]) -> list[dict]:
    """Set ``area``'s Cal-2027 Base volume per date; a date mapped to ``"drop"`` loses its row."""
    out = []
    for r in rows:
        if r["bidding_zone"] == area and r["trade_date"] in volumes:
            if volumes[r["trade_date"]] == "drop":
                continue
            r = {**r, "volume_mwh": volumes[r["trade_date"]]}
        out.append(r)
    return out


def pick(table, area, period, view="all_listed", maturity="Year") -> pd.Series:
    hit = table[(table.futures_area == area) & (table.period == period)
                & (table.view == view) & (table.maturity_type == maturity)]
    assert len(hit) == 1, hit
    return hit.iloc[0]


def test_null_and_zero_volumes_are_counted_apart(tmp_path):
    rows = replace(base_rows(), "SE3", {SEP[0]: None, SEP[1]: 0.0, SEP[2]: 100.0, SEP[3]: None})
    se3 = pick(build(make_archive(tmp_path, rows))["main"], "SE3", "2026-09")
    assert se3.trade_dates == 4            # null and zero days are still trade dates
    assert se3.days_traded == 1            # a zero is not a trade
    assert se3.volume_null_rows == 2
    assert se3.volume_zero_rows == 1
    assert se3.total_mwh == 100.0          # null counts as no recorded trade
    assert se3.avg_daily_mwh_all_days == 25.0
    assert se3.avg_daily_mwh_traded_days == 100.0
    assert se3.share_days_traded == 0.25


def test_a_period_with_no_trade_has_no_traded_days_average(tmp_path):
    rows = replace(base_rows(), "PL", {d: None for d in SEP})
    pl = pick(build(make_archive(tmp_path, rows))["main"], "PL", "2026-09")
    assert pl.total_mwh == 0.0 and pl.avg_daily_mwh_all_days == 0.0
    assert math.isnan(pl.avg_daily_mwh_traded_days)
    assert pl.volume_null_rows == 4


def test_ratio_uses_only_trade_dates_both_markets_have(tmp_path):
    rows = base_rows() + [row("2026-09-07", "DE", 50_000.0)]       # SE3 has no row that day
    rows = replace(rows, "SE3", {SEP[0]: 100.0, SEP[1]: 100.0, SEP[2]: 100.0, SEP[3]: 100.0})
    res = build(make_archive(tmp_path, rows))
    de = pick(res["main"], "DE", "2026-09")
    assert de.total_mwh == 54_000.0                  # the extra day is in DE's own total
    assert de.ratio_to_se3_zonal == 4_000.0 / 400.0  # but not in the comparison with SE3
    assert de.ratio_to_nordic_system == 1.0
    se3 = res["coverage"].set_index("zone").loc["SE3"]
    assert se3.missing_dates == 1 and se3.missing_date_list == "2026-09-07"


def test_ratio_is_empty_when_se3_did_not_trade(tmp_path):
    rows = replace(base_rows(), "SE3", {OCT[0]: None})
    de = pick(build(make_archive(tmp_path, rows))["main"], "DE", "2026-10")
    assert math.isnan(de.ratio_to_se3_zonal)
    assert de.ratio_to_nordic_system == 1.0


def test_partial_run_without_recollection_is_flagged(tmp_path):
    runs = [OK_RUN, ("EEX", "2026-10-01T20:00:00+00:00", "partial")]
    cov = build(make_archive(tmp_path, base_rows(), runs))["coverage"].set_index("zone")
    assert cov.loc["SE3", "uncovered_problem_runs"].endswith("partial")
    assert cov.loc["SE3", "run_log_from"] == "2026-09-01"


def test_partial_run_recollected_later_is_not_flagged(tmp_path):
    runs = [OK_RUN, ("EEX", "2026-10-01T20:00:00+00:00", "partial"),
            ("EEX", "2026-10-02T20:00:00+00:00", "ok")]
    cov = build(make_archive(tmp_path, base_rows(), runs))["coverage"].set_index("zone")
    assert pd.isna(cov.loc["SE3", "uncovered_problem_runs"]) or cov.loc["SE3", "uncovered_problem_runs"] == ""


def test_zone_mapping():
    assert FUTURES_AREA_OF["DE-LU"] == "DE"
    assert resolve_zone("DE") == "DE-LU"          # same as the zones.csv alias
    italy = [z for z in FUTURES_AREA_OF if z.startswith("IT-")]
    assert len(italy) == 7 and {FUTURES_AREA_OF[z] for z in italy} == {"IT"}
    assert len(FUTURES_AREA_OF) == 13
    assert all(resolve_zone(z) == z for z in FUTURES_AREA_OF)


def test_italy_once_in_tables_and_mapped_in_coverage(tmp_path):
    res = build(make_archive(tmp_path, base_rows()))
    assert set(res["main"].futures_area) == set(EEX_AREAS)
    assert len(res["main"][(res["main"].futures_area == "IT") & (res["main"].period == "window")
                           & (res["main"].view == "all_listed")]) == 1
    cov = res["coverage"].set_index("zone")
    assert len(cov) == 14 and cov.loc["NORDIC", "role"] == "reference"
    assert cov.loc["DE-LU", "futures_area"] == "DE"
    assert (cov.loc[[z for z in cov.index if z.startswith("IT-")], "futures_area"] == "IT").all()


def test_market_without_futures_in_source_is_listed(tmp_path):
    cov = build(make_archive(tmp_path, base_rows()))["coverage"].set_index("zone")
    assert not cov.loc["LT", "has_futures_in_source"]
    assert cov.loc["LT", "trade_dates"] == 0


def test_common_view_keeps_only_periods_every_area_lists(tmp_path):
    rows = base_rows() + [row(d, "DE", 7_000.0, label="Cal-2036") for d in SEP]
    main = build(make_archive(tmp_path, rows))["main"]
    assert pick(main, "DE", "2026-09").total_mwh == 4 * 8_000.0
    common = pick(main, "DE", "2026-09", view="common_periods")
    assert common.total_mwh == 4 * 1_000.0 and common.contracts_listed == 1


def test_peak_goes_to_its_own_table_without_ratios(tmp_path):
    rows = base_rows() + [row(d, "NL", 10.0, product="Peak") for d in SEP]
    res = build(make_archive(tmp_path, rows))
    assert set(res["main"]["product"]) == {"Base"}
    assert set(res["peak"]["product"]) == {"Peak"}
    assert list(res["peak"].columns) == PEAK_COLUMNS
    assert not any(c.startswith("ratio_") for c in res["peak"].columns)
    assert list(res["main"].columns) == COLUMNS


def test_open_interest_average_and_last_day(tmp_path):
    rows = base_rows(dates=SEP)
    for r, oi in zip([r for r in rows if r["bidding_zone"] == "NL"], (100.0, 200.0, 300.0, None)):
        r["open_interest_mwh"] = oi
    nl = pick(build(make_archive(tmp_path, rows))["main"], "NL", "2026-09")
    assert nl.avg_open_interest_mwh == 200.0      # unknown days are left out, not taken as zero
    assert math.isnan(nl.last_open_interest_mwh)  # the last trade date's value, even if unknown
    assert nl.oi_null_rows == 1


def lots_row(table, area, period, maturity="Year") -> pd.Series:
    hit = table[(table.futures_area == area) & (table.period == period) & (table.maturity_type == maturity)]
    assert len(hit) == 1, hit
    return hit.iloc[0]


def test_euronext_reading_before_cutoff_is_dropped(tmp_path):
    rows = base_rows() + [eu_row(SEP[0], "LT", 7.0, stamp="14:30"), eu_row(SEP[1], "LT", 3.0)]
    lt = lots_row(build(make_archive(tmp_path, rows))["lots"], "LT", "2026-09")
    assert lt.trade_dates == 1 and lt.total_lots == 3.0


def test_euronext_keeps_latest_final_reading_from_archive_and_snapshots(tmp_path):
    rows = base_rows() + [eu_row(SEP[0], "SE3", 2.0, stamp="15:10")]
    raw = tmp_path / "raw"
    write_snapshot(raw, "2026-09-01_160000", [eu_row(SEP[0], "SE3", 5.0, stamp="15:58")])
    write_snapshot(raw, "2026-09-02_040000", [eu_row(SEP[0], "SE3", 6.0, stamp="16:10"),
                                              eu_row(SEP[1], "SE3", 4.0, stamp="10:00")])
    res = build(make_archive(tmp_path, rows), raw)
    se3 = lots_row(res["lots"], "SE3", "2026-09")
    assert se3.total_lots == 6.0                  # one reading per day: the latest stamp
    assert se3.trade_dates == 1                   # 2 Sep only has a pre-cutoff reading
    assert pick(res["main"], "SE3", "2026-09").total_mwh == 4000.0   # EEX untouched


def test_lots_table_is_in_lots_without_ratios_and_cut_at_the_eex_last_date(tmp_path):
    rows = base_rows() + [eu_row(d, "NORDIC", 10.0) for d in SEP + OCT + ["2026-10-02"]]
    lots = build(make_archive(tmp_path, rows))["lots"]
    assert list(lots.columns) == LOTS_COLUMNS
    assert [c for c in lots.columns if "mwh" in c or c.startswith("ratio_")] == ["total_mwh"]
    nordic = lots_row(lots, "NORDIC", "window")
    assert nordic.period_last_date == OCT[0]
    assert nordic.total_mwh == nordic.total_lots * 8760        # Cal-2027: 1 MW x 8760 hours


@pytest.mark.parametrize("maturity, label, hours", [
    ("Month", "Mar-2026", 743),          # March clock change: one hour short
    ("Month", "Oct-2026", 745),          # October clock change: one hour long
    ("Month", "Feb-2028", 696),          # leap year
    ("Month", "Dec-2026", 744),
    ("Quarter", "Q1-2027", 2159),
    ("Quarter", "Q4-2026", 2209),
    ("Year", "Cal-2027", 8760),
    ("Year", "Cal-2028", 8784),          # leap year
    ("Week", "W38-2026", 168),
    ("Week", "W13-2026", 167),           # holds 29 Mar 2026
    ("Week", "W43-2026", 169),           # holds 25 Oct 2026
    ("Week", "W53-2026", 168),           # ISO year 2026 has 53 weeks
    ("Day", "2026-09-19", 24),
    ("Day", "2026-03-29", 23),
    ("Day", "2026-10-25", 25),
])
def test_delivery_hours_on_the_exchange_clock(maturity, label, hours):
    assert delivery_hours(maturity, label) == hours


@pytest.mark.parametrize("maturity, label", [
    ("Month", "December-2026"), ("Quarter", "Q5-2026"), ("Season", "Win-2026"), ("Year", "2027"),
])
def test_unknown_delivery_label_stops_the_run(maturity, label):
    with pytest.raises(ValueError, match="delivery period"):
        delivery_hours(maturity, label)


def verdict(res, area, reference):
    v = res["verdicts"]
    return v[(v.futures_area == area) & (v.reference == reference)].iloc[0]


def test_euronext_references_read_only_the_dates_both_exchanges_have(tmp_path):
    rows = replace(base_rows(), "DE", {OCT[0]: 1e9})               # outside the Euronext dates
    rows += [eu_row(d, "SE3", 1.0) for d in SEP[:2]] + [eu_row(SEP[0], "NORDIC", 4.0)]
    res = build(make_archive(tmp_path, rows))
    de = verdict(res, "DE", "EURONEXT_SE3")
    assert de.volume_source == "EEX"
    assert de.ratio_year == round(2 * 1000.0 / (2 * 8760), 4)      # 2 shared dates, 1 lot = 8760 MWh
    assert verdict(res, "DE", "EURONEXT_NORDIC").ratio_year == round(1000.0 / (4 * 8760), 4)
    se3 = verdict(res, "SE3", "EURONEXT_SE3")
    assert se3.volume_source == "EURONEXT" and se3.ratio_year == 1.0
    assert verdict(res, "DE", "SE3").ratio_year == round((4 * 1000.0 + 1e9) / 5000.0, 4)  # EEX: all dates


def test_lt_gets_a_verdict_from_euronext_mwh_against_every_reference(tmp_path):
    rows = base_rows() + [eu_row(SEP[0], "LT", 2.0), eu_row(SEP[0], "SE3", 1.0),
                          eu_row(SEP[0], "NORDIC", 1.0)]
    res = build(make_archive(tmp_path, rows))
    for ref, year in (("SE3", 2 * 8760 / 1000.0), ("NORDIC", 2 * 8760 / 1000.0),
                      ("EURONEXT_SE3", 2.0), ("EURONEXT_NORDIC", 2.0)):
        lt = verdict(res, "LT", ref)
        assert lt.volume_source == "EURONEXT"
        assert lt.ratio_year == year and lt.score_year == "2"
        assert lt.score_month == "0" and lt.gate4_liquidity_verdict == "CONDITIONAL"   # lists no Month


def test_lt_coverage_reads_euronext_against_the_eex_calendar(tmp_path):
    rows = base_rows() + [eu_row(d, "LT", 1.0) for d in (SEP[0], SEP[3], OCT[0])]
    lt = build(make_archive(tmp_path, rows))["coverage"].set_index("zone").loc["LT"]
    assert lt.source == "EURONEXT" and lt.has_futures_in_source
    assert lt.missing_date_list == f"{SEP[1]};{SEP[2]}"


def test_report_fills_every_placeholder(tmp_path):
    rows = base_rows() + [eu_row(d, "SE3", 1.0) for d in SEP]
    main(["--archive", str(make_archive(tmp_path, rows)), "--out-dir", str(tmp_path / "out")])
    report = next((tmp_path / "out").glob("*_report.md")).read_text(encoding="utf-8")
    assert "$" not in report


@pytest.mark.skipif(not os.environ.get("FUTURES_LIQUIDITY_ARCHIVE"),
                    reason="set FUTURES_LIQUIDITY_ARCHIVE to the collector database")
def test_real_archive():
    res = build(Path(os.environ["FUTURES_LIQUIDITY_ARCHIVE"]).expanduser())
    main = res["main"]
    se3 = main[(main.futures_area == "SE3") & main.ratio_to_se3_zonal.notna()]
    assert (se3.ratio_to_se3_zonal == 1.0).all()
    assert (main.volume_zero_rows >= 0).all()
    assert len(res["coverage"]) == 14


def test_max_trades_counts_lots_on_the_dates_both_exchanges_have(tmp_path):
    rows = replace(base_rows(), "DE", {SEP[0]: 3 * 8760.0, SEP[1]: 5 * 8760.0, OCT[0]: 1e9})
    rows += [eu_row(d, "SE3", 2.0) for d in SEP[:2]]
    t = build(make_archive(tmp_path, rows))["common_dates"].set_index(["futures_area", "source"])
    assert t.loc[("DE", "EEX"), "max_trades"] == 8          # 3 + 5 lots of Cal-2027; 1 Oct not shared
    assert t.loc[("SE3", "EURONEXT"), "max_trades"] == 4
    assert t.loc[("SE3", "EEX"), "trade_dates"] == 2


def test_unknown_gate4_reference_stops_the_run(tmp_path):
    import os
    import subprocess
    import sys

    from metrics import thresholds
    table = tmp_path / "thresholds.csv"
    table.write_text(thresholds.DEFAULT_PATH.read_text(encoding="utf-8")
                     .replace("se3_reference,EURONEXT_SE3,", "se3_reference,EPAD,"), encoding="utf-8")
    out = subprocess.run([sys.executable, "-c", "import metrics.futures_liquidity"],
                         cwd=thresholds.DEFAULT_PATH.parents[1], capture_output=True, text=True, check=False,
                         env={**os.environ, "THRESHOLDS_PW04": str(table)})
    assert out.returncode != 0 and "se3_reference" in out.stderr
