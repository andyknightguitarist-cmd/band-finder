"""
filters.py - the "rules" part of Band-Finder (Phase 1: keywords only).

Given the text of one ad, these functions answer:
  - Is it about a guitarist being WANTED (not available)?
  - Which of the three searches does it match?
  - Is it a priority ad (gigging/paid) or a low one (jam only)?
  - Is it near N20, somewhere else in London, or too far away?

Everything here is plain text matching with "regular expressions" (regex).
A regex is a small pattern language for finding words in text.
For example  r"\bfunk"  means "the word funk, starting at a word boundary",
so it matches "funk" and "funky" but not "skunk".
"""

import re


def _pattern(words):
    """Turn a list of regex snippets into one case-insensitive pattern.

    Each snippet must start and end on a word boundary (\b), so "dep"
    matches "dep" but not "depends".
    """
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.IGNORECASE)


# --- 1. The three style buckets -------------------------------------------------
# Regex reminders: "[- ]?" = an optional hyphen or space, so "neo[- ]?soul"
# matches "neo soul", "neo-soul" and "neosoul". "r\s?&\s?b" = "R&B" or "R & B".
RNB = "R&B, Neo-Soul, Funk & Hip-Hop"
BLUES = "Blues & Motown"
FUNCTION = "Function"
# Short names for the little tags on the page and for the phone ping.
SHORT_NAMES = {RNB: "R&B/Funk", BLUES: "Blues/Motown", FUNCTION: "Function"}

# Bucket 1 words.
RNB_WORDS = _pattern([
    r"r\s?&\s?b", r"r ?n ?b", r"neo[- ]?soul", r"nu[- ]?soul", r"modern soul",
    r"contemporary soul", r"funk", r"funky", r"hip[- ]?hop", r"rap", r"gospel",
    r"afro[- ]?beats?", r"groove[- ]?based", r"groove bands?",
])
# Bucket 2 words. Plain "soul" lives here (classic soul).
BLUES_WORDS = _pattern([
    r"blues", r"bluesy", r"motown", r"stax", r"soul", r"classic soul",
    r"northern soul", r"old[- ]?school soul", r"60s soul", r"sixties soul",
])
# "Classic R&B" phrases belong to bucket 2, NOT bucket 1, so they are blanked
# out before bucket 1 is checked (otherwise "R&B" inside them would match).
CLASSIC_RNB = _pattern([
    r"old[- ]?school r\s?&\s?b", r"classic r\s?&\s?b", r"60s r\s?&\s?b",
    r"rhythm (?:and|&) blues",
])
# Modern soul phrases belong to bucket 1, so they are blanked out before
# bucket 2 is checked (otherwise "soul" inside "neo-soul" would match).
MODERN_SOUL = _pattern([
    r"neo[- ]?soul", r"nu[- ]?soul", r"modern soul", r"contemporary soul",
])
# Bucket 3 words.
FUNCTION_WORDS = _pattern([
    r"function bands?", r"functions", r"wedding bands?", r"weddings?",
    r"corporate", r"party bands?", r"covers? bands?", r"events?",
    r"deps?", r"deputy",
])

# Blues rock: any ad with one of these is dropped completely...
BLUES_ROCK = _pattern([
    r"blues[- /]?rock", r"hard blues", r"heavy blues",
    # Same thing written differently: "rock/blues", "blues & rock", "rock and blues"
    r"rock[- /]blues", r"blues (?:and|&|n) rock", r"rock (?:and|&|n) blues",
])
# ...UNLESS it clearly describes a separate project. Then it can still go in a
# bucket, but only through Motown/soul/funk/R&B/function words, never "blues".
SEPARATE_PROJECT = _pattern([
    r"separate project", r"second project", r"side project", r"another project",
    r"different project", r"separate band", r"second band", r"another band",
])
PLAIN_BLUES = _pattern([r"blues", r"bluesy"])

# Names that contain a style word but aren't a style, e.g. "The Blues Brothers"
# in a list of influences. These are blanked out before any bucket is checked.
IGNORED_NAMES = _pattern([r"(?:the )?blues brothers"])

SEARCHES = [RNB, BLUES, FUNCTION]  # order = order on the results page

# --- 2. Must be about a guitar player ------------------------------------------
# No \b at the end so "guitar" also matches "guitarist" and "guitars".
GUITAR = re.compile(r"\bguitar", re.IGNORECASE)
# "Bass guitarist wanted" is not for us, so bass guitar is removed first.
BASS_GUITAR = re.compile(r"\bbass[- ]?guitar\w*", re.IGNORECASE)

