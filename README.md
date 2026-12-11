# band-finder
Daily finder for guitarist-wanted ads around North London. See [SPEC.md](SPEC.md) for the full plan.

**Status: Phase 1** (Join My Band → keyword filter → `seen.json` → ntfy ping → `index.html`).

## The files

| File | What it does |
|---|---|
| `run.py` | The main script: runs every step in order. |
| `joinmyband.py` | Reads the public London, Hertfordshire and Middlesex listings on Join My Band. |
| `filters.py` | The keyword rules: guitar wanted? which search? priority? how far away? |
| `page.py` | Builds the phone-friendly `index.html`. |
| `test_filters.py` | Quick checks for the rules. Run with `python3 -m unittest -v`. |
| `.github/workflows/band-finder.yml` | Tells GitHub to run it daily at 18:30 UTC, plus a "Run workflow" button. |
| `seen.json`, `results.json`, `index.html` | Created by the first run and updated after each one. Don't edit them by hand. |

## One-time setup on GitHub

1. **Secret:** Settings → Secrets and variables → Actions → `NTFY_TOPIC` (already done).
2. **Results page:** Settings → Pages → Source: *Deploy from a branch* → Branch: `main`, folder `/ (root)` → Save.
   The page then appears at `https://<your-username>.github.io/band-finder/`.
3. **Run it:** Actions tab → *Band-Finder* → *Run workflow*.

## Trying it on your Mac

```bash
python3 run.py --out /tmp/band-finder-test
```

This writes its files to a test folder so the real `seen.json` isn't touched. No phone ping is sent unless `NTFY_TOPIC` is set.
