"""Checks and charts for the engagement case study.

Reads the query results saved in results/ (each one copied out of BigQuery and
checked against a row count and column total), cross-checks them against each
other, prints the numbers used in the write-up and draws the charts.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

ROOT = Path(__file__).parent
RES = ROOT / "results"
OUT = ROOT / "charts"
OUT.mkdir(exist_ok=True)

monthly = pd.read_csv(RES / "03_monthly_by_device_and_user_type.csv")
daily = pd.read_csv(RES / "04_daily_trend.csv", parse_dates=["session_day"])
tracking = pd.read_csv(RES / "05_engagement_tracking_daily.csv", parse_dates=["day"])
device = pd.read_csv(RES / "06_before_after_by_device.csv")

# ---------- 1. The copied results match what BigQuery returned ----------
# Totals of every numeric column, as shown by the console next to each result.
assert len(monthly) == 27 and monthly.iloc[:, 3:].values.sum() == 27_649_391
assert len(daily) == 92 and daily.iloc[:, 1:].values.sum() == 27_539_200
assert len(tracking) == 92 and tracking.iloc[:, 1:].values.sum() == 30_174_246
assert len(device) == 6 and device.iloc[:, 2:].values.sum() == 18_410_846

# ---------- 2. The queries agree with each other ----------
daily["month"] = daily.session_day.dt.strftime("%Y-%m")
by_month_daily = daily.groupby("month")[["sessions", "engaged_sessions", "page_views"]].sum()
by_month_cube = monthly.groupby("month")[["sessions", "engaged_sessions", "page_views"]].sum()
assert (by_month_daily == by_month_cube).all().all(), "daily and monthly session tables disagree"

# Session-level page views (after removing duplicates) should equal raw page_view events,
# because the checks found no duplicate events and no events without a session id.
assert daily.page_views.sum() == tracking.page_views.sum()
print("All cross-checks passed.\n")

# ---------- 3. Headline numbers ----------
m = monthly.groupby("month").sum(numeric_only=True)
m["engaged_rate"] = m.engaged_sessions / m.sessions
m["engagement_sec_per_session"] = m.engagement_sec / m.sessions
m["page_views_per_session"] = m.page_views / m.sessions
m["purchase_rate"] = m.purchase_sessions / m.sessions
ret = monthly[monthly.user_type == "returning"].groupby("month").sessions.sum()
new = monthly[monthly.user_type == "new"].groupby("month").sessions.sum()
m["returning_sessions"] = ret
m["new_sessions"] = new
print(m[["sessions", "new_sessions", "returning_sessions", "engaged_rate",
         "engagement_sec_per_session", "page_views_per_session", "purchase_rate"]].round(4).to_string())


def change(col):
    return m.loc["2021-01", col] / m.loc["2020-12", col] - 1


print("\nJanuary against December:")
for col in ["sessions", "new_sessions", "returning_sessions", "engagement_sec_per_session",
            "page_views_per_session", "engaged_rate", "purchase_rate"]:
    print(f"  {col:28s} {change(col):+.1%}")

rd = monthly[monthly.user_type == "returning"].pivot_table(index="device", columns="month", values="sessions", aggfunc="sum")
print("\nReturning sessions by device, Jan vs Dec:")
print((rd["2021-01"] / rd["2020-12"] - 1).round(3).to_string())

# Tracking: user_engagement events per page view, before and after the break.
tracking["ue_per_pv"] = tracking.user_engagement_events / tracking.page_views
tracking["sec_per_pv"] = tracking.engagement_sec / tracking.page_views
tracking["sec_per_ue"] = tracking.engagement_sec / tracking.user_engagement_events
before = tracking[(tracking.day >= "2020-12-01") & (tracking.day <= "2020-12-27")]
after = tracking[(tracking.day >= "2020-12-29") & (tracking.day <= "2021-01-26")]


def ratio(df, a, b):
    return df[a].sum() / df[b].sum()


print("\nTracking, 1-27 Dec vs 29 Dec - 26 Jan:")
for a, b, label in [("user_engagement_events", "page_views", "user_engagement events per page view"),
                    ("engagement_sec", "user_engagement_events", "engagement seconds per user_engagement event"),
                    ("engagement_sec", "page_views", "engagement seconds per page view")]:
    print(f"  {label:46s} {ratio(before, a, b):.3f} -> {ratio(after, a, b):.3f}")

device["ue_per_pv"] = device.user_engagement_events / device.page_views
device["pv_per_session"] = device.page_views / device.session_starts
print("\nBy device:")
print(device[["period", "device", "ue_per_pv", "pv_per_session"]].round(3).to_string(index=False))

# Rough correction: if user_engagement had kept firing at the 1-27 Dec rate per page view,
# January engagement time per session would have been about this much.
scale = ratio(before, "user_engagement_events", "page_views") / ratio(after, "user_engagement_events", "page_views")
jan_adj = m.loc["2021-01", "engagement_sec_per_session"] * scale
print(f"\nJanuary engagement per session: reported {m.loc['2021-01', 'engagement_sec_per_session']:.1f}s, "
      f"adjusted for the tracking change about {jan_adj:.0f}s (December {m.loc['2020-12', 'engagement_sec_per_session']:.1f}s)")

# ---------- 4. Charts ----------
INK, ACCENT, GREY = "#1F2A36", "#C8553D", "#9AA5B1"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": GREY, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK})
BREAK = pd.Timestamp("2020-12-28")

# Chart 1: the break, in two panels sharing a date axis (no second y-axis).
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
d = daily.copy()
d["sec_per_pv"] = d.engagement_sec / d.page_views
d["pv_per_session"] = d.page_views / d.sessions
a1.plot(d.session_day, d.sec_per_pv, color=INK, lw=2)
a1.set_ylabel("Engagement seconds\nper page view")
a1.set_title("Engagement time per page view stepped down on 28 Dec and stayed down", loc="left", fontsize=12, color=INK)
a2.plot(d.session_day, d.pv_per_session, color=INK, lw=2)
a2.set_ylabel("Page views\nper session")
a2.set_ylim(0, d.pv_per_session.max() * 1.15)
a1.set_ylim(0, d.sec_per_pv.max() * 1.15)
for ax in (a1, a2):
    ax.axvline(BREAK, color=ACCENT, lw=1.5, ls="--")
    ax.grid(axis="y", color="#E5E9ED", lw=0.8)
a1.text(BREAK + pd.Timedelta(days=1), a1.get_ylim()[1] * 0.92, "Tracking change", color=ACCENT)
a2.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
fig.tight_layout()
fig.savefig(OUT / "1_engagement_vs_page_views.png", dpi=160)
plt.close(fig)

# Chart 2: what changed in tracking.
fig, ax = plt.subplots(figsize=(9, 3.6))
ax.plot(tracking.day, tracking.ue_per_pv, color=INK, lw=2)
ax.axvline(BREAK, color=ACCENT, lw=1.5, ls="--")
ax.set_ylim(0, 1)
ax.set_ylabel("user_engagement events\nper page view")
ax.set_title("From 28 Dec, about 30% fewer user_engagement events per page view", loc="left", fontsize=12, color=INK)
ax.grid(axis="y", color="#E5E9ED", lw=0.8)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
fig.tight_layout()
fig.savefig(OUT / "2_user_engagement_events_per_page_view.png", dpi=160)
plt.close(fig)

# Chart 3: same drop on every device.
fig, ax = plt.subplots(figsize=(7, 3.4))
devs = ["desktop", "mobile", "tablet"]
x = range(len(devs))
b = device[device.period == "before"].set_index("device").loc[devs, "ue_per_pv"]
a = device[device.period == "after"].set_index("device").loc[devs, "ue_per_pv"]
ax.bar([i - 0.2 for i in x], b, width=0.38, color=GREY, label="1-27 Dec")
ax.bar([i + 0.2 for i in x], a, width=0.38, color=INK, label="29 Dec - 26 Jan")
for i, (vb, va) in enumerate(zip(b, a)):
    ax.text(i - 0.2, vb + 0.02, f"{vb:.2f}", ha="center", color=INK, fontsize=9)
    ax.text(i + 0.2, va + 0.02, f"{va:.2f}", ha="center", color=INK, fontsize=9)
ax.set_xticks(list(x), [s.capitalize() for s in devs])
ax.set_ylim(0, 1)
ax.set_ylabel("user_engagement events\nper page view")
ax.set_title("Every device dropped by the same amount", loc="left", fontsize=12, color=INK)
ax.legend(frameon=False, loc="upper right")
fig.tight_layout()
fig.savefig(OUT / "3_drop_by_device.png", dpi=160)
plt.close(fig)

# Chart 4: what really changed, January against December (tracking-proof measures only).
rows = [("Sessions", change("sessions")), ("New-user sessions", change("new_sessions")),
        ("Returning-user sessions", change("returning_sessions")),
        ("Page views per session", change("page_views_per_session")),
        ("Purchase rate", change("purchase_rate"))]
fig, ax = plt.subplots(figsize=(9, 3.6))
labels, vals = zip(*rows)
ys = list(range(len(rows)))[::-1]
ax.barh(ys, vals, color=[ACCENT if v < -0.2 else INK for v in vals], height=0.55)
for y, v in zip(ys, vals):
    ax.text(v + (0.01 if v >= 0 else -0.01), y, f"{v:+.0%}", va="center", ha="left" if v >= 0 else "right", color=INK)
ax.set_yticks(ys, labels)
ax.axvline(0, color=GREY, lw=1)
ax.set_xlim(-0.6, 0.15)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
ax.set_title("January vs December, on measures the tracking change didn't touch", loc="left", fontsize=12, color=INK)
fig.tight_layout()
fig.savefig(OUT / "4_real_changes_jan_vs_dec.png", dpi=160)
plt.close(fig)
print("\nCharts written to", OUT)
