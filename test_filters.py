"""
test_filters.py - quick checks that the keyword rules behave as SPEC.md says.

Run with:   python3 -m unittest -v
Each test feeds a made-up ad into the filters and checks the answer.
"""

import unittest

from filters import classify, clean_snippet


class FilterRules(unittest.TestCase):
    def test_keeps_a_gigging_funk_band_near_n20(self):
        result = classify("Guitarist wanted", "Established funk band, paid gigs", "Barnet, London")
        self.assertEqual(result["tags"], ["Modern"])
        self.assertEqual(result["priority"], "high")
        self.assertFalse(result["long_trip"])

    def test_one_ad_can_have_several_tags(self):
        result = classify("Guitar player needed", "Neo soul and Motown covers band", "Camden")
        self.assertEqual(result["tags"], ["Modern", "Blues & Soul", "Function"])

    def test_plain_soul_counts_as_blues_and_soul(self):
        result = classify("Guitarist wanted", "We play soul classics", "London")
        self.assertEqual(result["tags"], ["Blues & Soul"])

    def test_rejects_guitarist_available(self):
        self.assertIsNone(classify("Guitarist available", "Blues player, 20 years", "Finchley"))

    def test_rejects_lessons(self):
        self.assertIsNone(classify("Guitar lessons", "Learn blues guitar", "Barnet"))

    def test_rejects_bass_guitarist_wanted(self):
        self.assertIsNone(classify("Bass guitarist wanted", "Funk band needs bass guitar", "Barnet"))

    def test_rejects_no_matching_search(self):
        self.assertIsNone(classify("Guitarist wanted", "Death metal band", "Camden"))

    def test_dep_is_a_whole_word_only(self):
        # "depends" must not count as "dep"
        self.assertIsNone(classify("Guitarist wanted", "It depends on you", "Camden"))
        self.assertEqual(classify("Dep guitarist wanted", "", "Camden")["tags"], ["Function"])

    def test_rest_of_london_is_a_long_trip(self):
        self.assertTrue(classify("Guitarist wanted", "Blues band", "Croydon, London")["long_trip"])

    def test_outside_london_is_thrown_out(self):
        self.assertIsNone(classify("Guitarist wanted", "Blues band", "Brighton"))

    def test_casual_ads_are_marked_low(self):
        self.assertEqual(classify("Guitarist wanted", "Blues, just for fun, no gigs", "Barnet")["priority"], "low")

    def test_drummer_ad_that_mentions_our_guitarist_is_ignored(self):
        self.assertIsNone(classify("Drummer wanted", "Soul band. We have a guitarist and bass.", "Barnet"))

    def test_musicians_wanted_ad_asking_for_guitar_in_text_is_kept(self):
        result = classify("Musicians wanted", "Motown band looking for a lead guitarist and keys.", "Barnet")
        self.assertEqual(result["tags"], ["Blues & Soul"])

    def test_player_advertising_themselves_is_ignored(self):
        self.assertIsNone(classify("Acoustic Guitarist looking for duo", "Soul and blues functions", "Barnet"))

    def test_available_for_gigs_is_not_thrown_out(self):
        result = classify("Guitarist wanted", "Soul band. Must be available for weekend gigs.", "Barnet")
        self.assertEqual(result["tags"], ["Blues & Soul"])

    def test_player_available_to_join_is_thrown_out(self):
        self.assertIsNone(classify("Blues player", "Guitarist, available to join a soul band", "Barnet"))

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

    def test_snippet_hides_contact_details(self):
        text = clean_snippet("Call 07700 900123 or email me@example.com or see www.example.com or @ourband")
        self.assertNotIn("07700", text)
        self.assertNotIn("@", text)
        self.assertNotIn("www.", text)
        self.assertNotIn("ourband", text)


if __name__ == "__main__":
    unittest.main()
