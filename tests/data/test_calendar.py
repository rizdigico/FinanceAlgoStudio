"""Tests for the US economic event calendar (configs/calendar/us_events.csv).

The hand-checked dates below were read on official pages (BEA release pages, BLS release PDFs
mirrored on dol.gov, the Fed's FOMC calendar, Census' release-date workbook, the DOL claims
archive). docs/data/CALENDAR.md says which rows are official, planned, rule-based or
unverified; the tests pin the invariants that make the file safe to use.
"""

from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import polars as pl
import pytest

from rizalgo.data import calendar as cal

NY = ZoneInfo("America/New_York")
UTC = dt.UTC
NS = 10**9


def ts_ns(s: str) -> int:
    """ISO UTC string -> int64 ns."""
    d = dt.datetime.fromisoformat(s).replace(tzinfo=UTC)
    return int(d.timestamp()) * NS


@pytest.fixture(scope="module")
def df() -> pl.DataFrame:
    return cal.load_events()


def utc_strings(df: pl.DataFrame, event: str) -> list[str]:
    sub = df.filter(pl.col("event") == event)
    return [t.strftime("%Y-%m-%dT%H:%M") for t in sub["ts_utc"]]


def per_year(df: pl.DataFrame, event: str) -> dict[int, int]:
    sub = df.filter(pl.col("event") == event)
    out = sub.group_by(pl.col("ts_utc").dt.convert_time_zone("America/New_York").dt.year()).len()
    return dict(zip(out["ts_utc"].to_list(), out["len"].to_list(), strict=True))


def at(df: pl.DataFrame, event: str, utc: str) -> pl.DataFrame:
    return df.filter(
        (pl.col("event") == event)
        & (
            pl.col("ts_utc")
            == pl.lit(
                dt.datetime.fromisoformat(utc).replace(tzinfo=UTC), dtype=pl.Datetime("ns", "UTC")
            )
        )
    )


# ----------------------------------------------------------------------------- file integrity


def test_file_loads_sorted_unique(df):
    assert df.columns[:6] == ["ts_utc", "local_time_ny", "event", "tier", "source", "note"]
    assert len(df) > 1900
    ts = df["ts_utc"].dt.epoch("ns").to_numpy()
    assert np.all(np.diff(ts) >= 0), "rows must be sorted by ts_utc"
    assert df.select(["ts_utc", "event"]).is_duplicated().sum() == 0
    assert set(df["tier"].unique()) == {1, 2, 3}
    assert df["source"].is_in(list(cal.SOURCE_STATUS)).all()
    assert df["status"].is_in(["official_actual", "official_schedule", "rule", "unverified"]).all()


def test_coverage_window(df):
    lo, hi = df["ts_utc"].min(), df["ts_utc"].max()
    assert dt.datetime(2015, 1, 1, tzinfo=UTC) <= lo < dt.datetime(2015, 2, 1, tzinfo=UTC)
    assert dt.datetime(2026, 12, 1, tzinfo=UTC) <= hi < dt.datetime(2027, 1, 1, tzinfo=UTC)


def test_local_time_matches_utc_for_every_row(df):
    """local_time_ny is an ISO local time with offset; it must be the same instant as ts_utc
    and agree with America/New_York daylight-saving rules."""
    for utc, loc in zip(df["ts_utc"].to_list(), df["local_time_ny"].to_list(), strict=True):
        parsed = dt.datetime.fromisoformat(loc)
        assert parsed.astimezone(UTC) == utc
        assert utc.astimezone(NY).utcoffset() == parsed.utcoffset()


def test_tier_assignment_by_event(df):
    tiers = {
        r["event"]: r["tier"] for r in df.select("event", "tier").unique().iter_rows(named=True)
    }
    assert len(tiers) == df["event"].n_unique(), "each event code has exactly one tier"
    assert {e for e, t in tiers.items() if t == 1} == {"NFP", "CPI", "FOMC", "FOMC_UNSCHED"}
    assert {e for e, t in tiers.items() if t == 2} == {
        "PPI",
        "RETAIL_SALES",
        "GDP_ADV",
        "GDP_2ND",
        "GDP_3RD",
        "PCE",
        "ISM_MFG",
        "ISM_SVC",
        "FOMC_MINUTES",
    }
    assert {e for e, t in tiers.items() if t == 3} == {
        "CLAIMS",
        "JOLTS",
        "UMICH_PRELIM",
        "UMICH_FINAL",
    }
    assert set(cal.load_events(1)["event"].unique()) == {"NFP", "CPI", "FOMC", "FOMC_UNSCHED"}
    assert cal.load_events(2)["tier"].max() == 2


