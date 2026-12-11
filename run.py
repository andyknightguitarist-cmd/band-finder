"""
run.py - the main script. GitHub Actions runs this once a day.

Step by step it:
  1. Loads seen.json (every ad ID we've already looked at).
  2. Gets the latest ads from Join My Band.
  3. For each ad we haven't seen: reads the full ad and runs the filters.
  4. Adds today's kept ads to results.json (keeping the last 14 days).
  5. Rebuilds index.html from results.json.
  6. Sends one ntfy ping to your phone if anything new was found.
  7. Saves seen.json so tomorrow we skip everything we've already checked.

Try it on your Mac (no phone ping unless NTFY_TOPIC is set):
    python3 run.py --out /some/test/folder
"""

import argparse
import hashlib
import json
import os
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import joinmyband
import page
from filters import SEARCHES, SHORT_NAMES, classify, clean_snippet

KEEP_DAYS = 14
# Safety limit: the first run sees ~100 unseen ads. Read at most this many ad
# pages per run (2 seconds apart); any left over are picked up next time.
MAX_AD_PAGES_PER_RUN = 120
UK = ZoneInfo("Europe/London")


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def results_page_url():
    """Where GitHub Pages publishes index.html, worked out from the repo name."""
    if os.environ.get("PAGES_URL"):
        return os.environ["PAGES_URL"]
    repo = os.environ.get("GITHUB_REPOSITORY")  # e.g. "someone/band-finder"
    if repo:
        owner, name = repo.split("/")
        return f"https://{owner}.github.io/{name}/"
    return ""


def ping_message(ads):
    """e.g. '🎸 3 new: 2 R&B/Funk, 1 Function' (an ad with 2 tags counts in both)."""
    counts = [f"{sum(g in ad['tags'] for ad in ads)} {SHORT_NAMES[g]}" for g in SEARCHES]
    counts = [c for c in counts if not c.startswith("0 ")]
    return f"🎸 {len(ads)} new: " + ", ".join(counts)


def send_ping(message):
    """Send the message to ntfy. The topic only ever comes from the secret."""
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        print(f"(NTFY_TOPIC not set, so no ping sent. It would say: {message})")
        return
    headers = {"Title": "Band-Finder", "Tags": "guitar"}
    if results_page_url():
        headers["Click"] = results_page_url()  # tapping the ping opens the page
    request = urllib.request.Request(
        f"https://ntfy.sh/{topic}", data=message.encode("utf-8"), headers=headers
    )
    try:
        urllib.request.urlopen(request, timeout=30).close()
        print("Phone ping sent.")
    except Exception as error:  # a failed ping must not lose today's results
        print(f"Couldn't send phone ping: {error}")


def fingerprint_of(title, body):
    """A short code that's the same for two ads with the same words.

    Lower-cased and with spaces squashed, so small differences don't matter.
    """
    words = " ".join(f"{title} {body[:300]}".lower().split())
    return "fp-" + hashlib.sha1(words.encode("utf-8")).hexdigest()[:12]


def check_join_my_band(seen):
    """Return (kept_ads, problems) for Join My Band. Never raises."""
    kept, problems = [], []
    try:
        listing, problems = joinmyband.list_ads()
    except Exception as error:
        return [], [f"{joinmyband.SOURCE_NAME}: couldn't reach today ({error})"]
    problems = [f"{joinmyband.SOURCE_NAME}: {p}" for p in problems]
    if not listing:
        return [], [f"{joinmyband.SOURCE_NAME}: couldn't reach today"] + problems

    new_ads = [ad for ad in listing if ad["id"] not in seen]
    print(f"Join My Band: {len(listing)} ads listed, {len(new_ads)} not seen before.")
    for ad in new_ads[:MAX_AD_PAGES_PER_RUN]:
        try:
            ad["title"], body = joinmyband.fetch_details(ad)
        except Exception as error:
            # Not marked as seen, so we'll try this ad again next run.
            problems.append(f"{joinmyband.SOURCE_NAME}: couldn't open one ad ({error})")
            continue
        seen.add(ad["id"])  # checked: never look at it again, kept or not
        # People often repost the same ad (new ID, same words). A "fingerprint"
        # of the title + text lets us spot repeats and skip them.
        fingerprint = fingerprint_of(ad["title"], body)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        verdict = classify(ad["title"], body, ad["location"])
        if verdict:
            ad.update(verdict)
            ad["snippet"] = clean_snippet(body or ad["title"])
            kept.append(ad)
            print(f"  KEEP {ad['tags']} {ad['title']}")
    return kept, problems


def main():
    parser = argparse.ArgumentParser(description="Find guitarist-wanted ads.")
    parser.add_argument("--out", default=".", help="folder for seen.json, results.json, index.html")
    folder = Path(parser.parse_args().out)
    folder.mkdir(parents=True, exist_ok=True)

    seen_file, results_file = folder / "seen.json", folder / "results.json"
    seen = set(load_json(seen_file, []))
    runs = load_json(results_file, [])

    kept, problems = check_join_my_band(seen)

    now = datetime.now(UK)
    runs.insert(0, {"time": now.isoformat(timespec="seconds"), "ads": kept, "problems": problems})
    cutoff = now - timedelta(days=KEEP_DAYS)
    runs = [r for r in runs if datetime.fromisoformat(r["time"]) >= cutoff]

    # Save everything before pinging, so the page is ready when you tap it.
    save_json(results_file, runs)
    (folder / "index.html").write_text(page.build(runs), encoding="utf-8")
    save_json(seen_file, sorted(seen))

    for problem in problems:
        print("Problem:", problem)
    print(f"Done: {len(kept)} new ads kept.")
    if kept:
        send_ping(ping_message(kept))


if __name__ == "__main__":
    main()
