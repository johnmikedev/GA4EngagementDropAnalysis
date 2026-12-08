-- 02_tracking_changes.sql
-- Did tracking change? Look for events that appear, vanish or jump on a given day.
SELECT
  event_name,
  COUNT(*) AS days_present,
  MIN(event_date) AS first_seen,
  MAX(event_date) AS last_seen,
  STRING_AGG(CONCAT(event_date, ':', CAST(n AS STRING)), ',' ORDER BY event_date) AS daily_counts
FROM (
  SELECT event_name, event_date, COUNT(*) AS n
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  GROUP BY 1, 2
)
GROUP BY 1
ORDER BY days_present, event_name