def test_standard_release_times_in_new_york(df):
    """Fixed wall-clock times, except documented exceptions."""

    def hhmm(ev):
        sub = df.filter(pl.col("event") == ev)
        return sub["local_time_ny"].str.slice(11, 5).value_counts().sort("count", descending=True)

    for ev in ("NFP", "CPI", "PPI", "RETAIL_SALES", "CLAIMS"):
        assert hhmm(ev)["local_time_ny"].to_list() == ["08:30"], ev
    for ev in ("ISM_MFG", "ISM_SVC", "JOLTS", "UMICH_PRELIM", "UMICH_FINAL"):
        assert hhmm(ev)["local_time_ny"].to_list() == ["10:00"], ev
    assert set(hhmm("FOMC_MINUTES")["local_time_ny"]) == {"14:00"}
    assert set(hhmm("FOMC")["local_time_ny"]) == {"14:00"}
    assert set(hhmm("FOMC_UNSCHED")["local_time_ny"]) == {"10:00", "17:00"}
    for ev in ("GDP_ADV", "GDP_2ND", "GDP_3RD"):
        assert hhmm(ev)["local_time_ny"].to_list() == ["08:30"], ev


def test_trust_invariants(df):
    """Rule-based rows are limited to ISM, two named gaps; tier 1 is never rule-based."""
    rule = df.filter(pl.col("status") == "rule")
    assert set(rule["event"].unique()) <= {"ISM_MFG", "ISM_SVC", "CLAIMS", "FOMC_MINUTES"}
    claims_rule = rule.filter(pl.col("event") == "CLAIMS")
    assert claims_rule["ts_utc"].to_list() == [dt.datetime(2019, 10, 17, 12, 30, tzinfo=UTC)]
    minutes_rule = rule.filter(pl.col("event") == "FOMC_MINUTES")
    assert [t.date().isoformat() for t in minutes_rule["ts_utc"]] == ["2026-11-18", "2026-12-30"]
    tier1 = df.filter(pl.col("tier") == 1)
    assert tier1.filter(pl.col("status") == "rule").is_empty()
    unverified = df.filter(pl.col("status") == "unverified")
    # unverified tier-1 rows are only the not-yet-happened December 2026 releases
    t1u = unverified.filter(pl.col("tier") == 1)
    assert [t.strftime("%Y-%m-%d") for t in t1u["ts_utc"]] == ["2026-12-04", "2026-12-10"]
    # everything verified-as-actual lies in the past relative to the build date (2026-11-10)
    actual = df.filter(pl.col("status") == "official_actual")
    assert actual["ts_utc"].max() < dt.datetime(2026, 11, 11, tzinfo=UTC)


# ----------------------------------------------------------------------------- tier-1 counts

# NFP and CPI: 12 per year. 2025 has 11: the October 2025 report/CPI never existed because of
# the Oct 1 - Nov 12 2025 federal shutdown (September NFP came Nov 20, November NFP Dec 16;
# September CPI Oct 24, November CPI Dec 18).
EXCEPTIONS_12 = {2025: 11}


@pytest.mark.parametrize("event", ["NFP", "CPI"])
def test_nfp_cpi_counts_per_year(df, event):
    got = per_year(df, event)
    assert sorted(got) == list(range(2015, 2027))
    for y in range(2015, 2027):
        assert got[y] == EXCEPTIONS_12.get(y, 12), (event, y, got[y])


