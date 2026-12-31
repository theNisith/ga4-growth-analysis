-- One row per GA4 event, keeping only the columns the analysis needs.
-- IDs stay as text: turning them into decimals could merge two different visitors.
CREATE OR REPLACE TABLE events AS
SELECT DISTINCT
    strptime(event_date, '%Y%m%d')::DATE        AS event_date,
    event_name,
    event_timestamp::BIGINT                     AS event_ts,
    user_pseudo_id                              AS user_id,
    user_pseudo_id || '-' || ga_session_id      AS session_id,
    TRY_CAST(ga_session_number AS DOUBLE)::INT  AS session_number,
    device_category                             AS device,
    country,
    traffic_source                              AS first_source,
    traffic_medium                              AS first_medium,
    ep_source                                   AS source,
    ep_medium                                   AS medium,
    page_location,
    NULLIF(ecom_transaction_id, '(not set)')    AS transaction_id,
    TRY_CAST(ecom_revenue_usd AS DOUBLE)        AS revenue_usd,
    TRY_CAST(engagement_time_msec AS DOUBLE)    AS engagement_ms
FROM read_csv('{csv}', all_varchar = true, header = true)
WHERE event_date <> 'event_date'   -- the file was joined from pieces, so header lines repeat inside it
  AND user_pseudo_id IS NOT NULL AND ga_session_id IS NOT NULL;

-- Turns a raw source/medium pair into a marketing channel.
-- The store's own domain is not a channel (it is a "self-referral"), so it returns NULL.
CREATE OR REPLACE MACRO channel(source, medium) AS CASE
    WHEN source LIKE '%googlemerchandisestore.com%' THEN NULL
    WHEN source IS NULL OR medium IS NULL           THEN NULL
    WHEN medium = 'cpc'                             THEN 'Paid Search'
    WHEN medium = 'organic'                         THEN 'Organic Search'
    WHEN medium = 'affiliate'                       THEN 'Affiliate'
    WHEN source = '(direct)'                        THEN 'Direct'
    WHEN medium = 'referral'                        THEN 'Referral'
    ELSE 'Hidden by Google'
END;
