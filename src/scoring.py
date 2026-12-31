"""Scores new visitors: who is likely to come back and buy within 14 days?"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TRAIN_END = pd.Timestamp("2020-11-30")
TEST_START = pd.Timestamp("2020-12-15")  # 14-day gap, so no training answer comes from the test period
TEST_END = pd.Timestamp("2021-01-17")    # leaves 14 full days to see if the last visitors bought


def features(visits):
    return pd.DataFrame({
        "Pages viewed": np.log1p(visits.page_views),
        "Products viewed": np.log1p(visits.item_views),
        "Seconds engaged": np.log1p(visits.engaged_seconds),
        "From referral": (visits.channel == "Referral").astype(int),
        "From organic search": (visits.channel == "Organic Search").astype(int),
        "On mobile": (visits.device == "mobile").astype(int),
        "In United States": (visits.country == "United States").astype(int),
    })


def split(visits):
    train = visits[visits.session_date <= TRAIN_END]
    test = visits[(visits.session_date >= TEST_START) & (visits.session_date <= TEST_END)]
    return train, test


def train_and_test(visits):
    train, test = split(visits)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    model.fit(features(train), train.bought_later)
    score = model.predict_proba(features(test))[:, 1]
    ranked = test.assign(score=score).sort_values("score", ascending=False, kind="stable").reset_index(drop=True)
    ranked["tenth"] = np.arange(len(ranked)) * 10 // len(ranked) + 1
    tenths = ranked.groupby("tenth").bought_later.agg(visitors="size", buyers="sum").reset_index()
    tenths["share_of_buyers"] = tenths.buyers / tenths.buyers.sum()
    weights = pd.DataFrame({"feature": features(train).columns, "weight": model[-1].coef_[0]})
    return {"auc": roc_auc_score(test.bought_later, score),
            "time_only_auc": roc_auc_score(test.bought_later, test.engaged_seconds),  # is the model worth having?
            "tenths": tenths,
            "weights": weights.sort_values("weight", ascending=False),
            "train_visitors": len(train), "test_visitors": len(test), "test_buyers": int(test.bought_later.sum())}