def test_fomc_decisions_per_year(df):
    """8 scheduled decisions a year; 2020 had 7 (the 17-18 March meeting was replaced by the
    unscheduled 15 March meeting) plus two emergency decisions (3 and 15 March)."""
    got = per_year(df, "FOMC")
    for y in range(2015, 2027):
        assert got[y] == (7 if y == 2020 else 8), (y, got[y])
    unsched = per_year(df, "FOMC_UNSCHED")
    assert unsched == {2020: 2}


def test_fomc_press_conference_flag(df):
    f = df.filter(pl.col("event") == "FOMC")
    year = f["ts_utc"].dt.year()
    # 2015-2018: press conference only at SEP meetings (Mar, Jun, Sep, Dec)
    old = f.filter(year <= 2018)
    assert old["press_conf"].sum() == 16
    months = old.filter(pl.col("press_conf"))["ts_utc"].dt.month().unique().sort().to_list()
    assert months == [3, 6, 9, 12]
    assert not old.filter(~pl.col("press_conf"))["ts_utc"].dt.month().is_in([3, 6, 9, 12]).any()
    # from 2019 on every regular meeting has one
    assert f.filter(year >= 2019)["press_conf"].all()


def test_fomc_minutes_three_weeks_after_decision(df):
    """Minutes come out 3 weeks after the decision; holidays move a few by 1-2 days
    (2018-07-05, 2020-01-03 after the New Year holiday; 2024-11-26 before Thanksgiving)."""
    dec = df.filter(pl.col("event") == "FOMC")["ts_utc"].dt.date().to_list()
    minutes = df.filter(pl.col("event") == "FOMC_MINUTES")["ts_utc"].dt.date().to_list()
    for d in dec:
        expected = d + dt.timedelta(days=21)
        assert any(-2 <= (m - expected).days <= 2 for m in minutes), d
    exact = sum(d + dt.timedelta(days=21) in minutes for d in dec)
    assert exact >= 85
    assert dt.date(2018, 7, 5) in minutes and dt.date(2024, 11, 26) in minutes


# ----------------------------------------------------------------------------- hand checks


def test_dst_nfp_march_before_and_after_us_clock_change(df):
    """US clocks went forward on 2026-03-08: the March NFP (Mar 6) is EST, the April NFP
    (Apr 3) is EDT. Same wall-clock 08:30, one hour earlier in UTC."""
    assert at(df, "NFP", "2026-03-06T13:30").height == 1
    assert at(df, "NFP", "2026-04-03T12:30").height == 1
    # Autumn: clocks went back on 2026-11-01
    assert at(df, "NFP", "2026-10-02T12:30").height == 1
    assert at(df, "NFP", "2026-11-06T13:30").height == 1
    # Earlier years, planned dates from the OMB schedule
    assert at(df, "NFP", "2016-03-04T13:30").height == 1
    assert at(df, "NFP", "2016-04-01T12:30").height == 1
    assert at(df, "NFP", "2024-03-08T13:30").height == 1
    assert at(df, "NFP", "2024-04-05T12:30").height == 1


def test_dst_cpi_and_fomc(df):
    assert at(df, "CPI", "2022-10-13T12:30").height == 1  # EDT
    assert at(df, "CPI", "2022-11-10T13:30").height == 1  # EST, clocks changed on 2022-11-06
    assert at(df, "CPI", "2022-06-10T12:30").height == 1
    # FOMC 14:00 New York
    assert at(df, "FOMC", "2026-01-28T19:00").height == 1
    assert at(df, "FOMC", "2026-03-18T18:00").height == 1  # after the 2026-03-08 change
    assert at(df, "FOMC", "2022-03-16T18:00").height == 1  # first hike of the 2022 cycle
    assert at(df, "FOMC", "2022-12-14T19:00").height == 1
    assert at(df, "FOMC_MINUTES", "2026-02-18T19:00").height == 1
    # emergency meetings of March 2020: 10:00 EST Tue 3 March, 17:00 EDT Sunday 15 March
    assert at(df, "FOMC_UNSCHED", "2020-03-03T15:00").height == 1
    assert at(df, "FOMC_UNSCHED", "2020-03-15T21:00").height == 1


