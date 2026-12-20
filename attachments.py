"""Read small field documents and registers without storing uploaded files."""

import csv
import io
import subprocess
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from openpyxl import load_workbook
from pypdf import PdfReader

LIMIT = 12000


def attachment(file):
    ext = Path(file.filename).suffix.lower()
    if ext in (".xlsx", ".docx"):
        with ZipFile(file.stream) as archive:
            if sum(i.file_size for i in archive.infolist()) > 16000000:
                raise ValueError
            if ext == ".docx":
                root = ElementTree.fromstring(archive.read("word/document.xml"))
                return "\n".join(
                    "".join(t.text or "" for t in p.iterfind(".//{*}t"))
                    for p in root.iterfind(".//{*}p")
                )
        book = load_workbook(file.stream, read_only=True, data_only=True)
        out = io.StringIO()
        writer = csv.writer(out)
        for sheet in book:
            if (sheet.max_column or 0) > 500 or (sheet.max_row or 0) > LIMIT:
                raise ValueError
            writer.writerow([sheet.title])
            for row in sheet.values:
                writer.writerow(row)
                if out.tell() > LIMIT:
                    raise ValueError
        book.close()
        return out.getvalue()
    if ext == ".doc" and file.read(8) == bytes.fromhex("d0cf11e0a1b11ae1"):
        file.seek(0)
        return subprocess.run(
            ["/usr/bin/textutil", "-convert", "txt", "-format", "doc", "-stdin", "-stdout"],
            input=file.read(),
            capture_output=True,
            check=True,
            timeout=10,
        ).stdout.decode()
    if ext == ".pdf":
        reader = PdfReader(file.stream)
        if len(reader.pages) > 30:
            raise ValueError
        return "\n".join(page.extract_text() for page in reader.pages)
    if ext in (".txt", ".csv"):
        return file.read().decode("utf-8-sig")
    raise ValueError
