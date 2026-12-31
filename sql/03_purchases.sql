-- One row per order. GA4 can log the same order twice, so repeats inside a visit are merged.
-- Early November orders have no transaction ID; those count as one order per visit.
CREATE OR REPLACE TABLE purchases AS
SELECT
    session_id,
    any_value(user_id)                   AS user_id,
    coalesce(transaction_id, 'missing')  AS transaction_id,
    min(event_date)                      AS order_date,
    max(revenue_usd)                     AS revenue_usd
FROM events
WHERE event_name = 'purchase'
GROUP BY session_id, coalesce(transaction_id, 'missing');