def test_known_values_every_tier1_year_start(df):
    """A few well-known releases across the range (OMB schedule / BLS PDFs)."""
    assert at(df, "NFP", "2015-01-09T13:30").height == 1
    assert at(df, "NFP", "2020-04-03T12:30").height == 1  # March 2020 jobs report (-701k)
    assert at(df, "NFP", "2021-12-03T13:30").height == 1
    assert at(df, "CPI", "2022-06-10T12:30").height == 1  # 8.6% print
    assert at(df, "CPI", "2023-02-14T13:30").height == 1
    assert at(df, "FOMC", "2015-12-16T19:00").height == 1  # liftoff
    assert at(df, "FOMC", "2024-09-18T18:00").height == 1  # first cut of the 2024 cycle


def test_shutdown_2018_2019_shifted_releases(df):
    """Dec 22 2018 - Jan 25 2019 lapse: BEA and Census releases moved; BLS kept its dates."""
    # BEA: Q4 2018 GDP, planned 2019-01-30, came out as an 'initial' estimate on 2019-02-28
    assert at(df, "GDP_ADV", "2019-02-28T13:30").height == 1
    assert df.filter(
        pl.col("event").is_in(["GDP_ADV", "GDP_2ND", "GDP_3RD"])
        & (pl.col("ts_utc").dt.date() == dt.date(2019, 1, 30))
    ).is_empty()
    assert at(df, "GDP_3RD", "2019-03-28T12:30").height == 1
    # December 2018 income and outlays: BEA's archive shows 2019-02-19, the release page's
    # embargo line says 2019-03-01 08:30 EST; the catch-up release came on 2019-03-29
    assert at(df, "PCE", "2019-03-01T13:30").height == 1
    assert at(df, "PCE", "2019-03-29T12:30").height == 1
    assert df.filter(
        (pl.col("event") == "PCE") & (pl.col("ts_utc").dt.date() == dt.date(2019, 2, 19))
    ).is_empty()
    # Census: December 2018 retail sales delayed from 2019-01-15 to 2019-02-14, then
    # 03-11, 04-01, 04-18 to catch up
    assert at(df, "RETAIL_SALES", "2019-02-14T13:30").height == 1
    assert at(df, "RETAIL_SALES", "2019-03-11T12:30").height == 1
    assert at(df, "RETAIL_SALES", "2019-04-01T12:30").height == 1
    assert at(df, "RETAIL_SALES", "2019-04-18T12:30").height == 1
    assert df.filter(
        (pl.col("event") == "RETAIL_SALES") & (pl.col("ts_utc").dt.date() == dt.date(2019, 1, 15))
    ).is_empty()
    # BLS (funded through September 2019) published the December 2018 jobs report on time
    assert at(df, "NFP", "2019-01-04T13:30").height == 1
    # DOL claims: the 2019-01-03 release exists (its archive file is misnamed 010318.pdf)
    assert at(df, "CLAIMS", "2019-01-03T13:30").height == 1


def test_shutdown_2025_shifted_releases(df):
    """Oct 1 - Nov 12 2025 federal shutdown."""
    # NFP: September report on 2025-11-20 (planned 2025-10-03); November report on 2025-12-16
    assert at(df, "NFP", "2025-11-20T13:30").height == 1
    assert at(df, "NFP", "2025-12-16T13:30").height == 1
    for d in ("2025-10-03", "2025-11-07", "2025-12-05"):
        assert df.filter(
            (pl.col("event") == "NFP") & (pl.col("ts_utc").dt.date() == dt.date.fromisoformat(d))
        ).is_empty(), d
    # CPI: a special September release on 2025-10-24; October CPI was never published
    assert at(df, "CPI", "2025-10-24T12:30").height == 1
    assert at(df, "CPI", "2025-12-18T13:30").height == 1
    assert df.filter(
        (pl.col("event") == "CPI")
        & (pl.col("ts_utc").dt.date().is_in([dt.date(2025, 10, 15), dt.date(2025, 11, 13)]))
    ).is_empty()
    # BEA: Q3 GDP initial estimate on 2025-12-23, updated estimate on 2026-01-22
    assert at(df, "GDP_ADV", "2025-12-23T13:30").height == 1
    assert at(df, "GDP_2ND", "2026-01-22T13:30").height == 1
    # No jobless-claims releases from Thursday 2025-10-02 to 2025-11-13 (DOL note on the
    # 2025-11-20 release)
    gap = df.filter(
        (pl.col("event") == "CLAIMS")
        & (pl.col("ts_utc") > dt.datetime(2025, 9, 26, tzinfo=UTC))
        & (pl.col("ts_utc") < dt.datetime(2025, 11, 19, tzinfo=UTC))
    )
    assert gap.is_empty()
    assert at(df, "CLAIMS", "2025-11-20T13:30").height == 1
    # early-2026 lapse: January 2026 jobs report on 2026-02-11 instead of 2026-02-06
    assert at(df, "NFP", "2026-02-11T13:30").height == 1


