-- 01_data_checks.sql
-- Run before any analysis: is the event table complete and clean enough to trust?
WITH ev AS (
  SELECT
    PARSE_DATE('%Y%m%d', event_date) AS event_day,
    event_timestamp,
    event_name,
    user_pseudo_id,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS session_id,
    device.category AS device,
    traffic_source.medium AS medium
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
)
SELECT 'events' AS check_name, CAST(COUNT(*) AS STRING) AS result FROM ev
UNION ALL SELECT 'users', CAST(COUNT(DISTINCT user_pseudo_id) AS STRING) FROM ev
UNION ALL SELECT 'days_with_data', CAST(COUNT(DISTINCT event_day) AS STRING) FROM ev
UNION ALL SELECT 'first_day', CAST(MIN(event_day) AS STRING) FROM ev
UNION ALL SELECT 'last_day', CAST(MAX(event_day) AS STRING) FROM ev
UNION ALL SELECT 'events_missing_user_id', CAST(COUNTIF(user_pseudo_id IS NULL) AS STRING) FROM ev
UNION ALL SELECT 'events_missing_session_id', CAST(COUNTIF(session_id IS NULL) AS STRING) FROM ev
UNION ALL SELECT 'exact_duplicate_events',
  CAST(COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT user_pseudo_id, session_id, event_timestamp, event_name FROM ev)) AS STRING) FROM ev
UNION ALL SELECT 'device_values',
  (SELECT STRING_AGG(CONCAT(IFNULL(device, 'NULL'), '=', CAST(n AS STRING)), ', ' ORDER BY n DESC)
   FROM (SELECT device, COUNT(*) AS n FROM ev GROUP BY 1))
UNION ALL SELECT 'medium_values',
  (SELECT STRING_AGG(CONCAT(IFNULL(medium, 'NULL'), '=', CAST(n AS STRING)), ', ' ORDER BY n DESC)
   FROM (SELECT medium, COUNT(*) AS n FROM ev GROUP BY 1))
UNION ALL SELECT 'events_by_month',
  (SELECT STRING_AGG(CONCAT(m, '=', CAST(n AS STRING)), ', ' ORDER BY m)
   FROM (SELECT FORMAT_DATE('%Y-%m', event_day) AS m, COUNT(*) AS n FROM ev GROUP BY 1))
