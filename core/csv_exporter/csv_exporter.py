from __future__ import annotations

import csv
from dataclasses import asdict
from pathlib import Path

from core.data.doc_record import DocRecord


class CsvExporter:
    _fieldnames = ["path", "name", "ext", "size_bytes", "mtime", "title", "text", "error"]

    def __init__(self, csv_path: str) -> None:
        self._csv_path = Path(csv_path)
        self._prepare()

    def _prepare(self) -> None:
        self._csv_path.parent.mkdir(parents=True, exist_ok=True)
        with self._csv_path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=self._fieldnames, quoting=csv.QUOTE_MINIMAL)
            writer.writeheader()

    def append_record(self, record: DocRecord) -> None:
        record.text = self._sanitize_text(record.text)
        self._csv_path.parent.mkdir(parents=True, exist_ok=True)
        with self._csv_path.open("a", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=self._fieldnames, quoting=csv.QUOTE_MINIMAL)
            writer.writerow(asdict(record))

    @staticmethod
    def _sanitize_text(value: str) -> str:
        if not value:
            return ""

        normalized = value.encode("utf-8", errors="replace").decode("utf-8")
        return "".join(
            char for char in normalized if char == "\n" or char == "\r" or char == "\t" or ord(char) >= 32
        )
