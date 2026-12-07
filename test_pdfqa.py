# Small checks for the parts that don't need a PDF. Run: python -m unittest
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdfqa


class TokenizeTests(unittest.TestCase):
    def test_drops_stop_words(self):
        self.assertEqual(pdfqa.tokenize("What is the optimizer"), ["optimizer"])

    def test_stem_matches_word_forms(self):
        self.assertEqual(pdfqa.tokenize("trained"), pdfqa.tokenize("training"))


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.chunks = [
            (1, "the cat sat on the mat and looked at the window for a long time today"),
            (2, "we used the adam optimizer with a small learning rate during the whole run"),
        ]
        docs = [pdfqa.tokenize(t) for _, t in self.chunks]
        self.index = pdfqa.BM25(docs)

    def test_finds_right_page(self):
        result = pdfqa.answer("which optimizer", self.chunks, self.index, min_score=0.1)
        self.assertEqual(result[0]["page"], 2)

    def test_no_match_returns_none(self):
        self.assertIsNone(pdfqa.answer("capital of France", self.chunks, self.index))


if __name__ == "__main__":
    unittest.main()
