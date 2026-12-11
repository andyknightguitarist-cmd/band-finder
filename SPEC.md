# SPEC.md: Band-Finder

A small tool that finds **"guitarist wanted"** ads in and around North London once a day, sorts them into three searches, and pings my phone with a link to a simple results page.

> **For Claude Code:** I'm learning to code, so explain what you're doing in plain English as you go. Build **Phase 1 only** first and stop so I can test it before moving on. Keep it simple: no frameworks, no over-engineering.

---

## 1. About me (context for filtering)

- Guitarist, 30 years' experience, based in **N20 (Whetstone), North London**.
- Looking to **replace my current band**: I want serious, gigging, or properly committed projects, not casual jams.
- Covers **and** originals are both fine.
- Can do **1 rehearsal per week**.
- Travel: **45 mins max preferred**. Further away is OK only if it's a strong match.

## 2. The three searches

| # | Name | Match if the ad mentions |
|---|---|---|
| 1 | **R&B/Funk** (R&B, Neo-Soul, Funk & Hip-Hop) | R&B, RnB, neo-soul, neo soul, funk, gospel, hip-hop, hip hop, jazz-funk, afrobeat |
| 2 | **Blues/Motown** (Blues & Motown) | blues, soul, Motown, Stax, old-school R&B, classic soul, northern soul |
| 3 | **Function** | function band, wedding band, corporate, party band, covers band, dep, deputy, events |

- One ad can match **more than one search**. Show it **once**, with all its tags (e.g. `[R&B/Funk] [Blues/Motown]`).
- "soul" on its own counts for Blues/Motown. "neo soul" counts for R&B/Funk only (the "soul" inside it doesn't also count for Blues/Motown).
- **Blues rock is excluded completely**: ads saying blues rock, blues-rock, hard blues or heavy blues are dropped, unless they clearly describe a separate Motown/soul/funk/R&B project.
- Mentions of "(The) Blues Brothers" (e.g. in a list of influences) don't count as a style match.

## 3. Filtering rules (Phase 1 = keywords only, £0)

An ad is **kept** only if ALL of these are true:
1. It mentions **guitar / guitarist / guitar player**.
2. It reads as **"wanted"**, not "available". **Throw it out** if it contains phrases like: `guitarist available`, `available for`, `for hire`, `looking for a band`, `seeking a band`, `band to join`, `lessons`, `tuition`, `rehearsal space`, `studio hire`, `for sale`.
3. It matches **at least one** of the three searches.

**Priority boost** (show these at the top): mentions of `gigs`, `gigging`, `paid`, `established`, `residency`, `set list`, `booked`.
**Bin or mark low**: `just for fun`, `jam only`, `beginner`, `no gigs`.

**Location:**
- **Near** (no flag): Whetstone, N20, Barnet, Finchley, North Finchley, East Finchley, Enfield, Muswell Hill, Wood Green, Southgate, Mill Hill, Highgate, Camden, Tottenham, Potters Bar, Borehamwood, St Albans, Hendon, Edgware, Crouch End, Islington, Hertfordshire, North London.
- **Anywhere else in London**: keep it, but tag it **⚠️ long trip**.
- **Outside London/Herts**: throw it out.

## 4. Sources

Be polite: fetch each source **once per run**, with a normal browser user-agent and a short pause between pages. **Never** log in anywhere, and never touch Facebook.

| Source | Phase | Notes |
|---|---|---|
| Join My Band (joinmyband.co.uk): guitarist wanted, London | **1** | Public listings. **First job: test whether it can be fetched from GitHub Actions.** |
| Gumtree: Musicians Wanted, London | 2 | May block bots. If blocked, **drop it**. I already get Gumtree's own email alerts. |
| The FretBoard (thefretboard.co.uk): band/musician wanted section | 2 | Public forum posts. |
| BandMix UK | 3 | Check whether a London RSS feed actually exists. Mostly "musician available" profiles, so it's low priority. |

If a source fails, **don't crash**. Skip it and mention it at the bottom of the results page ("Join My Band: couldn't reach today").

## 5. How it runs

- **Where:** GitHub Actions (free), **not** on my Mac.
- **When:** once a day at **18:30 UK time**. GitHub's schedule uses UTC, so use `30 18 * * *`. That means 18:30 in winter and 19:30 in summer, which is fine. Also add a **manual "Run now" button** (`workflow_dispatch`) for testing.
- **Language:** Python. Keep it to a few small files and comment everything in plain English.
- **Remembering what I've seen:** store ad IDs/URLs in a `seen.json` file in the repo and commit it back after each run, so I only ever get **new** ads. No database.

## 6. Results

1. **Web page:** a single `index.html` published with **GitHub Pages**.
   - Newest run at the top, grouped by search (R&B/Funk / Blues/Motown / Function).
   - Each ad: title, location (+ ⚠️ if long trip), date posted, source, a 2-line snippet, and a **link to the original ad**.
   - Phone-friendly: big text, simple layout, no clutter.
   - Keep the last **14 days** of results, then drop older ones.
2. **Phone ping** via **ntfy**:
   - Send to the topic stored in a GitHub secret called **`NTFY_TOPIC`**. **Do not** hard-code the topic name anywhere in the code.
   - Message: e.g. `🎸 3 new: 2 R&B/Funk, 1 Function`, with a click-through link to the results page.
   - If there are **0 new ads**, **don't** send anything.

## 7. Privacy and safety

- The repo and the results page will be **public** (needed for free GitHub Pages). So: **no secrets, no personal details, and no phone numbers** copied out of ads. Just link to the original ad.
- The ntfy topic stays in GitHub Secrets only.

## 8. Build phases (do one at a time and stop after each)

- **Phase 1:** Join My Band only → keyword filter → `seen.json` → ntfy ping → basic `index.html`. Run it manually and check it works.
- **Phase 2:** Add Gumtree (if reachable) and The FretBoard.
- **Phase 3 (optional):** Swap keyword sorting for the **Google Gemini free tier** to sort ads more smartly. Key stored as a GitHub secret `GEMINI_API_KEY`. Fall back to keywords if Gemini fails or hits its limit.

## 9. Not in scope (save for later)

Facebook groups, auto-replying to ads, email digests, running on my Mac, a database, user accounts.

## 10. Done means

- Pressing **"Run now"** in GitHub gives me a phone ping (if there's anything new) and an updated results page.
- Running it twice in a row doesn't show the same ad twice.
- A broken source doesn't break the whole run.
