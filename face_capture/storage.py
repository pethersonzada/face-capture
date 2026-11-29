"""Persistência local, sem imagens brutas e sem dependências externas."""
from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import sys
import time

NOTICE_VERSION = "2026-11-v1"
MIN_SAMPLES = 3
MAX_SAMPLES = 8
MAX_DESCRIPTOR_BYTES = 262144


def data_directory() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "FaceCaptureStudio"


def clean_text(value: str, label: str, limit: int = 120) -> str:
    value = value.strip()
    if not value or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError(f"{label}: informe um texto válido de até {limit} caracteres.")
    return value


class Store:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path is not None else data_directory() / "presenca.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        try:
            if os.name != "nt":
                self.path.chmod(0o600)
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA secure_delete=ON")
            self.db.execute("PRAGMA busy_timeout=10000")
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise RuntimeError("Banco de dados de versão incompatível.")
            self.db.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS people (
                    id INTEGER PRIMARY KEY,
                    code TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    name TEXT NOT NULL, role TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
                    consent_version TEXT,
                    consent_at INTEGER
                );
                CREATE TABLE IF NOT EXISTS samples (
                    id INTEGER PRIMARY KEY,
                    person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
                    method TEXT NOT NULL,
                    descriptor BLOB NOT NULL
                );
                CREATE INDEX IF NOT EXISTS samples_person ON samples(person_id,method);
                CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY,
                    person_id INTEGER NOT NULL REFERENCES people(id) ON DELETE CASCADE,
                    occurred_at INTEGER NOT NULL,
                    source TEXT NOT NULL CHECK(source IN ('manual','biometric')),
                    distance REAL
                );
                CREATE INDEX IF NOT EXISTS attendance_person_time
                    ON attendance(person_id, occurred_at DESC);
                CREATE INDEX IF NOT EXISTS attendance_time ON attendance(occurred_at DESC);
                PRAGMA user_version=1;
                COMMIT;
            """)
        except BaseException:
            self.db.close()
            raise

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def close(self):
        self.db.close()

    def setting(self, key: str, default: str = "") -> str:
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set_setting(self, key: str, value: str):
        self.db.execute("INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))

    def add_person(self, code: str, name: str, role: str) -> int:
        code = clean_text(code, "Matrícula", 64)
        name = clean_text(name, "Nome")
        role = clean_text(role, "Função/turma")
        try:
            cursor = self.db.execute("INSERT INTO people(code,name,role) VALUES (?,?,?)", (code, name, role))
        except sqlite3.IntegrityError as exc:
            raise ValueError("Já existe uma pessoa com essa matrícula.") from exc
        return int(cursor.lastrowid)

    def people(self, search: str = ""):
        term = "%" + search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        return self.db.execute("""
            SELECT p.*, (SELECT COUNT(*) FROM samples s WHERE s.person_id=p.id) AS sample_count
            FROM people p WHERE p.code LIKE ? ESCAPE '\\' OR p.name LIKE ? ESCAPE '\\'
                OR p.role LIKE ? ESCAPE '\\'
            ORDER BY p.name COLLATE NOCASE, p.id
        """, (term, term, term)).fetchall()

    def person(self, person_id: int):
        row = self.db.execute("SELECT * FROM people WHERE id=?", (person_id,)).fetchone()
        if row is None:
            raise ValueError("Pessoa não encontrada.")
        return row

    def by_code(self, code: str):
        return self.db.execute("SELECT * FROM people WHERE code=? COLLATE NOCASE", (code.strip(),)).fetchone()

    def set_active(self, person_id: int, active: bool):
        self.person(person_id)
        self.db.execute("UPDATE people SET active=? WHERE id=?", (int(active), person_id))

    def save_samples(self, person_id: int, method: str, descriptors: list[bytes], *, consent: bool):
        if not consent:
            raise ValueError("O cadastro biométrico exige autorização explícita.")
        if not MIN_SAMPLES <= len(descriptors) <= MAX_SAMPLES:
            raise ValueError(f"Capture de {MIN_SAMPLES} a {MAX_SAMPLES} amostras.")
        if any(not isinstance(x, bytes) or not 0 < len(x) <= MAX_DESCRIPTOR_BYTES for x in descriptors):
            raise ValueError("Descritor inválido.")
        if len(set(descriptors)) != len(descriptors):
            raise ValueError("Capture amostras diferentes.")
        method = clean_text(method, "Método", 64)
        with self.transaction():
            if not self.person(person_id)["active"]:
                raise ValueError("Pessoa desativada.")
            self.db.execute("DELETE FROM samples WHERE person_id=?", (person_id,))
            self.db.executemany("INSERT INTO samples(person_id,method,descriptor) VALUES (?,?,?)",
                                [(person_id, method, x) for x in descriptors])
            self.db.execute("UPDATE people SET consent_version=?,consent_at=? WHERE id=?",
                            (NOTICE_VERSION, time.time_ns(), person_id))

    def revoke_biometrics(self, person_id: int):
        with self.transaction():
            self.person(person_id)
            self.db.execute("DELETE FROM samples WHERE person_id=?", (person_id,))
            self.db.execute("UPDATE people SET consent_version=NULL,consent_at=NULL WHERE id=?", (person_id,))

    def delete_person(self, person_id: int):
        with self.transaction():
            self.person(person_id)
            self.db.execute("DELETE FROM people WHERE id=?", (person_id,))

    def gallery(self, method: str):
        return self.db.execute("""
            SELECT p.id,p.code,p.name,p.consent_at,s.descriptor FROM samples s JOIN people p ON p.id=s.person_id
            WHERE p.active=1 AND p.consent_version=? AND s.method=? ORDER BY p.id,s.id
        """, (NOTICE_VERSION, method)).fetchall()

    def record(self, person_id: int, cooldown: int = 60, *, source: str = "manual",
               distance: float | None = None, now: int | None = None, enrollment_revision: int | None = None) -> bool:
        import math
        if not 1 <= cooldown <= 86400:
            raise ValueError("Intervalo inválido (1–86400 segundos).")
        if source not in ("manual", "biometric"):
            raise ValueError("Origem inválida.")
        if source == "biometric" and (distance is None or not math.isfinite(distance) or distance < 0):
            raise ValueError("Distância inválida.")
        if source == "manual" and distance is not None:
            raise ValueError("Registro manual não usa distância.")
        stamp = int(time.time()) if now is None else int(now)
        with self.transaction():
            person = self.person(person_id)
            if not person["active"]:
                raise ValueError("Pessoa desativada.")
            if source == "biometric" and (enrollment_revision is None or person["consent_at"] != enrollment_revision or person["consent_version"] != NOTICE_VERSION or not self.db.execute(
                    "SELECT 1 FROM samples WHERE person_id=? LIMIT 1", (person_id,)).fetchone()):
                raise ValueError("Cadastro biométrico não está autorizado.")
            last = self.db.execute("SELECT MAX(occurred_at) FROM attendance WHERE person_id=?", (person_id,)).fetchone()[0]
            if last is not None and stamp - last < cooldown:
                return False
            self.db.execute("INSERT INTO attendance(person_id,occurred_at,source,distance) VALUES (?,?,?,?)",
                            (person_id, stamp, source, distance))
        return True

    def history(self, start: int | None = None, end: int | None = None, person_id: int | None = None, limit: int | None = None):
        query = """SELECT a.id,a.occurred_at,a.source,a.distance,p.code,p.name,p.role
                   FROM attendance a JOIN people p ON p.id=a.person_id WHERE 1=1"""
        params = []
        for field, operator, value in (("a.occurred_at", ">=", start), ("a.occurred_at", "<", end), ("a.person_id", "=", person_id)):
            if value is not None:
                query += f" AND {field}{operator}?"
                params.append(value)
        query += " ORDER BY a.occurred_at DESC,a.id DESC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)
        return self.db.execute(query, params)


def local_timestamp(stamp: int) -> str:
    return datetime.fromtimestamp(stamp, timezone.utc).astimezone().isoformat(timespec="seconds")