# --- 3. Throw out "available" ads, lessons, gear for sale etc. ----------------
# Note: plain "available for" is NOT here, because real band ads often say
# "must be available for weekend gigs". Only phrases a player would use about
# themselves are listed.
NOT_WANTED = _pattern([
    r"guitarist available", r"available to join", r"available for hire",
    r"for hire", r"looking for a band", r"looking for band", r"seeking a band",
    r"seeking band", r"band to join", r"guitarist looking to join",
    r"lessons", r"tuition", r"rehearsal space", r"studio hire", r"for sale",
])

# --- 4. Priority boost and "low" markers --------------------------------------
BOOST = _pattern([
    r"gigs", r"gigging", r"paid", r"established", r"residency",
    r"set ?list", r"booked",
])
LOW = _pattern([r"just for fun", r"jam only", r"beginners?", r"no gigs"])

# --- 5. Location ---------------------------------------------------------------
NEAR = _pattern([
    r"whetstone", r"n20", r"barnet", r"finchley", r"north finchley",
    r"east finchley", r"enfield", r"muswell hill", r"wood green", r"southgate",
    r"mill hill", r"highgate", r"camden", r"tottenham", r"hendon", r"edgware",
    r"crouch end", r"islington", r"north london",
    # South/West Herts towns on the border, an easy trip from N20
    r"potters bar", r"boreham ?wood", r"radlett", r"watford", r"st\.? albans",
    r"elstree", r"bushey", r"welwyn garden city",
])
# Herts towns further out. These are kept but always get "⚠️ long trip",
# even if the ad text happens to mention a near place.
FAR_HERTS = _pattern([
    r"stevenage", r"baldock", r"hitchin", r"letchworth", r"royston",
    r"hertford", r"ware", r"bishop'?s stortford", r"hemel( hempstead)?",
    r"tring", r"berkhamsted", r"harpenden", r"hatfield", r"welwyn",
])
# Places that are clearly NOT London or Herts. If an ad's location names one
# of these and doesn't also mention London/Herts, it is thrown out.
OUTSIDE = _pattern([
    r"surrey", r"kent", r"essex", r"sussex", r"brighton", r"berkshire",
    r"reading", r"buckinghamshire", r"bedfordshire", r"luton",
    r"cambridge\w*", r"oxford\w*", r"birmingham", r"manchester", r"bristol",
    r"leeds", r"liverpool", r"sheffield", r"nottingham", r"wales", r"scotland",
])
LONDONISH = _pattern([r"london", r"middlesex", r"hertfordshire", r"herts"])


# Lots of ads for drummers or singers say "we have a guitarist", so a mention
# of guitar only counts if it isn't about a guitarist the band ALREADY has.
# [^.!?\n]{0,40} means "up to 40 characters, without crossing into a new sentence".
ASKS_FOR_GUITAR = re.compile(
    r"\b(?:looking for|seeking|seeks|searching for|need|needs|needed|want|wanted|"
    r"require|required|after)\b[^.!?\n]{0,40}\bguitar"
    r"|\bguitar\w*[^.!?\n]{0,20}\b(?:wanted|needed|required)\b",
    re.IGNORECASE,
)
# Words that, shortly before "guitar", mean the band already has one.
ALREADY_HAVE = re.compile(
    r"\b(?:we have|we've got|have got|has|have|had|our|we are|we're|i am|i'm|"
    r"i play|currently|already|existing|plus)\b",
    re.IGNORECASE,
)
# A title asking for a different instrument ("Drummer wanted") and not guitar.
OTHER_INSTRUMENT_TITLE = _pattern([
    r"drummer", r"drums", r"bass", r"bassist", r"singer", r"vocalist", r"vocals",
    r"frontman", r"frontwoman", r"keys", r"keyboard\w*", r"synth", r"pianist",
    r"sax\w*", r"trumpet\w*", r"horns?", r"producer", r"lyricist", r"dj",
])


def body_wants_guitar(body):
    """True if the text asks for a guitarist, or mentions one it doesn't already have."""
    if ASKS_FOR_GUITAR.search(body):
        return True
    for match in GUITAR.finditer(body):
        # Look at the bit of the same sentence just before the word "guitar".
        before = re.split(r"[.!?\n]", body[max(0, match.start() - 40):match.start()])[-1]
        if not ALREADY_HAVE.search(before):
            return True
    return False
# Titles like "Acoustic guitarist looking for duo" are players advertising
# themselves, not bands looking for one.
PLAYER_ADVERT_TITLE = re.compile(
    r"^\W*(?:(?:experienced|lead|rhythm|acoustic|electric|session|blues|funk|soul|"
    r"jazz|pro|professional)\s+)*guitarist\s+(?:looking|seeking|seeks|available)",
    re.IGNORECASE,
)


