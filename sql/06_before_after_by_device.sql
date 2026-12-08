-- 06_before_after_by_device.sql
-- Same check split by device, for the four weeks before and after 29 Dec 2020.
-- A behaviour change would differ by device; a tracking change hits every device on the same day.
SELECT
  IF(PARSE_DATE('%Y%m%d', event_date) >= '2020-12-29', 'after', 'before') AS period,
  device.category AS device,
  COUNTIF(event_name = 'page_view') AS page_views,
  COUNTIF(event_name = 'user_engagement') AS user_engagement_events,
  CAST(ROUND(SUM((SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec')) / 1000) AS INT64) AS engagement_sec,
  COUNTIF(event_name = 'session_start') AS session_starts,
  COUNTIF((SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'session_engaged') = '1') AS events_marked_engaged
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE PARSE_DATE('%Y%m%d', event_date) BETWEEN '2020-12-01' AND '2021-01-26'
  AND PARSE_DATE('%Y%m%d', event_date) != '2020-12-28'
GROUP BY 1, 2
ORDER BY 2, 1 DESC
