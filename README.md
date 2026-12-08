# Why did engagement drop in January?

In this project I worked through a question that comes up a lot in data analyst interviews: "Customer engagement went down last month. Find out why." I used Google's public GA4 sample data for the Google Merchandise Store, which covers 1 Nov 2020 to 31 Jan 2021, and ran all the SQL in BigQuery.

## Summary

Engagement time per session fell by 34% from December to January. Most of that drop came from a tracking change, not from users. From 28 Dec the site sent about 30% fewer `user_engagement` events per page view, and this happened on desktop, mobile and tablet on the same day. Page views per session do not depend on that event. They only moved by 1%.

The real decline was in returning visitors. Their sessions fell by 34% and the purchase rate fell by 41%, though some of that is just the end of the holiday shopping season.

![Engagement seconds per page view and page views per session](charts/EngagementVsPageViews.png)

## Data

Source: [GA4 ecommerce sample on BigQuery](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) (`bigquery-public-data.ga4_obfuscated_sample_ecommerce`)

It has 4,295,584 events from 270,154 users over 92 days, and because Google obfuscated it before publishing it, the numbers behave like a real store's data but they aren't the shop's actual sales or traffic.

## Tools

- BigQuery (free sandbox) for the SQL
- Python with pandas and matplotlib for the checks and charts

## Questions before starting

Before writing any SQL I wrote down what I needed to know:

- How is engagement defined? GA4 has an engaged-session rate and engagement time. I used engagement time per session because that is the one that fell. Page views per session was my second measure.
- Which users? All of them, split by device and by new vs returning. A user counts as new if their first visit was in the same month.
- Compared to what? January vs December. December is holiday season, so I kept November in as well.
- Did the product or tracking change? There was no one to ask, so I checked the daily count of every event first.

## Checking the data

The first query (`sql/01_data_checks.sql`) found no events without a user or session id and no duplicate events. Traffic medium was not usable though. 597,482 events are `<Other>` and 313,917 are `(data deleted)`, so I left channels out.

The second query looks at each event per day. A few events were not tracked every day. `view_item_list` only shows up on 33 of the 92 days, `select_item` starts on 23 Nov and `add_to_cart` is missing for most of early November. Because of this I didn't compare shopping funnels with November.

I could not export results straight from the BigQuery console to a file, so I copied each result out and checked it against the row count and column totals. The Python script then checks that the daily and monthly queries agree.

## Process

1. Monthly sessions and engagement by device and user type (`03`)
2. The same numbers per day, to see if the drop was gradual or sudden (`04`)
3. Engagement events per day (`05`)
4. Four weeks before and after 28 Dec, by device (`06`)

## Findings

| | Nov | Dec | Jan |
|---|---|---|---|
| Sessions | 108,401 | 133,351 | 118,377 |
| Returning-user sessions | 12,464 | 11,833 | 7,783 |
| Page views per session | 4.19 | 3.58 | 3.54 |
| Engagement time per session | 88s | 75s | 50s |
| Engaged-session rate | 84% | 88% | 94% |
| Purchase rate | 1.49% | 1.59% | 0.94% |

The odd thing here is that engagement time went down while the engaged-session rate went up. People do not usually change like that overnight. Tracking does.

The daily numbers show it. Between 1 and 27 Dec there were 0.86 `user_engagement` events per page view. From 29 Dec it was 0.60, and the change happened during 28 Dec. Each event still carried about the same amount of time (24.8 seconds before, 24.1 after), so the event was just firing less often.

![user_engagement events per page view](charts/EngagementEventsPerPageView.png)

The drop was the same on every device. If people had really changed how they use the site, for example because of a new mobile layout, I would expect desktop and mobile to move by different amounts and probably on different days.

![Drop by device](charts/DropByDevice.png)

If the event had kept firing at the December rate, January would have been about 70 seconds per session against 75 in December. Only a small dip.

There is also a smaller second change from 22 Jan, where each event carries about 15% less time (24.6 down to 20.8 seconds). It is close to the end of the data so I can't say much about it yet.

The chart below only uses measures the tracking change does not affect.

![January vs December](charts/JanVsDec.png)

## What I would tell the product manager

Most of the January drop in engagement time is a tracking issue. From 28 Dec the site records fewer engagement events per page view on all devices, while page views per session stayed flat. Corrected for this, engagement time per session went from about 75 to 70 seconds.

The bigger change is returning visitors, down 34% on December, and the purchase rate, down 41%. My next steps would be:

1. Ask engineering what changed in the analytics setup on 28 Dec (and around 22 Jan), then fix it or mark it on the dashboards.
2. Until then, report engagement using page views per session, or only compare engagement time from 29 Dec onwards.
3. Compare returning visitors and purchases with January last year to see how much is seasonal. If they are still down, look at email and remarketing before changing the site.

## Limitations

- The data is obfuscated and Google says its internal consistency is limited.
- I cannot see what was released on 28 Dec. The tracking explanation comes from the data and would need engineering to confirm it.
- Three months is not enough to separate seasonality from a real drop.

## Files

- `sql/` the six BigQuery queries, in the order I ran them
- `results/` the query outputs
- `analysis.py` cross-checks the results and draws the charts
- `charts/` the charts used above

## How to run

Run the queries in `sql/` in BigQuery (the free sandbox is enough). Then install pandas and matplotlib and run `python analysis.py`.
