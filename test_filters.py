"""
test_filters.py - quick checks that the keyword rules behave as intended.

Run with:   python3 -m unittest -v
Each test feeds a made-up ad into the filters and checks the answer.
"""

import unittest

from filters import BLUES, FUNCTION, RNB, classify, clean_snippet, matching_searches


def buckets(text):
    """Shortcut: which style buckets does this text land in?"""
    return matching_searches(text)


class StyleBuckets(unittest.TestCase):
    # --- Bucket 1: R&B, Neo-Soul, Funk & Hip-Hop ---
    def test_bucket_1_words(self):
        for text in ["R&B band", "R & B", "RnB singer", "neo-soul act", "neo soul",
                     "funk band", "funky grooves", "hip-hop live band", "hip hop",
                     "groove-based band", "nu soul"]:
            self.assertIn(RNB, buckets(text), text)

    def test_neo_soul_is_not_classic_soul(self):
        # "soul" inside "neo-soul" must not drag it into Blues & Motown.
        self.assertEqual(buckets("Neo-soul project"), [RNB])

    # --- Bucket 2: Blues & Motown ---
    def test_bucket_2_words(self):
        for text in ["blues band", "Motown covers", "Stax and soul", "northern soul",
                     "classic soul", "soul band"]:
            self.assertIn(BLUES, buckets(text), text)

    def test_classic_rnb_is_bucket_2_not_bucket_1(self):
        self.assertEqual(buckets("Old-school R&B revue"), [BLUES])
        self.assertEqual(buckets("60s rhythm and blues"), [BLUES])

    # --- Bucket 3: Function ---
    def test_bucket_3_words(self):
        for text in ["function band", "weddings and corporate", "party band",
                     "covers band", "private events", "dep guitarist", "deputy needed"]:
            self.assertEqual(buckets(text), [FUNCTION], text)

    def test_dep_is_a_whole_word_only(self):
        self.assertEqual(buckets("It depends on the funk"), [RNB])

    # --- Blues rock exclusion ---
    def test_blues_rock_is_dropped_completely(self):
        for text in ["Blues rock band", "blues-rock trio", "hard blues outfit",
                     "heavy blues power trio", "Blues/rock covers band",
                     "rock and blues band", "classic rock/blues"]:
            self.assertEqual(buckets(text), [], text)

    def test_blues_rock_doesnt_leak_into_other_buckets(self):
        # Mentions funk and covers, but it's a blues-rock band: still dropped.
        self.assertEqual(buckets("Blues rock covers band with a bit of funk, weddings too"), [])

    def test_separate_motown_project_survives_without_blues_tag(self):
        text = "We're a blues rock band, and we also have a separate project doing Motown and soul"
        self.assertEqual(buckets(text), [BLUES])  # via Motown/soul, not "blues"

    def test_separate_funk_project_goes_in_bucket_1_only(self):
        text = "Our main band is blues-rock, but this is a side project: funk and R&B"
        self.assertEqual(buckets(text), [RNB])

    def test_separate_project_with_only_blues_is_dropped(self):
        text = "Blues rock band, also starting a second project playing Chicago blues"
        self.assertEqual(buckets(text), [])

    def test_plain_blues_is_still_fine(self):
        self.assertEqual(buckets("Chicago blues and Motown"), [BLUES])

    def test_blues_brothers_mention_is_ignored(self):
        self.assertEqual(buckets("Influences: The Who, The Jam, The Blues Brothers"), [])
        self.assertEqual(buckets("we love Blues Brothers songs"), [])
        # ...but real style words in the same ad still count
        self.assertEqual(buckets("Influences: The Blues Brothers, Motown"), [BLUES])

    def test_rock_alone_matches_nothing(self):
        self.assertEqual(buckets("Classic rock band"), [])


