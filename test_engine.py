import tempfile
import unittest
from pathlib import Path

from engine import Index, tokenize


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.idx = Index({"A": "red red blue", "B": "red bright blue", "C": "green", "D": ""})

    def titles(self, query, **options):
        return [hit.title for hit in self.idx.search(query, **options)]

    def test_phrases_use_adjacent_positions(self):
        self.assertEqual(self.titles('"red blue"'), ["A"])
        self.assertEqual(self.titles('"red red"'), ["A"])
        self.assertEqual(self.titles('"blue red"'), [])

    def test_or_and_required_phrases(self):
        self.assertEqual(set(self.titles("bright green")), {"B", "C"})
        self.assertEqual(self.titles("red green", require_all=True), [])
        self.assertEqual(self.titles('"red red" green'), ["A"])
        self.assertEqual(self.titles("red missing", require_all=True), [])

    def test_cosine(self):
        self.assertEqual(self.titles("red", limit=1), ["A"])
        self.assertAlmostEqual(self.idx.search("red red blue")[0].score, 1.0)
        self.assertGreater(self.idx.idf["green"], self.idx.idf["red"])

    def test_case_marks_and_unicode(self):
        self.assertEqual(list(tokenize("ÉCOLE e\u0301cole, दिल्ली!")), ["école", "école", "दिल्ली"])
        self.assertEqual(self.titles('“RED, blue”'), ["A"])

    def test_empty_unknown_and_invalid(self):
        for q in ("", "!!!", "purple"):
            self.assertEqual(self.titles(q), [])
        for q in ('"oops', '""'):
            with self.assertRaises(ValueError):
                self.titles(q)

    def test_tie_break(self):
        idx = Index({"z": "test", "a": "test"})
        self.assertEqual(idx.search("test")[0].title, "a")

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "doc.md").write_text("A rare phrase", encoding="utf-8")
            (root / ".notes.txt").write_text("secret", encoding="utf-8")
            path = root / "index.json"
            Index.from_folder(root).save(path)
            restored = Index.load(path)
            self.assertEqual(restored.search('"rare phrase"')[0].title, "doc.md")
            self.assertFalse(restored.search("secret"))
