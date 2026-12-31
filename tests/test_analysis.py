import numpy as np
import pandas as pd
import pytest
from src import database, forecast, scoring, stats

COLUMNS = ["event_date", "event_name", "event_timestamp", "user_pseudo_id", "ga_session_id", "ga_session_number",
           "device_category", "country", "traffic_source", "traffic_medium", "ep_source", "ep_medium",
           "page_location", "ecom_transaction_id", "ecom_revenue_usd", "engagement_time_msec"]
STORE = "shop.googlemerchandisestore.com"


def event(name, user, session, ts, date="20201201", source=None, medium=None, order=None, revenue=None, number=1):
    return dict(zip(COLUMNS, [date, name, ts, user, session, number, "desktop", "Sri Lanka", None, None,
                              source, medium, None, order, revenue, 1000]))


@pytest.fixture
def con(tmp_path):
    full = ["view_item", "add_to_cart", "begin_checkout", "add_payment_info"]
    rows = [
        # Ann: paid search, then organic, then a direct visit where she buys. GA4 logs her order twice.
        event("page_view", "ann", 1, 1, source="google", medium="cpc"),
        event("page_view", "ann", 2, 2, source="google", medium="organic", number=2),
        event("page_view", "ann", 3, 3, source="(direct)", medium="(none)", number=3),
        *[event(name, "ann", 3, 4 + i, number=3) for i, name in enumerate(full)],
        event("purchase", "ann", 3, 9, order="T1", revenue=50, number=3),
        event("purchase", "ann", 3, 10, order="T1", revenue=50, number=3),
        # Bob: buys without a recorded cart step, and his source is the store itself.
        event("view_item", "bob", 1, 5, source=STORE, medium="referral"),
        event("purchase", "bob", 1, 6, order="(not set)", revenue=20),
        # Cat: only looks at a product.
        event("view_item", "cat", 1, 7),
    ]
    path = tmp_path / "events.csv"
    frame = pd.DataFrame(rows, columns=COLUMNS)
    text = frame.to_csv(index=False, lineterminator="\n")
    header = text.splitlines()[0]
    path.write_text(text + header + "\n", encoding="utf-8", newline="")  # the real file repeats its header too
    return database.build(path)


def test_repeated_header_lines_are_removed(con):
    assert con.execute("SELECT count(*) FROM events").fetchone()[0] == 12


def test_same_order_logged_twice_counts_once(con):
    assert con.execute("SELECT count(*), sum(revenue_usd) FROM purchases").fetchone() == (2, 70)


def test_store_is_not_its_own_channel(con):
    assert con.execute("SELECT channel FROM sessions WHERE user_id = 'bob'").fetchone()[0] is None


def test_funnel_needs_every_earlier_step(con):
    funnel = database.query(con, "04_funnel.sql", start="2020-11-01").iloc[0].tolist()
    assert funnel == [3, 3, 1, 1, 1, 1]  # Bob bought, but skipped the cart step


def test_attribution_shares_one_credit_per_purchase(con):
    a = database.query(con, "06_attribution.sql").set_index("channel")
    assert a.first_touch["Paid Search"] == 1
    assert a.last_touch["Organic Search"] == 1  # Direct is skipped
    assert a["linear"].tolist() == pytest.approx([1 / 3] * 3)


def test_sample_size_matches_known_value():
    assert stats.sample_size(0.10, 0.20) == pytest.approx(3841, abs=5)


def test_compare_rates_finds_real_difference_only():
    assert stats.compare_rates(50, 1000, 100, 1000)["p_value"] < 0.01
    assert stats.compare_rates(50, 1000, 51, 1000)["p_value"] > 0.5


def test_odd_day_is_flagged():
    daily = pd.DataFrame({"day": pd.date_range("2021-01-01", periods=35), "sessions": 100.0})
    daily.loc[30, "sessions"] = 200.0
    assert stats.odd_days(daily, "sessions").index.tolist() == [30]


def test_forecast_learns_weekly_pattern():
    week = [100, 120, 130, 120, 110, 60, 50]
    series = pd.Series(np.tile(week, 8).astype(float), index=pd.date_range("2020-11-01", periods=56))
    assert forecast.holt_winters(series) == pytest.approx(week * 2, rel=0.02)


def test_training_answers_never_come_from_test_period():
    assert scoring.TEST_START > scoring.TRAIN_END + pd.Timedelta(days=14)