def test_pce_at_10am_exceptions(df):
    """Personal Income and Outlays is 08:30 except these BEA releases (read on release pages)."""
    pce = df.filter(pl.col("event") == "PCE")
    ten = [s[:16] for s in pce["local_time_ny"].to_list() if "T10:00" in s]
    assert ten == [
        "2016-02-26T10:00",
        "2016-12-22T10:00",
        "2018-12-21T10:00",
        "2019-11-27T10:00",
        "2019-12-20T10:00",
        "2020-11-25T10:00",
        "2024-11-27T10:00",
        "2025-04-30T10:00",
        "2025-12-05T10:00",
        "2026-01-22T10:00",
    ]
    assert at(df, "PCE", "2025-12-05T15:00").height == 1  # 10:00 EST
    assert at(df, "PCE", "2025-04-30T14:00").height == 1  # 10:00 EDT


def test_bea_archive_date_is_not_the_release_date(df):
    """Q3 2018 advance GDP: BEA's archive lists Oct 25, the release page says Oct 26 08:30 EDT."""
    assert at(df, "GDP_ADV", "2018-10-26T12:30").height == 1
    assert df.filter(
        pl.col("event").is_in(["GDP_ADV"]) & (pl.col("ts_utc").dt.date() == dt.date(2018, 10, 25))
    ).is_empty()


def test_claims_holiday_shifts(df):
    """Thursday 08:30 except holiday weeks (DOL archive calendar / DOL page)."""
    claims = df.filter(pl.col("event") == "CLAIMS")
    local = claims["ts_utc"].dt.convert_time_zone("America/New_York")
    non_thu = local.filter(local.dt.weekday() != 4)  # polars: Monday=1 .. Sunday=7
    got = sorted(d.strftime("%Y-%m-%d %a") for d in non_thu)
    assert "2015-11-25 Wed" in got  # Thanksgiving week
    assert "2020-12-23 Wed" in got  # Christmas Eve week
    assert "2025-01-08 Wed" in got  # National Day of Mourning (Carter) on Thursday Jan 9
    assert "2025-06-18 Wed" in got  # Juneteenth Thursday
    assert "2025-12-31 Wed" in got
    assert "2026-11-25 Wed" in got  # DOL page: the only 2026 exception
    assert all(g.endswith("Wed") for g in got), got
    # weekly cadence: one release per ISO week, 2015-01 .. 2026-12, minus the shutdown gap
    weeks = claims["ts_utc"].dt.convert_time_zone("America/New_York").dt.to_string("%G-W%V")
    assert weeks.is_duplicated().sum() == 0
    counts = per_year(df, "CLAIMS")
    assert counts[2015] == 52 and counts[2020] == 53 and counts[2025] == 46


