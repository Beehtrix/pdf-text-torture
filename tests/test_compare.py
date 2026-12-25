import unittest

from pdf_text_torture.compare import compare, explain, normalize


def verdict(expected, output, recovery="spec", **extra):
    return compare({"recovery": recovery, "expected": expected, **extra}, output)


class CompareTest(unittest.TestCase):
    def test_whitespace_and_direction_controls_are_ignored(self):
        self.assertEqual(verdict("a b\nc", "﻿ a  b c\n\f").status, "exact")
        self.assertEqual(verdict("שלום", "‫שלום‬").status, "exact")

    def test_joiners_are_content(self):
        self.assertNotEqual(normalize("न्‍द"), normalize("न्द"))

    def test_canonical_equivalents_are_exact(self):
        self.assertEqual(verdict("café", "café").status, "exact")

    def test_compatibility_equivalents_are_compat(self):
        self.assertEqual(verdict("office", "oﬃce").status, "compat")

    def test_symptoms(self):
        for expected, output, symptom in [
            ("a b", "", "no text"),
            ("one two", "onetwo", "word spacing"),
            ("שלום עולם", "םלוע םולש", "reversed line"),
            ("ab cd\nef gh", "dc ba\nhg fe", "reversed line"),
            ("one two three", "one three two", "word order"),
            ("किताब", "िकताब", "character order"),
            ("office", "o�ce", "unmapped glyphs"),
            ("office", "(cid:12)", "unmapped glyphs"),
            ("office", "o\x06ce", "raw glyph codes"),
            ("office", "ofce", "characters missing"),
            ("office", "LIILFH", "wrong characters"),
        ]:
            with self.subTest(output=output):
                result = verdict(expected, output)
                self.assertEqual((result.status, result.symptom), ("fail", symptom))

    def test_impossible_accepts_silence_but_not_invention(self):
        for output in ("", "��", "(cid:44)(cid:81)", "", "Total 42"):
            with self.subTest(output=output):
                self.assertEqual(verdict("", output, "impossible", rendered="Total 42").status,
                                 "exact")
        self.assertEqual(verdict("", ",QYRLFH", "impossible", rendered="Total 42").status, "fail")

    def test_explain_names_the_first_difference(self):
        text = "\n".join(explain({"recovery": "spec", "expected": "abc"}, "abd"))
        self.assertIn("character 2: expected U+0063 LATIN SMALL LETTER C", text)
        text = "\n".join(explain({"recovery": "spec", "expected": "abc"}, "ab"))
        self.assertIn("got end of text", text)


if __name__ == "__main__":
    unittest.main()
