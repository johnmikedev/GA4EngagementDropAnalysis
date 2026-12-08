-- 03_monthly_by_device_and_user_type.sql
-- Where did engagement change? Month x device x new/returning.
WITH ev AS (
  SELECT
    user_pseudo_id,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS session_id,
    event_timestamp,
    event_name,
    PARSE_DATE('%Y%m%d', event_date) AS event_day,
    user_first_touch_timestamp,
    device.category AS device,
    geo.country AS country,
    traffic_source.medium AS medium,
    (SELECT COALESCE(value.string_value, CAST(value.int_value AS STRING))
       FROM UNNEST(event_params) WHERE key = 'session_engaged') AS engaged_flag,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec') AS engagement_ms
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
),
-- Drop exact duplicate events (same user, session, time and name) so they can't inflate counts.
dedup AS (
  SELECT * FROM ev
  WHERE user_pseudo_id IS NOT NULL AND session_id IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (PARTITION BY user_pseudo_id, session_id, event_timestamp, event_name) = 1
),
-- One row per session. A session belongs to the day it started.
sessions AS (
  SELECT
    user_pseudo_id,
    session_id,
    MIN(event_day) AS session_day,
    ARRAY_AGG(device ORDER BY event_timestamp LIMIT 1)[OFFSET(0)] AS device,
    ARRAY_AGG(country ORDER BY event_timestamp LIMIT 1)[OFFSET(0)] AS country,
    ARRAY_AGG(medium ORDER BY event_timestamp LIMIT 1)[OFFSET(0)] AS medium,
    MIN(user_first_touch_timestamp) AS first_touch,
    MAX(IF(engaged_flag = '1', 1, 0)) AS engaged,
    SUM(IFNULL(engagement_ms, 0)) / 1000 AS engagement_sec,
    COUNTIF(event_name = 'page_view') AS page_views,
    COUNTIF(event_name = 'purchase') AS purchases
  FROM dedup
  GROUP BY 1, 2
),
labelled AS (
  SELECT
    *,
    -- "New" = the user's first visit was in the same calendar month as this session.
    CASE
      WHEN first_touch IS NULL THEN 'unknown'
      WHEN DATE(TIMESTAMP_MICROS(first_touch)) >= DATE_TRUNC(session_day, MONTH) THEN 'new'
      ELSE 'returning'
    END AS user_type
  FROM sessions
),
summary AS (
  SELECT
    FORMAT_DATE('%Y-%m', session_day) AS month, IFNULL(device, 'NULL') AS device, user_type,
    COUNT(*) AS sessions,
    COUNT(DISTINCT user_pseudo_id) AS users,
    SUM(engaged) AS engaged_sessions,
    CAST(ROUND(SUM(engagement_sec)) AS INT64) AS engagement_sec,
    SUM(page_views) AS page_views,
    COUNTIF(purchases > 0) AS purchase_sessions
  FROM labelled
  GROUP BY 1, 2, 3
)
SELECT * FROM summary ORDER BY 1, 2, 3
