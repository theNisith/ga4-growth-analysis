-- How well visits from each channel convert.
SELECT coalesce(channel, 'Not recorded')            AS channel,
       count(*)                                     AS sessions,
       count(*) FILTER (viewed_item)                AS item_view_sessions,
       count(*) FILTER (purchased)                  AS purchase_sessions,
       avg(viewed_item::INT)                        AS item_view_rate,
       avg(purchased::INT)                          AS conversion_rate
FROM sessions
GROUP BY 1
ORDER BY sessions DESC;
