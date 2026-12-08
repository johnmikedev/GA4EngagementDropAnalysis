# Why did engagement drop in January?

A common analyst interview question: "Customer engagement declined last month. Find out why." I worked through it end to end on real data, Google's public GA4 ecommerce sample in BigQuery (the Google Merchandise Store, 1 Nov 2020 to 31 Jan 2021).

It follows the order I'd use in an interview: questions first, then SQL with checks, then a recommendation a product manager can act on.

## The short answer

- **Most of the drop isn't real.** Engagement time per session fell 34% from December to January. But on 28 Dec the site started sending about 30% fewer `user_engagement` events per page view, on desktop, mobile and tablet on the same day. That's the event GA4 uses to record engagement time. Page views per session, which don't depend on it, barely moved (-1%).
- **The real drop is returning visitors and purchases.** Sessions from returning users fell 34% against December and the purchase rate fell 41%. Part of that is the end of holiday shopping, and this sample has no January 2020 to compare with.

![Engagement time per page view against page views per session](charts/1_engagement_vs_page_views.png)

## 1. Questions I'd ask before writing any SQL

| Question | What I went with |
|---|---|
| How are we defining engagement? | GA4 gives two measures: the engaged-session rate and engagement time. I used engagement time per session as the headline, because that's the one that dropped. I added page views per session as a check that doesn't rely on the same tracking. |
| Which customers? | Everyone, split by device and by new vs returning. "New" means the user's first visit was in the same calendar month. |
| Which periods are we comparing? | January against December. December is holiday season, so I kept November in every table as a second baseline. |
| Did anything change in the product or the tracking? | I couldn't ask anyone, so I checked every event's daily counts before trusting any trend. That's where the answer came from. |

## 2. Checking the data

All queries are in [`sql/`](sql) and ran in BigQuery. Their outputs are in [`results/`](results).

**Is the table complete and clean?** (`01_data_checks.sql`)
- 4,295,584 events from 270,154 users over 92 days, with no day missing.
- No events without a user id or session id, and no exact duplicate events.
- Traffic medium is unreliable: 597,482 events are `<Other>` and 313,917 are `(data deleted)`. So I didn't split by channel.

**Was every event tracked every day?** (`02_tracking_changes.sql`)
- `view_item_list` shows up on only 33 of 92 days.
- `select_item` only starts on 23 Nov.
- `add_to_cart` is missing for most of 2 to 15 Nov and 21 to 24 Nov.
- So I didn't compare shopping funnels with November.

**Do the numbers I copied out hold up?** BigQuery's console doesn't export straight to a file here, so I copied each result out and checked it against the console's row count and column totals. `analysis.py` then checks the queries against each other:
- Daily sessions add up to the monthly totals.
- Page views counted per session match the raw `page_view` events.

## 3. Finding the cause

| | Nov | Dec | Jan | Jan vs Dec |
|---|---|---|---|---|
| Sessions | 108,401 | 133,351 | 118,377 | -11% |
| Returning-user sessions | 12,464 | 11,833 | 7,783 | -34% |
| Page views per session | 4.19 | 3.58 | 3.54 | -1% |
| Engagement time per session | 88s | 75s | 50s | -34% |
| Engaged-session rate | 84% | 88% | 94% | +6 points |
| Purchase rate | 1.49% | 1.59% | 0.94% | -41% |

Two engagement measures moved in opposite directions: time went down and the engaged rate went up. People don't change like that, but a change to how they're measured does. So I looked at the tracking day by day (`05_engagement_tracking_daily.sql`):

- From 1 to 27 Dec, there were 0.86 `user_engagement` events per page view. From 29 Dec to 26 Jan, there were 0.60. The switch happened during 28 Dec.
- Each `user_engagement` event still carried about the same time (24.8s before, 24.1s after). What changed is how often the event fires.

![user_engagement events per page view](charts/2_user_engagement_events_per_page_view.png)

The drop is the same on every device (`06_before_after_by_device.sql`). A change in how people use the site would hit devices differently.

![The same drop on desktop, mobile and tablet](charts/3_drop_by_device.png)

If `user_engagement` had kept firing at December's rate, January engagement time would be about 70s per session, against 75s in December. That's a small dip, not a 34% fall.

There's also a second, smaller change from 22 Jan: each `user_engagement` event carries about 15% less time (24.6s down to 20.8s). It's too close to the end of the data to say much, but I'd flag it.

With the tracking problem set aside, these measures show what really changed:

![January against December](charts/4_real_changes_jan_vs_dec.png)

## 4. What I'd tell the product manager

> Engagement time per session fell 34% in January, but most of that is our measurement, not our users. On 28 Dec the site started sending about 30% fewer engagement events per page view, on every device at once. Page views per session, which don't depend on those events, were flat. Corrected for this, January engagement time was about 70s per session against 75s in December.
>
> The real change is in returning visitors: 34% fewer sessions than December, and a 41% lower purchase rate. Some of that is the end of holiday shopping.
>
> Next steps:
> 1. Ask engineering what changed in the analytics tag on 28 Dec (and around 22 Jan), then fix it or mark it on our dashboards.
> 2. Until it's fixed, track engagement with page views per session, or only compare engagement time from 29 Dec onwards.
> 3. Compare returning visitors and purchases with January last year to separate seasonality from a real problem. If they're still down, look at what brings people back (email and remarketing) before changing the site.

## Limits

- Google obfuscated this dataset and [says its internal consistency is somewhat limited](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset). It's real GA4 structure, but not a store's exact numbers.
- I can't see what shipped on 28 Dec. The tracking explanation comes from the pattern in the data and would need engineering to confirm.
- With only three months of data, I can't tell how much of the fall in returning visitors and purchases is seasonal.

## Run it yourself

1. Open BigQuery (the free sandbox works) and run the files in `sql/` in order. The dataset is `bigquery-public-data.ga4_obfuscated_sample_ecommerce`.
2. `pip install pandas matplotlib`, then `python analysis.py` to rerun the checks and redraw the charts from `results/`.