def test_ism_dates(df):
    """ISM manufacturing: first business day; services: third business day (Jan 2 is an ISM
    holiday). 2026 comes from ISM's own table, 2016 from the Treasury calendar."""
    mfg26 = [s[:10] for s in df.filter(pl.col("event") == "ISM_MFG")["local_time_ny"].to_list()]
    svc26 = [s[:10] for s in df.filter(pl.col("event") == "ISM_SVC")["local_time_ny"].to_list()]
    m = [d for d in mfg26 if d.startswith("2026")]
    s = [d for d in svc26 if d.startswith("2026")]
    assert m == [
        "2026-01-05",
        "2026-02-02",
        "2026-03-02",
        "2026-04-01",
        "2026-05-01",
        "2026-06-01",
        "2026-07-01",
        "2026-08-03",
        "2026-09-01",
        "2026-10-01",
        "2026-11-02",
        "2026-12-01",
    ]
    assert s == [
        "2026-01-07",
        "2026-02-04",
        "2026-03-04",
        "2026-04-06",
        "2026-05-05",
        "2026-06-03",
        "2026-07-06",
        "2026-08-05",
        "2026-09-03",
        "2026-10-05",
        "2026-11-04",
        "2026-12-03",
    ]
    assert "2016-01-04" in mfg26 and "2016-07-06" in svc26
    assert len(mfg26) == len(svc26) == 144
    # rule rows agree with the verified years' business-day logic (2025: Jan 2 skipped)
    assert "2025-01-03" in mfg26 and "2025-01-07" in svc26


def test_gdp_estimates_per_year(df):
    """Advance/second/third: 4 each per year. Shutdown years differ (documented)."""
    adv, snd, thd = (per_year(df, e) for e in ("GDP_ADV", "GDP_2ND", "GDP_3RD"))
    for y in range(2015, 2027):
        assert adv[y] == 4, y
    assert snd[2019] == 3  # Q4 2018 had an initial estimate, then a 'third' one; no second
    assert snd[2025] == 3 and thd[2025] == 3  # Q3 2025: initial 2025-12-23, updated 2026-01-22
    assert snd[2026] == 5  # includes the 2026-01-22 updated estimate
    for y in range(2015, 2025):
        assert thd[y] == 4, y


def test_future_2026_blocks(df):
    """Rest of 2026: FOMC 9 Dec, BEA 25 Nov and 23 Dec, Census 17 Nov and 16 Dec."""
    assert at(df, "FOMC", "2026-12-09T19:00").height == 1
    assert at(df, "GDP_2ND", "2026-11-25T13:30").height == 1
    assert at(df, "PCE", "2026-11-25T13:30").height == 1
    assert at(df, "GDP_3RD", "2026-12-23T13:30").height == 1
    assert at(df, "RETAIL_SALES", "2026-11-17T13:30").height == 1
    assert at(df, "RETAIL_SALES", "2026-12-16T13:30").height == 1
    assert at(df, "CLAIMS", "2026-11-25T13:30").height == 1
    assert df.filter(
        (pl.col("event") == "CLAIMS") & (pl.col("ts_utc").dt.date() == dt.date(2026, 11, 26))
    ).is_empty()  # Thanksgiving


# ----------------------------------------------------------------------------- numpy helpers


def test_event_times_ns_sorted_unique_int64():
    for tier in (1, 2, 3):
        ev = cal.event_times_ns(tier)
        assert ev.dtype == np.int64
        assert np.all(np.diff(ev) > 0)
    assert len(cal.event_times_ns(1)) < len(cal.event_times_ns(2)) < len(cal.event_times_ns(3))
    # GDP and PCE share 08:30 stamps: de-duplicated, so fewer unique times than rows
    assert len(cal.event_times_ns(3)) < len(cal.load_events(3))
    assert ts_ns("2026-03-06T13:30") in set(cal.event_times_ns(1).tolist())


def test_in_news_window_on_synthetic_minute_grid():
    nfp = ts_ns("2026-03-06T13:30")  # 08:30 EST
    grid = nfp + np.arange(-30, 31, dtype=np.int64) * 60 * NS  # +/- 30 minutes, 1-minute bars
    got = cal.in_news_window(grid, before_s=300, after_s=120, tier_max=1)
    expect = (grid >= nfp - 300 * NS) & (grid <= nfp + 120 * NS)
    assert got.dtype == bool and got.shape == grid.shape
    np.testing.assert_array_equal(got, expect)
    assert got.sum() == 8  # -5..+2 minutes inclusive
    assert got[30] and got[25] and got[32] and not got[24] and not got[33]
    # the day before has no tier-1 event at that time
    assert not cal.in_news_window(grid - 86_400 * NS, 300, 120, 1).any()


