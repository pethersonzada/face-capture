import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile
from face_capture.reports import export_xlsx, HEADERS


class WorkbookStructureTests(unittest.TestCase):
    def test_empty_workbook_contains_headers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.xlsx"
            export_xlsx(path, [])
            with ZipFile(path) as book:
                self.assertIsNone(book.testzip())
                root = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml"))
                ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
                values = [node.text for node in root.findall(".//s:t", ns)]
                self.assertEqual(values, list(HEADERS))
                self.assertEqual(root.findall(".//s:f", ns), [])