def is_wanted_guitar_ad(title, body):
    """True if the ad is asking FOR a guitar player (not offering one)."""
    title_ok = BASS_GUITAR.sub(" ", title)
    body_ok = BASS_GUITAR.sub(" ", body)
    if GUITAR.search(title_ok):
        pass  # guitar in the title: definitely about guitar
    elif OTHER_INSTRUMENT_TITLE.search(title_ok):
        return False  # "Drummer wanted" etc.
    elif not body_wants_guitar(body_ok):
        return False
    if PLAYER_ADVERT_TITLE.search(title) or NOT_WANTED.search(f"{title}\n{body}"):
        return False
    return True


def matching_searches(text):
    """Return every bucket this ad belongs in, e.g. [RNB, FUNCTION].

    An empty list means "no bucket", so the ad is thrown out.
    """
    text = IGNORED_NAMES.sub(" ", text)
    blues_word_counts = True
    if BLUES_ROCK.search(text):
        if not SEPARATE_PROJECT.search(text):
            return []  # blues rock: drop the whole ad
        # A separate project is mentioned: ignore the blues-rock part and
        # don't let the word "blues" put it in the Blues & Motown bucket.
        text = BLUES_ROCK.sub(" ", text)
        blues_word_counts = False

    buckets = []
    if RNB_WORDS.search(CLASSIC_RNB.sub(" ", text)):
        buckets.append(RNB)

    blues_text = MODERN_SOUL.sub(" ", text)
    classic_rnb = CLASSIC_RNB.search(blues_text)  # checked before "blues" is removed
    if not blues_word_counts:
        blues_text = PLAIN_BLUES.sub(" ", blues_text)
    if classic_rnb or BLUES_WORDS.search(blues_text):
        buckets.append(BLUES)

    if FUNCTION_WORDS.search(text):
        buckets.append(FUNCTION)
    return buckets


def priority(text):
    """'high' if it sounds like a gigging/paid band, 'low' if casual, else 'normal'.

    'Low' wins over 'high', because "no gigs" contains the word "gigs".
    """
    if LOW.search(text):
        return "low"
    if BOOST.search(text):
        return "high"
    return "normal"


def location_status(location, full_text):
    """Decide how far away an ad is.

    location  - the short place name the site shows, plus the region
                the ad was posted in (e.g. "Hillingdon, London").
    full_text - title + body, used as a fallback ("based in Finchley").

    Returns "near", "long trip", or "too far".
    """
    if NEAR.search(location):
        return "near"
    if FAR_HERTS.search(location):
        return "long trip"  # e.g. Stevenage: kept, but flagged
    if LONDONISH.search(location):
        # A London ad that doesn't name a near place. Give it one more chance:
        # maybe the body says e.g. "rehearsing in Finchley".
        return "near" if NEAR.search(full_text) else "long trip"
    if OUTSIDE.search(location):
        return "too far"
    # Unknown place name but posted in a London-area section: keep, but flag.
    return "long trip"


def classify(title, body, location):
    """Run every rule on one ad.

    Returns None if the ad should be thrown out, otherwise a small dict:
      {"tags": [...], "priority": "...", "long_trip": True/False}
    """
    text = f"{title}\n{body}"
    if not is_wanted_guitar_ad(title, body):
        return None
    tags = matching_searches(text)
    if not tags:
        return None
    where = location_status(location, text)
    if where == "too far":
        return None
    return {
        "tags": tags,
        "priority": priority(text),
        "long_trip": where == "long trip",
    }


# --- Privacy: strip contact details before anything is published ---------------
EMAIL = re.compile(r"\S+@\S+")
URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
# 9+ digits, allowing spaces, dashes, brackets and a leading + (phone numbers)
PHONE = re.compile(r"\+?\(?\d[\d\s().-]{7,}\d")
HANDLE = re.compile(r"(?<!\w)@\w[\w.]*")  # social media handles like @someband


def clean_snippet(text, length=200):
    """Make a short, public-safe preview: no emails, links, handles or phone numbers."""
    text = EMAIL.sub("[email removed]", text)
    text = URL.sub("[link removed]", text)
    text = HANDLE.sub("[handle removed]", text)
    text = PHONE.sub("[number removed]", text)
    text = " ".join(text.split())  # squash newlines and double spaces
    if len(text) > length:
        text = text[:length].rsplit(" ", 1)[0] + "…"
    return text
