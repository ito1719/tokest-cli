'''Tests for token estimation and path scanning.'''

import tempfile
import unittest
from pathlib import Path

from tokest.estimator import (
    UnknownModelError,
    estimate_path,
    estimate_tokens,
    summarize,
    validate_model,
)


class EstimateTokensTest(unittest.TestCase):
    def test_empty_text_is_zero(self):
        self.assertEqual(estimate_tokens(''), 0)

    def test_heuristic_counts_words_and_punctuation(self):
        self.assertEqual(estimate_tokens('one two!'), 3)

    def test_chars_model_rounds_up(self):
        self.assertEqual(estimate_tokens('abcde', 'chars'), 2)

    def test_unknown_model_raises(self):
        with self.assertRaises(UnknownModelError):
            validate_model('made-up')


class EstimatePathTest(unittest.TestCase):
    def test_directory_scan_and_summary(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / 'a.md').write_text('one two three', encoding='utf-8')
            (root / 'b.txt').write_text('', encoding='utf-8')
            estimates = estimate_path(root, 'heuristic-v1')
            summary = summarize(estimates)
            self.assertEqual(summary['file_count'], 2)
            self.assertEqual(summary['total_tokens'], 3)


if __name__ == '__main__':
    unittest.main()
