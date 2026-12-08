-- 05_engagement_tracking_daily.sql
-- Engagement time comes mostly from user_engagement events. If those stop firing as often,
-- engagement time falls even when people behave the same. Check it day by day.
SELECT
  PARSE_DATE('%Y%m%d', event_date) AS day,
  COUNTIF(event_name = 'page_view') AS page_views,
  COUNTIF(event_name = 'user_engagement') AS user_engagement_events,
  COUNTIF(engagement_ms IS NOT NULL) AS events_with_engagement_time,
  CAST(ROUND(SUM(engagement_ms) / 1000) AS INT64) AS engagement_sec
FROM (
  SELECT
    event_date,
    event_name,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec') AS engagement_ms
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
)
GROUP BY 1
ORDER BY 1