def test_in_news_window_summer_vs_winter_clock():
    """08:30 New York is 12:30 UTC in summer, 13:30 UTC in winter."""
    summer = np.array(
        [ts_ns("2026-04-03T12:29"), ts_ns("2026-04-03T12:30"), ts_ns("2026-04-03T13:30")]
    )
    assert cal.in_news_window(summer, 0, 0, 1).tolist() == [False, True, False]
    winter = np.array([ts_ns("2026-03-06T12:30"), ts_ns("2026-03-06T13:30")])
    assert cal.in_news_window(winter, 0, 0, 1).tolist() == [False, True]


def test_in_news_window_tier_filter():
    ppi = ts_ns("2026-10-15T12:30")  # PPI is tier 2
    x = np.array([ppi])
    assert not cal.in_news_window(x, 60, 60, tier_max=1)[0]
    assert cal.in_news_window(x, 60, 60, tier_max=2)[0]
    claims = np.array([ts_ns("2026-11-05T13:30")])  # claims are tier 3
    assert not cal.in_news_window(claims, 60, 60, tier_max=2)[0]
    assert cal.in_news_window(claims, 60, 60, tier_max=3)[0]


def test_in_news_window_accepts_datetime64_and_empty():
    t = np.array(["2026-03-06T13:30:00"], dtype="datetime64[ns]")
    assert cal.in_news_window(t, 0, 0, 1).tolist() == [True]
    assert cal.in_news_window(np.array([], dtype=np.int64), 60, 60).shape == (0,)
    with pytest.raises(ValueError):
        cal.in_news_window(np.array([ts_ns("2026-03-06T13:30")]), -1, 0)


def test_window_mask_logic_with_synthetic_events():
    ev = np.array([100, 200, 205, 1000], dtype=np.int64) * NS
    ts = np.arange(0, 1101, dtype=np.int64) * NS
    got = cal.window_mask(ts, ev, before_s=10, after_s=3)
    brute = np.array([any(e - 10 * NS <= t <= e + 3 * NS for e in ev) for t in ts])
    np.testing.assert_array_equal(got, brute)
    # overlapping windows of the 200 and 205 events merge into 190..208
    assert got[190] and got[208] and not got[189] and not got[209]
    # no events: nothing is in a window
    assert not cal.window_mask(ts, np.array([], dtype=np.int64), 10, 10).any()


def test_next_event_and_since_last():
    nfp = ts_ns("2026-03-06T13:30")
    x = np.array([nfp - 90 * NS, nfp, nfp + 45 * NS])
    nxt = cal.next_event_in_s(x, tier_max=1)
    prv = cal.since_last_event_s(x, tier_max=1)
    assert nxt.dtype == float and prv.dtype == float
    assert nxt[0] == 90.0 and nxt[1] == 0.0 and nxt[2] > 45.0
    assert prv[1] == 0.0 and prv[2] == 45.0 and prv[0] > 90.0
    # consistent with the event array
    ev = cal.event_times_ns(1)
    rng = np.random.default_rng(0)
    ts = rng.integers(ev[0], ev[-1], size=500).astype(np.int64)
    nxt = cal.next_event_in_s(ts, 1)
    prv = cal.since_last_event_s(ts, 1)
    assert np.isfinite(nxt).all() and np.isfinite(prv).all()
    np.testing.assert_allclose(ts + nxt * NS, ev[np.searchsorted(ev, ts)], atol=1e3)
    assert (nxt >= 0).all() and (prv >= 0).all()


def test_nan_outside_the_calendar_and_warning():
    ev = cal.event_times_ns(1)
    after = np.array([ev[-1] + 400 * 86_400 * NS])
    before = np.array([ev[0] - 400 * 86_400 * NS])
    with pytest.warns(UserWarning, match="outside the event calendar coverage"):
        assert np.isnan(cal.next_event_in_s(after, 1)[0])
    with pytest.warns(UserWarning):
        assert np.isnan(cal.since_last_event_s(before, 1)[0])
    with pytest.warns(UserWarning):
        assert not cal.in_news_window(np.array([ts_ns("2010-01-04T13:30")]), 60, 60)[0]
    with pytest.raises(ValueError):
        cal.load_events(0)
