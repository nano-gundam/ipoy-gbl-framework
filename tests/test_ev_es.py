"""Tests for metrics.ev_es; the known answer is reference-portfolio-spec-v1 section 4.3."""
import math
import random

import pytest

from metrics.ev_es import contract_years, main, summary, summary_rows

SPEC_EXAMPLE = [(i - 100) / 1000 for i in range(200)]


def check_spec_example(results):
    s = summary(results, "year")
    assert s["period"] == "year" and s["n"] == 200
    assert s["mean"] == pytest.approx(-0.0005, abs=1e-6)
    assert s["es95"] == pytest.approx(-0.0955, abs=1e-6)
    assert s["n_tail"] == 10
    assert s["es95_note"] == ""


def test_spec_known_answer():
    check_spec_example(SPEC_EXAMPLE)


def test_order_does_not_matter():
    shuffled = SPEC_EXAMPLE.copy()
    random.Random(1).shuffle(shuffled)
    assert shuffled != SPEC_EXAMPLE
    check_spec_example(shuffled)


def test_same_ev_different_es95():
    a = summary([0.02] * 190 + [-0.10] * 10, "year")
    b = summary([0.04] * 190 + [-0.48] * 10, "year")
    assert a["mean"] == pytest.approx(0.014, abs=1e-6)
    assert b["mean"] == pytest.approx(0.014, abs=1e-6)
    assert a["es95"] == pytest.approx(-0.10, abs=1e-6)
    assert b["es95"] == pytest.approx(-0.48, abs=1e-6)


def test_tail_is_rounded_up():
    assert summary([0.0] * 201, "year")["n_tail"] == 11


def test_six_years_give_no_es95():
    s = summary([-3, -2, -1, 0, 1, 11], "year")
    assert math.isnan(s["es95"])
    assert s["es95_note"] == "6 years, needs 200"
    assert s["mean"] == pytest.approx(1.0)
    assert s["median"] == pytest.approx(-0.5)
    assert s["n_tail"] == 1


@pytest.mark.parametrize("period", ["month", "week"])
def test_months_and_weeks_have_no_minimum(period):
    s = summary(range(83), period)
    assert s["n_tail"] == 5
    assert s["es95"] == pytest.approx(2.0)
    assert s["es95_note"] == ""


def test_minimum_is_200_years():
    assert math.isnan(summary([0.1] * 199, "year")["es95"])
    assert summary([0.1] * 200, "year")["es95"] == pytest.approx(0.1)


@pytest.mark.parametrize("results, period", [
    ([0.1, math.nan], "month"),
    ([0.1, None], "month"),
    ([], "month"),
    ([0.1], "day"),
])
def test_bad_input_is_an_error(results, period):
    with pytest.raises(ValueError):
        summary(results, period)


def test_se3_numbers_in_the_note():
    years = contract_years("SE3")
    assert years["return"].tolist() == pytest.approx(
        [-0.356, 1.370, 0.110, -0.145, -0.115, -0.035], abs=6e-4)
    assert years["ppa_price_eur_mwh"].tolist() == pytest.approx(
        [37.06, 17.01, 58.24, 89.95, 45.92, 34.26], abs=6e-3)
    assert years["result_eur_mwh"].tolist() == pytest.approx(
        [-13.18, 23.30, 6.43, -13.03, -5.29, -1.20], abs=6e-3)
    rows = summary_rows(years)
    assert rows["mean"].tolist()[:4] == pytest.approx([0.138, -0.108, 0.216, -0.49], abs=6e-3)
    assert rows["median"].iloc[0] == pytest.approx(-0.075, abs=6e-4)
    assert rows["median"].iloc[3] == pytest.approx(-3.24, abs=6e-3)


def test_zone_with_a_missing_year_is_printed(capsys):
    main(["--zone", "IT-CALA"])
    assert "left out of the summary: [2020, 2021]" in capsys.readouterr().out


def test_unknown_zone_is_an_error():
    with pytest.raises(ValueError):
        contract_years("XX")
