-- Who gets credit for each purchase visit?
-- Look at every visit the buyer made up to and including the purchase, then share out 1 credit:
--   first touch = the first known channel, last touch = the last known channel that is not Direct,
--   linear      = split equally between all known channels in the journey.
WITH touches AS (
    SELECT buy.session_id AS purchase_id, visit.channel, visit.start_ts
    FROM sessions buy
    JOIN sessions visit ON visit.user_id = buy.user_id AND visit.start_ts <= buy.start_ts
    WHERE buy.purchased AND visit.channel IS NOT NULL
),
ranked AS (
    SELECT *,
           row_number() OVER (PARTITION BY purchase_id ORDER BY start_ts)                             AS from_first,
           row_number() OVER (PARTITION BY purchase_id ORDER BY (channel = 'Direct'), start_ts DESC)  AS from_last,
           count(*)     OVER (PARTITION BY purchase_id)                                               AS touches
    FROM touches
)
SELECT channel,
       count(*) FILTER (from_first = 1)  AS first_touch,
       count(*) FILTER (from_last = 1)   AS last_touch,
       sum(1.0 / touches)                AS linear
FROM ranked
GROUP BY channel
ORDER BY last_touch DESC;
