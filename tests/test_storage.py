import csv
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree

from face_capture.biometrics import Gallery
from face_capture.reports import export_csv, export_xlsx
from face_capture.selfcheck import ArtificialEngine, check_mvp
from face_capture.storage import Store, NOTICE_VERSION


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "data" / "presenca.sqlite3"
        self.store = Store(self.path)
        self.addCleanup(self.store.close)
        self.engine = ArtificialEngine()
        self.person = self.store.add_person("A-01", "Pessoa fictícia", "Equipe A")

    def enroll(self, person=None, samples=None):
        return self.store.save_samples(person or self.person, self.engine.key,
                                       samples or [b"\x14", b"\x15", b"\x16"], consent=True)

    def record_match(self, match, now):
        return self.store.record(match.person_id, 60, source="biometric", distance=match.distance,
                                 enrollment_revision=match.enrollment_revision, now=now)

    def test_integrated_selfcheck(self):
        check_mvp()

    def test_creation_search_and_unique_code(self):
        self.assertTrue(self.path.exists())
        self.assertEqual(self.store.people("Equipe")[0]["id"], self.person)
        self.assertEqual(len(self.store.people("%")), 0)
        with self.assertRaises(ValueError):
            self.store.add_person("a-01", "Outro", "Equipe")
        with self.assertRaises(ValueError):
            self.store.add_person("", "Outro", "Equipe")

    def test_consent_and_sample_validation(self):
        with self.assertRaises(ValueError):
            self.store.save_samples(self.person, self.engine.key, [b"1", b"2", b"3"], consent=False)
        with self.assertRaises(ValueError):
            self.enroll(samples=[b"1", b"1", b"2"])
        with self.assertRaises(ValueError):
            self.enroll(samples=[b"1", b"2"])
        self.assertEqual(len(self.store.gallery(self.engine.key)), 0)
        self.enroll()
        self.assertEqual(self.store.person(self.person)["consent_version"], NOTICE_VERSION)
        self.assertEqual(len(self.store.gallery(self.engine.key)), 3)

    def test_cooldown_and_manual_fallback(self):
        self.assertTrue(self.store.record(self.person, 60, now=1000))
        self.assertFalse(self.store.record(self.person, 60, now=1059))
        self.assertTrue(self.store.record(self.person, 60, now=1060))
        self.assertEqual(len(list(self.store.history(1000, 1060))), 1)
        with self.assertRaises(ValueError):
            self.store.record(self.person, 0)

    def test_disabled_and_revoked_people_are_excluded(self):
        self.enroll()
        match = Gallery(self.engine, self.store.gallery(self.engine.key)).match(b"\x17")
        self.store.set_active(self.person, False)
        self.assertFalse(self.store.gallery(self.engine.key))
        with self.assertRaises(ValueError):
            self.record_match(match, 1000)
        self.store.set_active(self.person, True)
        self.store.revoke_biometrics(self.person)
        self.assertFalse(self.store.gallery(self.engine.key))
        with self.assertRaises(ValueError):
            self.record_match(match, 1000)
        self.assertTrue(self.store.record(self.person, 60, now=1000))

    def test_reenrollment_invalidates_old_gallery(self):
        self.enroll()
        match = Gallery(self.engine, self.store.gallery(self.engine.key)).match(b"\x17")
        self.enroll(samples=[b"\x30", b"\x31", b"\x32"])
        with self.assertRaises(ValueError):
            self.record_match(match, 1000)

    def test_ambiguous_and_unknown_candidates_rejected(self):
        self.enroll()
        other = self.store.add_person("B", "Outra pessoa fictícia", "Equipe")
        self.enroll(other, [b"\x18", b"\x19", b"\x1a"])
        gallery = Gallery(self.engine, self.store.gallery(self.engine.key))
        self.assertIsNone(gallery.match(b"\x17"))
        self.assertIsNone(gallery.match(b"\xff"))

    def test_persistence_and_deletion(self):
        self.enroll()
        self.store.record(self.person, 60, now=1000)
        second = Store(self.path)
        try:
            self.assertEqual(len(second.gallery(self.engine.key)), 3)
            self.assertEqual(len(list(second.history())), 1)
            second.revoke_biometrics(self.person)
            self.assertEqual(len(list(second.history())), 1)
            second.delete_person(self.person)
        finally:
            second.close()
        self.assertEqual(len(self.store.people()), 0)
        self.assertEqual(len(list(self.store.history())), 0)

    def test_exports_and_formula_injection(self):
        formula = self.store.add_person("=1+1", "Pessoa & <teste>", "@equipe")
        self.store.record(formula, 60, now=1000)
        csv_file = self.path.parent / "test.csv"
        xlsx_file = self.path.parent / "test.xlsx"
        export_csv(csv_file, self.store.history(person_id=formula))
        with csv_file.open(encoding="utf-8-sig", newline="") as stream:
            records = list(csv.reader(stream, delimiter=";"))
        self.assertEqual(records[1][1], "'=1+1")
        self.assertEqual(records[1][3], "'@equipe")
        export_xlsx(xlsx_file, self.store.history(person_id=formula))
        with ZipFile(xlsx_file) as book:
            sheet = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml"))
            namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            self.assertFalse(sheet.findall(".//x:f", namespace))
            self.assertIn("Pessoa & <teste>", [x.text for x in sheet.findall(".//x:t", namespace)])
