"""Runs the whole analysis: python run.py"""
import json
from pathlib import Path
import pandas as pd
from src import database, forecast, insights, scoring, stats

ROOT = Path(__file__).resolve().parent
CSV = ROOT / "data" / "full_flatten_data.csv"
FUNNEL_START = "2020-11-26"  # first day of steady add-to-cart tracking (see README)


def analyse(csv=CSV):
    con = database.build(csv)
    daily = con.execute("SELECT * FROM daily").df()
    r = {"daily": daily}
    r["funnel"] = database.query(con, "04_funnel.sql", start=FUNNEL_START).iloc[0].astype(int).to_dict()
    r["channels"] = database.query(con, "05_channels.sql")
    r["attribution"] = database.query(con, "06_attribution.sql")

    r["orders"], r["revenue"], r["order_value"] = con.execute(
        "SELECT count(*), sum(revenue_usd), avg(revenue_usd) FROM purchases").fetchone()
    r["visitors"] = con.execute("SELECT count(DISTINCT user_id) FROM sessions").fetchone()[0]
    r["cart_start"] = pd.Timestamp(FUNNEL_START)
    r["unknown_share"] = con.execute("SELECT avg((channel IS NULL)::INT) FROM sessions").fetchone()[0]

    ch = r["channels"].set_index("channel")
    paid, organic = ch.loc["Paid Search"], ch.loc["Organic Search"]
    r["paid_vs_organic"] = stats.compare_rates(paid.purchase_sessions, paid.sessions,
                                               organic.purchase_sessions, organic.sessions)

    weekly_viewers, recent_orders = con.execute("""
        SELECT (SELECT count(DISTINCT user_id) / 4 FROM sessions WHERE viewed_item AND session_date > DATE '2021-01-03'),
               (SELECT count(*) FROM purchases WHERE order_date > DATE '2021-01-03')""").fetchone()
    r["ab_test"] = insights.ab_test_plan(stats.sample_size, r["funnel"], weekly_viewers, recent_orders, r["order_value"], 4)

    month = daily.groupby(daily.day.dt.strftime("%Y-%m"))[["sessions", "purchase_sessions"]].sum()
    rate = month.purchase_sessions / month.sessions
    r["jan"] = {"sessions_drop": 1 - month.sessions["2021-01"] / month.sessions["2020-12"],
                "conversion_drop": 1 - rate["2021-01"] / rate["2020-12"], "conversion": rate["2021-01"]}

    series = daily.set_index("day").asfreq("D")
    r["backtest"] = forecast.backtest(series.sessions.astype(float)).groupby("method").error.mean().sort_values()
    r["purchase_backtest"] = forecast.backtest(series.purchase_sessions.astype(float)).groupby("method").error.mean().sort_values()
    r["forecast_error"] = r["backtest"].iloc[0]
    r["forecast"] = forecast.forecast(series.sessions.astype(float), r["backtest"].index[0], r["forecast_error"])
    r["alerts"] = stats.odd_days(daily, "sessions")
    r["scoring"] = scoring.train_and_test(database.query(con, "08_first_visits.sql"))
    r["insights"] = insights.build(r)
    return r


def save(r):
    tables = ROOT / "reports" / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    funnel = pd.DataFrame({"step": r["funnel"].keys(), "visitors": r["funnel"].values()})
    frames = {"daily": r["daily"], "funnel": funnel, "channels": r["channels"], "attribution": r["attribution"],
              "forecast": r["forecast"], "alerts": r["alerts"], "score_tenths": r["scoring"]["tenths"],
              "score_weights": r["scoring"]["weights"], "recommendations": pd.DataFrame(r["insights"])}
    for name, frame in frames.items():
        frame.to_csv(tables / f"{name}.csv", index=False)

    data = {name: json.loads(frame.to_json(orient="records", date_format="iso")) for name, frame in frames.items()}
    data["kpis"] = {"sessions": int(r["daily"].sessions.sum()), "visitors": r["visitors"], "orders": r["orders"],
                    "revenue": r["revenue"], "conversion": float(r["daily"].purchase_sessions.sum() / r["daily"].sessions.sum()),
                    "order_value": r["order_value"]}
    data["method"] = {"forecast_error": r["forecast_error"], "backtest": r["backtest"].to_dict(),
                      "purchase_error": float(r["purchase_backtest"].iloc[0]), "auc": r["scoring"]["auc"],
                      "time_only_auc": r["scoring"]["time_only_auc"], "test_visitors": r["scoring"]["test_visitors"],
                      "test_buyers": r["scoring"]["test_buyers"], "ab_test": r["ab_test"], "paid": r["paid_vs_organic"]}
    template = (ROOT / "src" / "dashboard_template.html").read_text(encoding="utf-8")
    page = template.replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    (ROOT / "reports" / "dashboard.html").write_text(page, encoding="utf-8")
    return data


if __name__ == "__main__":
    data = save(analyse())
    print(json.dumps({"kpis": data["kpis"], "funnel": data["funnel"], "method": data["method"]}, indent=1))
    print("Open reports/dashboard.html")
