-- One row per day: the KPIs that go into the trend, the alerts and the forecast.
CREATE OR REPLACE TABLE daily AS
SELECT s.day, s.sessions, s.visitors, s.purchase_sessions, coalesce(p.revenue_usd, 0) AS revenue_usd,
       e.add_to_cart_events, e.checkout_events
FROM (SELECT session_date AS day, count(*) AS sessions, count(DISTINCT user_id) AS visitors,
             count(*) FILTER (purchased) AS purchase_sessions FROM sessions GROUP BY 1) s
LEFT JOIN (SELECT order_date AS day, sum(revenue_usd) AS revenue_usd FROM purchases GROUP BY 1) p USING (day)
LEFT JOIN (SELECT event_date AS day, count(*) FILTER (event_name = 'add_to_cart') AS add_to_cart_events,
                  count(*) FILTER (event_name = 'begin_checkout') AS checkout_events FROM events GROUP BY 1) e USING (day)
ORDER BY day;
