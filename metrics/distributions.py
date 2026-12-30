"""How the monthly values of a zone are distributed (docs/methods/ev-es-distributions.md).

    python -m metrics.distributions --zones SE3
"""
from __future__ import annotations

import argparse

import matplotlib
import numpy as np
import pandas as pd

from metrics.gate2 import OUT_DIR, ROOT, daily_means, daily_spreads
from metrics.gate2_monthly import (
    CRISIS_YEAR,
    MIN_SPREAD_DAY_SHARE,
    load_zone,
    month_key,
)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

LAST_MONTH = "2026-11"
MONTHLY_FILE = OUT_DIR / f"gate2_monthly_{LAST_MONTH}.csv"

GATE2_COLUMNS = {
    "price": "price_mean_eur_mwh",
    "capture": "capture_rate_nonneg_wind_onshore",
    "capture_all": "capture_rate_wind_onshore",
    "wind_gwh": "energy_wind_onshore_gwh",
}
VALUES = ["price", "capture", "capture_all", "wind_gwh", "wind_rel", "spread"]
PERIODS = {"2019-2021": (2019, 2021), "2024-2026": (2024, 2026)}
PAIRS = [("price", "spread"), ("price", "capture"), ("capture", "spread")]

MIN_YEAR_MONTHS = 11      # valid months a year needs before wind_rel is calculated
EXTREME_DAY_SHARE = 0.10  # [choice] high price: top 10 % of its year; weak wind: lowest 10 %
MAX_LAG_DAYS = 90

FIG_DIR = ROOT / "docs" / "methods" / "figures"
BLUE, ORANGE, INK, GRID = "#257de0", "#f47230", "#191919", "#e4e4e4"
LONG_RUN_DAYS = 8         # figure 3: longer runs share one bar
NAMES = {
    "price": ("Price", "EUR/MWh"),
    "capture": ("Capture rate, price ≥ 0", "ratio"),
    "capture_all": ("Capture rate, all hours", "ratio"),
    "wind_gwh": ("Wind output", "GWh per month"),
    "wind_rel": ("Wind against its year", "1 = average of the year"),
    "spread": ("Battery 4-hour spread", "EUR/MWh"),
}
SHORT = {"price": "Price", "capture": "Capture rate", "spread": "4-hour spread"}
STYLE = {"font.size": 13, "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
         "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999",
         "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "text.color": INK,
         "figure.titlesize": 16, "figure.titleweight": "bold", "legend.frameon": False,
         "figure.constrained_layout.use": True}


# Monthly values
def hourly_prices(native: pd.DataFrame) -> pd.Series:
    """Mean price of each hour; empty unless the whole hour has prices."""
    ok = native[native["price_eur_mwh"].notna()]
    grouped = ok.groupby(ok.index.floor("h"))
    return grouped["price_eur_mwh"].mean().where(grouped["mtu_minutes"].sum() == 60)


def monthly_spread(native: pd.DataFrame) -> pd.Series:
    """Mean daily 4-hour spread per month, from hourly prices; empty below the Gate 2 share of valid days."""
    price = hourly_prices(native)
    daily = daily_spreads(price, pd.Series(60, index=price.index))["spread_4h"]
    grouped = daily.groupby(pd.PeriodIndex(pd.to_datetime(daily.index), freq="M"))
    mean, count = grouped.mean(), grouped.count()
    return mean.where(count >= MIN_SPREAD_DAY_SHARE * mean.index.days_in_month)


def relative_wind(gwh: pd.Series, hours: pd.Series) -> pd.Series:
    """Mean wind power of each month divided by that of its year; an unfinished last year uses the latest 12 months."""
    valid = gwh.notna()
    out = pd.Series(np.nan, index=gwh.index)
    last = gwh.index.max()
    for year in gwh.index.year.unique():
        of_year = gwh.index.year == year
        base = of_year
        if year == last.year and last.month < 12:
            base = gwh.index > last - 12
        use = base & valid
        if use.sum() >= MIN_YEAR_MONTHS:
            out[of_year] = (gwh / hours)[of_year] / (gwh[use].sum() / hours[use].sum())
    return out


def monthly_values(zone: str, native: pd.DataFrame) -> pd.DataFrame:
    """The six values of one zone, one row per month."""
    gate2 = pd.read_csv(MONTHLY_FILE)
    gate2 = gate2[gate2["zone"] == zone]
    if gate2.empty:
        raise ValueError(f"unknown zone {zone!r}")
    gate2 = gate2.set_index(pd.PeriodIndex(gate2["month"], freq="M", name="period"))
    out = gate2[list(GATE2_COLUMNS.values())].set_axis(list(GATE2_COLUMNS), axis=1)
    out["wind_rel"] = relative_wind(out["wind_gwh"], gate2["expected_hours"])
    out["spread"] = monthly_spread(native).reindex(out.index)
    return out[VALUES]


