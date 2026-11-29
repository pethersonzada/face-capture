"""Exportações locais: CSV para planilhas e XLSX sem fórmulas executáveis."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

from .storage import local_timestamp

HEADERS = ("Data/hora local", "Matrícula", "Nome", "Função/turma", "Origem", "Distância experimental")


def rows(records):
    yield HEADERS
    for row in records:
        yield (local_timestamp(row["occurred_at"]), row["code"], row["name"], row["role"],
               "Manual" if row["source"] == "manual" else "Biométrica",
               "" if row["distance"] is None else f'{row["distance"]:.4f}')


def safe_csv(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")) else value


def export_csv(path: Path, records):
    with Path(path).open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.writer(output, delimiter=";")
        writer.writerows(tuple(safe_csv(value) for value in row) for row in rows(records))


def export_xlsx(path: Path, records):
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg = "http://schemas.openxmlformats.org/package/2006/relationships"
    ct = "http://schemas.openxmlformats.org/package/2006/content-types"
    with ZipFile(path, "w", ZIP_DEFLATED) as book:
        book.writestr("[Content_Types].xml", f'<Types xmlns="{ct}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        book.writestr("_rels/.rels", f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        book.writestr("xl/workbook.xml", f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Presenças" sheetId="1" r:id="rId1"/></sheets></workbook>')
        book.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        with book.open("xl/worksheets/sheet1.xml", "w") as sheet:
            sheet.write(f'<worksheet xmlns="{ns}"><sheetData>'.encode())
            for number, row in enumerate(rows(records), 1):
                if number > 1048576:
                    raise ValueError("O relatório excede o limite do Excel. Reduza o período.")
                cells = "".join(f'<c r="{chr(65 + col)}{number}" t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>' for col, value in enumerate(row))
                sheet.write(f'<row r="{number}">{cells}</row>'.encode("utf-8"))
            sheet.write(b"</sheetData></worksheet>")
