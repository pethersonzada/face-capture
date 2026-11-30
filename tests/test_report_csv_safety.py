import unittest
from face_capture.reports import safe_csv


class CsvSafetyTests(unittest.TestCase):
    def test_formula_prefixes_are_neutralized(self):
        for value in ("=1+1", "+1", "-1", "@SUM(A1)", "  =1", "\ttext", "\rtext", "\ntext"):
            with self.subTest(value=value):
                self.assertEqual(safe_csv(value), "'" + value)

    def test_plain_text_is_preserved(self):
        for value in ("Ana", "00123", "", "A+B"):
            with self.subTest(value=value):
                self.assertEqual(safe_csv(value), value)
