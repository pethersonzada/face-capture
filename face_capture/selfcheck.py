"""Validação integrada sem webcam, pessoas reais ou bibliotecas nativas."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .biometrics import Gallery
from .reports import export_csv, export_xlsx
from .storage import Store


class ArtificialEngine:
    key = "synthetic-test-v1"
    threshold = 5

    def decode(self, sample):
        if len(sample) != 1:
            raise ValueError("Amostra artificial inválida.")
        return sample[0]

    def distance(self, reference, candidate):
        return abs(self.decode(reference) - self.decode(candidate))


def check_mvp():
    with TemporaryDirectory() as directory:
        root = Path(directory)
        path = root / "test.sqlite3"
        engine = ArtificialEngine()
        db = Store(path)
        try:
            person = db.add_person("TESTE-01", "Pessoa fictícia A", "Teste")
            db.save_samples(person, engine.key, [b"\x14", b"\x15", b"\x16"], consent=True)
            other = db.add_person("TESTE-02", "Pessoa fictícia B", "Teste")
            db.save_samples(other, engine.key, [b"\x50", b"\x51", b"\x52"], consent=True)
            match = Gallery(engine, db.gallery(engine.key)).match(b"\x17")
            if match is None or match.person_id != person:
                raise RuntimeError("Correspondência artificial não encontrada.")
            args = dict(source="biometric", distance=match.distance, enrollment_revision=match.enrollment_revision)
            if not db.record(person, 60, now=1000, **args) or db.record(person, 60, now=1059, **args):
                raise RuntimeError("Cooldown inválido.")
            if not db.record(person, 60, now=1060, **args):
                raise RuntimeError("Novo registro não permitido.")
            export_csv(root / "report.csv", db.history())
            export_xlsx(root / "report.xlsx", db.history())
            if "TESTE-01" not in (root / "report.csv").read_text(encoding="utf-8-sig"):
                raise RuntimeError("Exportação CSV inválida.")
            with ZipFile(root / "report.xlsx") as book:
                if b"TESTE-01" not in book.read("xl/worksheets/sheet1.xml"):
                    raise RuntimeError("Exportação XLSX inválida.")
        finally:
            db.close()
        db = Store(path)
        try:
            if len(list(db.history())) != 2:
                raise RuntimeError("Persistência inválida.")
            db.revoke_biometrics(person)
            if any(row["id"] == person for row in db.gallery(engine.key)):
                raise RuntimeError("Falha de exclusão de descritores.")
            db.delete_person(person)
            if list(db.history()):
                raise RuntimeError("Histórico não excluído.")
        finally:
            db.close()
