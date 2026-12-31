-- One row per visit (session), with a yes/no flag for each funnel step.
CREATE OR REPLACE TABLE sessions AS
SELECT
    session_id,
    any_value(user_id)                                   AS user_id,
    min(event_date)                                      AS session_date,
    min(event_ts)                                        AS start_ts,
    min(session_number)                                  AS session_number,
    arg_min(device, event_ts)                            AS device,
    arg_min(country, event_ts)                           AS country,
    -- first real channel seen in the visit
    arg_min(channel(source, medium), event_ts)
        FILTER (channel(source, medium) IS NOT NULL)     AS channel,
    count(*) FILTER (event_name = 'page_view')           AS page_views,
    count(*) FILTER (event_name = 'view_item')           AS item_views,
    count(*) FILTER (event_name = 'view_search_results') AS searches,
    coalesce(sum(engagement_ms), 0) / 1000               AS engaged_seconds,
    bool_or(event_name = 'view_item')                    AS viewed_item,
    bool_or(event_name = 'add_to_cart')                  AS added_to_cart,
    bool_or(event_name = 'begin_checkout')               AS began_checkout,
    bool_or(event_name = 'add_shipping_info')            AS added_shipping,
    bool_or(event_name = 'add_payment_info')             AS added_payment,
    bool_or(event_name = 'purchase')                     AS purchased
FROM events
GROUP BY session_id;
