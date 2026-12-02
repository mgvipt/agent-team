import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from textkit import slugify, top_words, wrap  # noqa: E402


class Slugify(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_accents(self):
        self.assertEqual(slugify("Café Crème brûlée"), "cafe-creme-brulee")

    def test_edges(self):
        self.assertEqual(slugify("  --A  b--  "), "a-b")
        self.assertEqual(slugify("!!!"), "")

    def test_max_len_no_trailing_dash(self):
        self.assertEqual(slugify("one two three", max_len=8), "one-two")


class TopWords(unittest.TestCase):
    def test_counts_and_ties(self):
        self.assertEqual(top_words("b a b c a b", 2), [("b", 3), ("a", 2)])
        self.assertEqual(top_words("z y x", 2), [("x", 1), ("y", 1)])

    def test_case_and_apostrophes(self):
        self.assertEqual(top_words("Don't don't DON'T stop", 1), [("don't", 3)])

    def test_stopwords(self):
        self.assertEqual(top_words("the cat the hat the", 1, stopwords={"the"}), [("cat", 1)])

    def test_empty(self):
        self.assertEqual(top_words("", 3), [])


class Wrap(unittest.TestCase):
    def test_greedy(self):
        self.assertEqual(wrap("the quick brown fox", 10), ["the quick", "brown fox"])

    def test_long_word(self):
        self.assertEqual(wrap("abcdefghij k", 4), ["abcd", "efgh", "ij k"])

    def test_whitespace(self):
        self.assertEqual(wrap("  a   b  ", 3), ["a b"])
        self.assertEqual(wrap("", 5), [])

    def test_bad_width(self):
        with self.assertRaises(ValueError):
            wrap("x", 0)


if __name__ == "__main__":
    unittest.main()
