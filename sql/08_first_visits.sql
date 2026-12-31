-- One row per new visitor who did NOT buy on their first visit.
-- Everything before "bought_later" is known when that first visit ends.
-- "bought_later" is the answer we try to predict: did they buy within the next 14 days?
WITH first_visit AS (
    SELECT * FROM sessions WHERE session_number = 1
    QUALIFY row_number() OVER (PARTITION BY user_id ORDER BY start_ts) = 1
)
SELECT f.user_id, f.session_date, f.page_views, f.item_views, f.engaged_seconds,
       f.device, f.country, coalesce(f.channel, 'Not recorded') AS channel,
       EXISTS (SELECT 1 FROM sessions s
               WHERE s.user_id = f.user_id AND s.purchased AND s.start_ts > f.start_ts
                 AND s.session_date <= f.session_date + INTERVAL 14 DAY) AS bought_later
FROM first_visit f
WHERE NOT f.purchased;