class FullAdRules(unittest.TestCase):
    def test_keeps_a_gigging_funk_band_near_n20(self):
        result = classify("Guitarist wanted", "Established funk band, paid gigs", "Barnet, London")
        self.assertEqual(result["tags"], [RNB])
        self.assertEqual(result["priority"], "high")
        self.assertFalse(result["long_trip"])

    def test_one_ad_can_have_several_tags(self):
        result = classify("Guitar player needed", "Neo soul and Motown covers band", "Camden")
        self.assertEqual(result["tags"], [RNB, BLUES, FUNCTION])

    def test_blues_rock_guitarist_wanted_is_thrown_out(self):
        self.assertIsNone(classify("Guitarist wanted", "Gigging blues rock band", "Barnet"))

    def test_rejects_guitarist_available(self):
        self.assertIsNone(classify("Guitarist available", "Blues player, 20 years", "Finchley"))

    def test_rejects_lessons(self):
        self.assertIsNone(classify("Guitar lessons", "Learn blues guitar", "Barnet"))

    def test_rejects_bass_guitarist_wanted(self):
        self.assertIsNone(classify("Bass guitarist wanted", "Funk band needs bass guitar", "Barnet"))

    def test_rejects_no_matching_style(self):
        self.assertIsNone(classify("Guitarist wanted", "Death metal band", "Camden"))

    def test_drummer_ad_that_mentions_our_guitarist_is_ignored(self):
        self.assertIsNone(classify("Drummer wanted", "Soul band. We have a guitarist and bass.", "Barnet"))

    def test_musicians_wanted_ad_asking_for_guitar_in_text_is_kept(self):
        result = classify("Musicians wanted", "Motown band looking for a lead guitarist and keys.", "Barnet")
        self.assertEqual(result["tags"], [BLUES])

    def test_player_advertising_themselves_is_ignored(self):
        self.assertIsNone(classify("Acoustic Guitarist looking for duo", "Soul and blues functions", "Barnet"))

    def test_available_for_gigs_is_not_thrown_out(self):
        result = classify("Guitarist wanted", "Soul band. Must be available for weekend gigs.", "Barnet")
        self.assertEqual(result["tags"], [BLUES])

    def test_player_available_to_join_is_thrown_out(self):
        self.assertIsNone(classify("Blues player", "Guitarist, available to join a soul band", "Barnet"))

    def test_casual_ads_are_marked_low(self):
        self.assertEqual(classify("Guitarist wanted", "Blues, just for fun, no gigs", "Barnet")["priority"], "low")


class Location(unittest.TestCase):
    def test_rest_of_london_is_a_long_trip(self):
        self.assertTrue(classify("Guitarist wanted", "Blues band", "Croydon, London")["long_trip"])

    def test_outside_london_is_thrown_out(self):
        self.assertIsNone(classify("Guitarist wanted", "Blues band", "Brighton"))

    def test_border_herts_towns_are_near(self):
        for town in ["Watford", "Radlett", "Bushey", "Elstree", "Welwyn Garden City", "Boreham Wood"]:
            result = classify("Guitarist wanted", "Funk band", f"{town}, Hertfordshire")
            self.assertFalse(result["long_trip"], town)

    def test_far_herts_towns_are_a_long_trip(self):
        for town in ["Stevenage", "Baldock", "Hitchin", "Letchworth"]:
            # Even if the text mentions a near place, the ad's own town wins.
            result = classify("Guitarist wanted", "Funk band, gigs in Barnet", f"{town}, Hertfordshire")
            self.assertTrue(result["long_trip"], town)

    def test_unknown_herts_town_is_a_long_trip(self):
        self.assertTrue(classify("Guitarist wanted", "Funk band", "Somewhere, Hertfordshire")["long_trip"])


class Privacy(unittest.TestCase):
    def test_snippet_hides_contact_details(self):
        text = clean_snippet("Call 07700 900123 or email me@example.com or see www.example.com or @ourband")
        self.assertNotIn("07700", text)
        self.assertNotIn("@", text)
        self.assertNotIn("www.", text)
        self.assertNotIn("ourband", text)


if __name__ == "__main__":
    unittest.main()
