"""
joinmyband.py - reads public ads from Join My Band (joinmyband.co.uk).

How the site is laid out:
  - Each area has a listing page, e.g. /classifieds/london-f14.html, showing
    the latest ~40 ads: title, place, a short snippet and the date posted.
  - Each ad has its own page, e.g. .../guitarist-wanted-t1594510.html, with
    the full text inside <p class="body"> ... </p>.
The number after "-t" (1594510) is the ad's unique ID; we use it in seen.json.

We only read public pages, never log in, use a normal browser user-agent,
and pause a couple of seconds between requests to be polite.
"""

import html
import re
import time
import urllib.request
from datetime import datetime

SOURCE_NAME = "Join My Band"
BASE = "https://www.joinmyband.co.uk/classifieds/"

# The areas we check. Middlesex covers a lot of outer North-West London.
REGIONS = [
    ("London", "london-f14.html"),
    ("Hertfordshire", "hertfordshire-f114.html"),
    ("Middlesex", "middlesex-f121.html"),
]

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
PAUSE_SECONDS = 2


def fetch(url):
    """Download one web page and return its HTML as text."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def html_to_text(fragment):
    """Turn a bit of HTML into plain text (line breaks kept, tags removed)."""
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.IGNORECASE)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return html.unescape(fragment).strip()


def parse_date(text):
    """'Thursday 10 Dec 2026, 7:35pm'  ->  '2026-12-10'. Unknown -> ''."""
    try:
        return datetime.strptime(text.strip(), "%A %d %b %Y, %I:%M%p").date().isoformat()
    except ValueError:
        return ""


# Patterns for pulling bits out of one ad "row" on a listing page.
ROW_TITLE = re.compile(
    r'<p class="title">.*?<a href="([^"]*-t(\d+)\.html)">(.*?)</a>\s*'
    r'(?:<span>\((.*?)\)</span>)?',
    re.DOTALL,
)
ROW_DATE = re.compile(r'fa-clock"></i>\s*(.*?)\s+by\s', re.DOTALL)
AD_BODY = re.compile(r'<p class="body">(.*?)</p>', re.DOTALL)
# The ad page's heading has the full title (listing titles get cut short).
AD_TITLE = re.compile(r'<h1 class="post[^"]*">(.*?)(?:<span class="location">|</h1>)', re.DOTALL)
FEATURED_LABEL = re.compile(r'<div class="fea-lab">.*?</div>', re.DOTALL)


def parse_listing(page_html, region):
    """Return a list of ads (dicts) found on one listing page."""
    ads = []
    # Every ad sits in its own <div class="topic-row ...">, so split on that.
    for chunk in page_html.split('<div class="topic-row')[1:]:
        title_match = ROW_TITLE.search(chunk)
        if not title_match:
            continue  # empty spacer rows / headers
        href, ad_id, title, place = title_match.groups()
        date_match = ROW_DATE.search(chunk)
        place = html_to_text(place or "")
        ads.append({
            "id": f"jmb-{ad_id}",
            "url": BASE + href.split("/")[-1],
            "title": html_to_text(title),
            # e.g. "Hillingdon, London" - the region helps the location rules
            "location": f"{place}, {region}" if place else region,
            "place": place or region,
            "posted": parse_date(date_match.group(1)) if date_match else "",
            "source": SOURCE_NAME,
        })
    return ads


def list_ads():
    """Fetch each area's listing page once.

    Returns (ads, problems). 'problems' is a list of short messages for any
    area that couldn't be reached. One broken area doesn't stop the others.
    """
    ads, problems, seen_ids = [], [], set()
    for i, (region, page) in enumerate(REGIONS):
        if i:
            time.sleep(PAUSE_SECONDS)
        try:
            for ad in parse_listing(fetch(BASE + page), region):
                if ad["id"] not in seen_ids:  # same ad can appear in 2 areas
                    seen_ids.add(ad["id"])
                    ads.append(ad)
        except Exception as error:  # network error, blocked, site changed...
            problems.append(f"{region} page failed ({error})")
    return ads, problems


def fetch_details(ad):
    """Download one ad's own page. Returns (full_title, full_text).

    If the page layout isn't what we expect, falls back to the listing title
    and an empty body rather than crashing.
    """
    time.sleep(PAUSE_SECONDS)
    page_html = fetch(ad["url"])
    body = AD_BODY.search(page_html)
    title = AD_TITLE.search(page_html)
    full_title = html_to_text(FEATURED_LABEL.sub("", title.group(1))) if title else ""
    return (full_title or ad["title"]), (html_to_text(body.group(1)) if body else "")
