# GA4 growth analysis

Where does an online store lose its customers, and what should it do about it?

This project analyses 4.3 million Google Analytics 4 events from the Google Merchandise Store
(1 November 2020 to 31 January 2021) with SQL and Python. It covers the purchase funnel, channel
attribution, a visit forecast, visitor scoring, an A/B test plan and five recommendations.

Open `reports/dashboard.html` in a browser to see the results.

## Main results

| Question | Answer |
|---|---|
| Where do shoppers drop off? | Only 27% of visitors who viewed a product added one to the cart. |
| Which channel is weak? | Paid search converts 0.64% of visits, against 1.64% for organic search. |
| Does attribution change that? | No. Paid search gets 91 purchases on first touch and 69 on last touch. |
| Who will come back and buy? | The top 10% of scored new visitors held 69% of later buyers in the test period. |
| How much traffic is coming? | About 53,900 visits in the next 14 days. Average error on past data: 19%. |

## A tracking problem in the data

Between 1 and 25 November 2020, add-to-cart events were missing or patchy, even on days with hundreds of
checkouts. A funnel over all three months would give the wrong answer, so the funnel starts on 26 November.

## How it works

| Step | File |
|---|---|
| Clean the events and name the channels | `sql/01_events.sql` |
| Build one row per visit | `sql/02_sessions.sql` |
| Merge orders that were logged twice | `sql/03_purchases.sql` |
| Funnel, channels and attribution | `sql/04_funnel.sql` to `sql/06_attribution.sql` |
| Forecast and its comparison with simple guesses | `src/forecast.py` |
| Visitor scoring (logistic regression) | `src/scoring.py` |
| Rate comparison, A/B test size and unusual days | `src/stats.py` |
| Recommendations | `src/insights.py` |

The scoring model trains on November visitors and is tested on visitors from 15 December to 17 January. The
14-day gap means that no training answer comes from the test period.

## Run it

1. Create an environment: `python -m venv .venv`
2. Install the packages: `.venv\Scripts\python -m pip install -r requirements.txt`
3. Download `full_flatten_data.csv` (1.84 GB) from
   [Hugging Face](https://huggingface.co/datasets/gizdevans/ga4-bq-flattened-data) into a folder named `data`.
4. Run the analysis: `.venv\Scripts\python run.py`
5. Run the tests: `.venv\Scripts\python -m pytest`

The CSV files in `reports/tables` can also be opened in Power BI, Looker Studio or Excel.

## Limits

- The data has no advertising cost, so return on ad spend cannot be calculated.
- Google anonymised the data. 42% of visits have no recorded channel, and some channels are hidden.
- The recommendations and the A/B test have not been tried on a live store.
- Time spent engaged is almost as good at ranking visitors as the full scoring model (AUC 0.862 against 0.870).
- Daily purchases were too uneven to forecast well (45% error), so only visits are forecast.

## Data source

[Google's GA4 ecommerce sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset),
using the flattened copy published on Hugging Face by gizdevans.