# Summary and links between values
def without_crisis(frame):
    return frame[frame.index.year != CRISIS_YEAR]


def month_groups(monthly: pd.DataFrame) -> dict[str, pd.DataFrame]:
    years = monthly.index.year
    return {"all": monthly, f"without {CRISIS_YEAR}": without_crisis(monthly),
            **{name: monthly[(years >= a) & (years <= b)] for name, (a, b) in PERIODS.items()}}


def summary(monthly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for value in VALUES:
        for group, frame in month_groups(monthly).items():
            x = frame[value].dropna()
            rows.append({"value": value, "months": group, "n": len(x), "median": x.median(),
                         "p05": x.quantile(0.05), "p95": x.quantile(0.95), "min": x.min(), "max": x.max()})
    return pd.DataFrame(rows)


def spearman(a: pd.Series, b: pd.Series) -> float:
    return pd.DataFrame({"a": a, "b": b}).corr(method="spearman").loc["a", "b"]


def price_wind_link(hourly: pd.DataFrame) -> pd.Series:
    """Spearman correlation of hourly price and wind inside each month."""
    both = hourly[["price_eur_mwh", "gen_wind_onshore_mw"]].dropna()
    return pd.Series({month: spearman(g["price_eur_mwh"], g["gen_wind_onshore_mw"])
                      for month, g in both.groupby(month_key(both.index))})


# How long things last
def daily_values(hourly: pd.DataFrame) -> pd.DataFrame:
    """Daily mean price and wind power, one row per calendar day, empty where hours are missing."""
    daily = pd.DataFrame({"price": daily_means(hourly["price_eur_mwh"]),
                          "wind": daily_means(hourly["gen_wind_onshore_mw"])})
    daily.index = pd.to_datetime(daily.index)
    return daily.asfreq("D")


def minus_month_mean(daily: pd.Series) -> pd.Series:
    return daily - daily.groupby(daily.index.to_period("M")).transform("mean")


def lag_correlation(daily: pd.Series, lags=range(1, MAX_LAG_DAYS + 1)) -> pd.Series:
    """Correlation of each day with the day ``k`` calendar days later."""
    full = daily.asfreq("D")
    return pd.Series({k: full.corr(full.shift(-k)) for k in lags})


def extreme_days(daily: pd.Series, high: bool) -> pd.Series:
    """True on the highest (or lowest) EXTREME_DAY_SHARE of the days of each year."""
    by_year = daily.groupby(daily.index.year)
    if high:
        return daily >= by_year.transform("quantile", 1 - EXTREME_DAY_SHARE)
    return daily <= by_year.transform("quantile", EXTREME_DAY_SHARE)


def run_lengths(flags: pd.Series) -> pd.Series:
    """Length of every run of True on consecutive calendar days, indexed by its first day."""
    days = flags.index[flags.to_numpy(dtype=bool)].to_series()
    run = (days.diff() != pd.Timedelta(days=1)).cumsum()
    return days.groupby(run).agg(["min", "count"]).set_index("min")["count"]


def load(zone: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hourly and native data of a zone, up to LAST_MONTH."""
    return tuple(f[month_key(f.index) <= pd.Period(LAST_MONTH, freq="M")] for f in load_zone(zone))


def report(zone: str, monthly: pd.DataFrame, hourly: pd.DataFrame) -> None:
    """Print the numbers that the note uses and the two tables do not hold."""
    link, daily = price_wind_link(hourly), daily_values(hourly)
    print(f"\n{zone}: {len(monthly)} months")
    print(summary(monthly).to_string(index=False, float_format="{:.3f}".format))
    print(f"\nhourly price and wind inside each month: median {link.median():.2f}, "
          f"{link.min():.2f} to {link.max():.2f}, negative in {(link < 0).sum()} of {len(link)}")
    for a, b in PAIRS:
        rest = without_crisis(monthly)
        print(f"{a} and {b}: {spearman(monthly[a], monthly[b]):.2f}, "
              f"without {CRISIS_YEAR} {spearman(rest[a], rest[b]):.2f}")
    lags = [1, 2, 3, 7, 14, 30, 60, 90]
    print("\n" + pd.DataFrame({f"{c}{label}": lag_correlation(f(daily[c]), lags)
                               for c in daily for label, f in (("", lambda x: x), (", month mean out", minus_month_mean))
                               }).T.to_string(float_format="{:.2f}".format))
    recent = daily["price"][daily.index.year >= PERIODS["2024-2026"][0]]
    print(f"price 30 days later, 2024-2026 only: {lag_correlation(recent, [30])[30]:.2f}")
    high, weak = extreme_days(daily["price"], True), extreme_days(daily["wind"], False)
    for name, flags in (("high price", high), ("weak wind", weak)):
        runs = run_lengths(flags)
        print(f"{name}: {flags.sum()} days, {len(runs)} periods, median {runs.median():.0f}, "
              f"90 % at most {runs.quantile(0.9):.0f}, longest {runs.max()} (from {runs.idxmax().date()})")
    print(f"weak-wind days that are also high-price days: {high[weak].mean():.0%}, by chance {high.mean():.0%}")


# Figures
def month_ranges(months: pd.PeriodIndex) -> str:
    """Months in order as text, for example "2019-01 to 2019-12, 2021-05"."""
    order = months.sort_values()
    run = np.cumsum(np.diff(order.asi8, prepend=order.asi8[:1]) > 1)
    ends = [(group[0], group[-1]) for _, group in order.groupby(run).items()]
    return ", ".join(str(a) if a == b else f"{a} to {b}" for a, b in ends)


def missing_months(monthly: pd.DataFrame) -> str:
    """One line per group of missing months, with the values that miss them; empty if nothing is missing."""
    gaps: dict[str, list[str]] = {}
    for value in VALUES:
        months = monthly.index[monthly[value].isna()]
        if len(months):
            gaps.setdefault(month_ranges(months), []).append(NAMES[value][0])
    return "\n".join(f"No data in {when}: {' · '.join(names)}" for when, names in gaps.items())


def axis_label(value: str) -> str:
    return f"{SHORT[value]} ({NAMES[value][1]})"


def save(fig, zone: str, name: str, title: str, monthly: pd.DataFrame, handles=None) -> None:
    """Add title, shared legend and missing months, then write the PNG."""
    fig.suptitle(title)
    missing = missing_months(monthly)
    if handles:
        fig.legend(handles=handles, loc="outside lower center", ncols=2, title=missing or None, title_fontsize=9)
    elif missing:
        fig.supxlabel(missing, fontsize=9)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{zone}_{name}.png", dpi=160, facecolor="white")
    plt.close(fig)


def figure_distributions(zone: str, monthly: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 2, figsize=(8.5, 10.5))
    rest, crisis = without_crisis(monthly), monthly[monthly.index.year == CRISIS_YEAR]
    for ax, value in zip(axes.flat, VALUES):
        bins = np.histogram_bin_edges(monthly[value].dropna(), bins=18)
        _, _, bars = ax.hist([rest[value].dropna(), crisis[value].dropna()], bins=bins, stacked=True,
                             color=[BLUE, ORANGE], edgecolor="white", linewidth=0.8)
        line_all = ax.axvline(monthly[value].median(), color=INK, lw=2)
        line_rest = ax.axvline(rest[value].median(), color=INK, lw=2, ls=":")
        ax.set(title=NAMES[value][0], xlabel=NAMES[value][1], ylabel="Months")
        ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.grid(axis="x", visible=False)
    for handle, label in ((bars[0], "Other months"), (bars[1], f"Months of {CRISIS_YEAR}"),
                          (line_all, "Median, all months"), (line_rest, f"Median, without {CRISIS_YEAR}")):
        handle.set_label(label)
    save(fig, zone, "distributions", f"{zone}: how the {len(monthly)} months are spread", monthly,
         [bars[0], bars[1], line_all, line_rest])


def figure_together(zone: str, monthly: pd.DataFrame, link: pd.Series) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(8.5, 8.5))
    ax = axes.flat[0]
    is_crisis = link.index.year == CRISIS_YEAR
    ax.axhline(0, color="#999999", lw=1)
    for mask, color in ((~is_crisis, BLUE), (is_crisis, ORANGE)):
        ax.plot(link.index[mask].to_timestamp(), link[mask], "o", ms=6, color=color, mec="white", mew=0.7)
    ax.set(title=f"Hourly price and wind\nmedian {link.median():.2f}", ylabel="Correlation inside the month",
           ylim=(-1, max(0.25, link.max() + 0.08)))
    ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(2))
    crisis = monthly.index.year == CRISIS_YEAR
    for ax, (x, y) in zip(axes.flat[1:], PAIRS):
        dots = [ax.plot(monthly.loc[m, x], monthly.loc[m, y], "o", ms=6, color=c, mec="white", mew=0.7, label=label)[0]
                for m, c, label in ((~crisis, BLUE, "Other months"), (crisis, ORANGE, f"Months of {CRISIS_YEAR}"))]
        ax.set(title=f"{SHORT[x]} and {SHORT[y].lower()}\n{spearman(monthly[x], monthly[y]):.2f}, without {CRISIS_YEAR} "
                     f"{spearman(monthly.loc[~crisis, x], monthly.loc[~crisis, y]):.2f}",
               xlabel=axis_label(x), ylabel=axis_label(y))
    save(fig, zone, "together", f"{zone}: what moves together (Spearman correlation)", monthly, dots)


def figure_duration(zone: str, monthly: pd.DataFrame, daily: pd.DataFrame) -> None:
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(8.5, 9.5))
    ax.axhline(0, color="#999999", lw=1)
    for column, color in (("price", BLUE), ("wind", ORANGE)):
        ax.plot(lag_correlation(daily[column]), color=color, lw=2.2, label=f"{column.capitalize()}, as it is")
        ax.plot(lag_correlation(minus_month_mean(daily[column])), color=color, lw=2.2, ls=(0, (2, 1.2)),
                label=f"{column.capitalize()}, month average subtracted")
    ax.set(title="How similar is a day to the day some days later?", xlabel="Days later",
           ylabel="Correlation of daily averages", xticks=[1, 7, 14, 30, 60, 90])
    ax.legend(fontsize=11.5, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncols=2)   # below: clear of the lines

    share = f"{EXTREME_DAY_SHARE:.0%}"
    lengths = np.arange(1, LONG_RUN_DAYS + 1)
    for shift, color, label, flags in (
            (-0.2, BLUE, f"High price (top {share} of its year)", extreme_days(daily["price"], True)),
            (0.2, ORANGE, f"Weak wind (lowest {share} of its year)", extreme_days(daily["wind"], False))):
        runs = run_lengths(flags)
        counts = runs.clip(upper=LONG_RUN_DAYS).value_counts().reindex(lengths, fill_value=0)
        bars = ax2.bar(lengths + shift, counts, width=0.37, color=color,
                       label=f"{label}, longest {runs.max()} days")
        ax2.bar_label(bars, fontsize=11)
    ax2.set(title="How many days in a row does it last?", xlabel="Days in a row", ylabel="Number of periods",
            xticks=lengths, xticklabels=[*map(str, lengths[:-1]), f"{LONG_RUN_DAYS}+"])
    ax2.grid(axis="x", visible=False)
    ax2.legend(fontsize=11.5)
    save(fig, zone, "duration", f"{zone}: how long things last", monthly)


def figure_periods(zone: str, monthly: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 2, figsize=(8.5, 10.5))
    groups, rng = month_groups(monthly), np.random.default_rng(0)
    for ax, value in zip(axes.flat, VALUES):
        for i, (name, color) in enumerate(zip(PERIODS, (BLUE, ORANGE))):
            x = groups[name][value].dropna()
            ax.plot(i + rng.uniform(-0.16, 0.16, len(x)), x, "o", ms=6, color=color, mec="white", mew=0.7)
            ax.hlines(x.median(), i - 0.27, i + 0.27, color=INK, lw=2.5)
            digits = 0 if x.median() > 100 else 1 if x.median() > 10 else 2
            ax.text(i + 0.3, x.median(), f"{x.median():.{digits}f}", va="center", fontweight="bold")
        ax.set(title=NAMES[value][0], ylabel=NAMES[value][1], xlim=(-0.5, 1.65), xticks=[0, 1],
               xticklabels=list(PERIODS))
        ax.grid(axis="x", visible=False)
    line = plt.Line2D([], [], color=INK, lw=2.5, label="Median")
    dot = plt.Line2D([], [], color="#777777", marker="o", ls="", label="One month")
    save(fig, zone, "periods", f"{zone}: 2019-2021 against 2024-2026", monthly, [dot, line])


def figures(zone: str, monthly: pd.DataFrame, hourly: pd.DataFrame) -> None:
    daily = daily_values(hourly)
    with plt.rc_context(STYLE):
        figure_distributions(zone, monthly)
        figure_together(zone, monthly, price_wind_link(hourly))
        figure_duration(zone, monthly, daily)
        figure_periods(zone, monthly)


def update_table(path, zone: str, rows: pd.DataFrame) -> None:
    """Write the rows of one zone and keep the other zones already in the file."""
    rows = rows.copy()
    rows.insert(0, "zone", zone)
    if path.exists():
        old = pd.read_csv(path)
        rows = pd.concat([old[old["zone"] != zone], rows], ignore_index=True)
    rows.round(6).to_csv(path, index=False)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zones", nargs="+", default=["SE3"])
    args = ap.parse_args(argv)
    for zone in args.zones:
        hourly, native = load(zone)
        monthly = monthly_values(zone, native)
        update_table(OUT_DIR / f"distributions_monthly_{LAST_MONTH}.csv", zone,
                     monthly.rename_axis("month").reset_index().astype({"month": str}))
        table = summary(monthly)
        table.insert(1, "unit", table["value"].map(lambda v: NAMES[v][1]))
        update_table(OUT_DIR / f"distributions_summary_{LAST_MONTH}.csv", zone, table)
        report(zone, monthly, hourly)
        figures(zone, monthly, hourly)


if __name__ == "__main__":
    main()
