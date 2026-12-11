"""
page.py - builds index.html, the phone-friendly results page.

It takes the list of runs saved in results.json (newest first) and turns
them into one plain HTML page. No JavaScript, no frameworks.
Everything taken from an ad is "escaped" with html.escape, so text in an ad
can never break the page or inject code into it.
"""

from datetime import datetime
from html import escape

from filters import SEARCHES, SHORT_NAMES

GROUP_ORDER = SEARCHES  # R&B/Funk, Blues & Motown, Function
PRIORITY_ORDER = {"high": 0, "normal": 1, "low": 2}

STYLE = """
body { font-family: -apple-system, system-ui, sans-serif; font-size: 18px;
       line-height: 1.45; margin: 0 auto; max-width: 720px; padding: 16px;
       color: #1a1a1a; background: #fafafa; }
h1 { font-size: 26px; margin: 8px 0 4px; }
.sub { color: #666; margin: 0 0 20px; }
.run { margin-bottom: 36px; }
.run > h2 { font-size: 21px; border-bottom: 2px solid #ddd; padding-bottom: 6px; }
h3 { font-size: 19px; margin: 22px 0 8px; color: #444; }
.ad { background: #fff; border: 1px solid #e2e2e2; border-radius: 10px;
      padding: 12px 14px; margin: 0 0 12px; }
.ad a.title { font-size: 19px; font-weight: 600; color: #0b57d0;
              text-decoration: none; }
.meta { color: #555; font-size: 16px; margin: 4px 0; }
.snippet { margin: 6px 0 0; display: -webkit-box; -webkit-line-clamp: 2;
           -webkit-box-orient: vertical; overflow: hidden; }
.tag { display: inline-block; font-size: 14px; background: #eef2ff;
       color: #3730a3; border-radius: 6px; padding: 1px 7px; margin: 0 4px 4px 0; }
.hot { background: #fff1e6; color: #9a3412; }
.low { opacity: 0.6; }
.empty, .problems { color: #666; }
.problems { font-size: 15px; border-top: 1px dashed #ccc; padding-top: 8px; }
"""


def _when(iso_time):
    """'2026-12-11T18:31:02' -> 'Fri 11 Dec, 18:31'."""
    try:
        return datetime.fromisoformat(iso_time).strftime("%a %d %b, %H:%M")
    except ValueError:
        return iso_time


def _ad_html(ad):
    tags = "".join(f'<span class="tag">{escape(SHORT_NAMES.get(t, t))}</span>' for t in ad["tags"])
    if ad["priority"] == "high":
        tags += '<span class="tag hot">🔥 gigging / paid</span>'
    if ad["priority"] == "low":
        tags += '<span class="tag">casual</span>'
    place = escape(ad["place"]) + (" ⚠️ long trip" if ad["long_trip"] else "")
    try:  # '2026-12-07' -> 'posted Mon 7 Dec'
        posted = "posted " + datetime.fromisoformat(ad["posted"]).strftime("%a %-d %b")
    except ValueError:
        posted = "date unknown"
    css = "ad low" if ad["priority"] == "low" else "ad"
    return (
        f'<div class="{css}">'
        f'<a class="title" href="{escape(ad["url"])}" rel="noopener">{escape(ad["title"])}</a>'
        f'<div>{tags}</div>'
        f'<p class="meta">📍 {place} · {posted} · {escape(ad["source"])}</p>'
        f'<p class="snippet">{escape(ad["snippet"])}</p>'
        f"</div>"
    )


def _run_html(run):
    ads = run["ads"]
    parts = [f'<section class="run"><h2>{escape(_when(run["time"]))} — '
             f'{len(ads)} new</h2>']
    if not ads:
        parts.append('<p class="empty">Nothing new this time.</p>')
    for group in GROUP_ORDER:
        # Each ad is shown once, under the first search it matched;
        # its other searches still appear as tags.
        in_group = [ad for ad in ads if ad["tags"][0] == group]
        if not in_group:
            continue
        in_group.sort(key=lambda ad: PRIORITY_ORDER[ad["priority"]])
        parts.append(f"<h3>{escape(group)} ({len(in_group)})</h3>")
        parts.extend(_ad_html(ad) for ad in in_group)
    if run.get("problems"):
        items = "".join(f"<li>{escape(p)}</li>" for p in run["problems"])
        parts.append(f'<div class="problems">Sources with problems:<ul>{items}</ul></div>')
    parts.append("</section>")
    return "".join(parts)


def build(runs):
    """Return the full index.html text for a list of runs (newest first)."""
    # Always show the latest run (so you can see it ran), but skip older runs
    # that found nothing, to keep the page short.
    shown = runs[:1] + [run for run in runs[1:] if run["ads"]]
    body = "".join(_run_html(run) for run in shown) or '<p class="empty">No runs yet.</p>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Band-Finder</title>
<style>{STYLE}</style>
</head>
<body>
<h1>🎸 Band-Finder</h1>
<p class="sub">New "guitarist wanted" ads around North London. Last 14 days, newest first.</p>
{body}
</body>
</html>
"""
