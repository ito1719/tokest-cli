'''Tests for token estimation and CLI reporting.'''

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tokest.cli import run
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

    def test_long_words_add_surcharge(self):
        self.assertGreater(estimate_tokens('abcdefghijklmnop'), 1)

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
            (root / 'skip.bin').write_bytes(b'not text')
            estimates = estimate_path(root, 'heuristic-v1')
            names = [item['path'].split('/')[-1] for item in estimates]
            self.assertEqual(names, ['a.md', 'b.txt'])
            summary = summarize(estimates)
            self.assertEqual(summary['file_count'], 2)
            self.assertEqual(summary['total_tokens'], 3)
            self.assertEqual(summary['largest_file'].split('/')[-1], 'a.md')

    def test_file_path_is_supported(self):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / 'note.md'
            path.write_text('alpha beta', encoding='utf-8')
            estimates = estimate_path(path, 'chars')
            self.assertEqual(len(estimates), 1)
            self.assertEqual(estimates[0]['tokens'], 3)


class CliTest(unittest.TestCase):
    def test_json_output_contains_summary(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / 'doc.md').write_text('alpha beta gamma', encoding='utf-8')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = run([str(root), '--json', '--limit', '1'])
            self.assertEqual(code, 0)
            payload = json.loads(output.getvalue())
            self.assertEqual(payload['model'], 'heuristic-v1')
            self.assertEqual(payload['summary']['file_count'], 1)
            self.assertEqual(payload['summary']['total_tokens'], 3)

    def test_min_tokens_filters_output(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / 'small.md').write_text('a', encoding='utf-8')
            (root / 'large.md').write_text('a b c d e', encoding='utf-8')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = run([str(root), '--min-tokens', '3'])
            self.assertEqual(code, 0)
            self.assertNotIn('small.md', output.getvalue())
            self.assertIn('large.md', output.getvalue())


if __name__ == '__main__':
    unittest.main()
