from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path


class SQLiteWorker:
    """Предоставляет операции импорта CSV и полнотекстового поиска в SQLite."""

    _table_name_pattern = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

    def __init__(self, db_name: str) -> None:
        """Открывает существующую БД или создаёт новую по указанному пути."""
        self._db_path = Path(db_name)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(str(self._db_path))

    def import_table_from_csv(self, csv_path: str, table_name: str) -> int:
        """Импортирует содержимое CSV в таблицу и возвращает число вставленных строк."""
        normalized_table_name = self._normalize_table_name(table_name)
        reader, csv_file = self._open_csv_reader(csv_path)
        with csv_file:
            if not reader.fieldnames:
                return 0

            headers = [header.strip() for header in reader.fieldnames]
            self._recreate_table(normalized_table_name, headers)
            insert_query = self._build_insert_query(normalized_table_name, headers)
            return self._insert_rows(reader, headers, insert_query)

    def build_fts_index(self, table_name: str) -> None:
        """Создаёт и перестраивает FTS-индекс для указанной таблицы."""
        normalized_table_name = self._normalize_table_name(table_name)
        self.create_fts_index(normalized_table_name)
        self.rebuild_fts_index(normalized_table_name)

    def create_fts_index(self, table_name: str) -> None:
        """Создаёт виртуальную FTS5-таблицу для полей title и text."""
        normalized_table_name = self._normalize_table_name(table_name)
        fts_table_name = self._get_fts_table_name(normalized_table_name)
        query = (
            f'CREATE VIRTUAL TABLE IF NOT EXISTS "{fts_table_name}" USING fts5('
            'title, text, content='
            f'"{normalized_table_name}", content_rowid=rowid)'
        )
        try:
            self._connection.execute(query)
            self._connection.commit()
        except sqlite3.OperationalError as exc:
            raise RuntimeError("SQLite is built without FTS5 support.") from exc

    def rebuild_fts_index(self, table_name: str) -> None:
        """Перестраивает FTS-индекс из текущего состояния основной таблицы."""
        normalized_table_name = self._normalize_table_name(table_name)
        fts_table_name = self._get_fts_table_name(normalized_table_name)
        self._connection.execute(f'INSERT INTO "{fts_table_name}"("{fts_table_name}") VALUES (\'rebuild\')')
        self._connection.commit()

    def search_full_text(self, table_name: str, query: str, limit: int = 20) -> list[dict]:
        """Выполняет FTS-поиск и возвращает релевантные записи со сниппетом."""
        normalized_table_name = self._normalize_table_name(table_name)
        fts_table_name = self._get_fts_table_name(normalized_table_name)
        sql = (
            f'SELECT d.rowid AS id, d.path, d.name, d.ext, d.title, '
            f'bm25("{fts_table_name}") AS score, '
            f'snippet("{fts_table_name}", 1, \'[\', \']\', \' ... \', 14) AS snippet '
            f'FROM "{fts_table_name}" f '
            f'JOIN "{normalized_table_name}" d ON d.rowid = f.rowid '
            f'WHERE "{fts_table_name}" MATCH ? '
            "ORDER BY score LIMIT ?"
        )
        cursor = self._connection.execute(sql, (query, limit))
        rows = cursor.fetchall()
        return [
            {
                "id": row[0],
                "path": row[1],
                "name": row[2],
                "ext": row[3],
                "title": row[4],
                "score": row[5],
                "snippet": row[6],
            }
            for row in rows
        ]

    def close(self) -> None:
        """Закрывает текущее соединение с SQLite."""
        self._connection.close()

    def _create_table_if_not_exists(self, table_name: str, headers: list[str]) -> None:
        """Создаёт таблицу с колонками, соответствующими заголовкам CSV."""
        columns_sql = ", ".join(
            f'"{header}" {self._resolve_sql_type(header)}' for header in headers
        )
        query = f'CREATE TABLE IF NOT EXISTS "{table_name}" ({columns_sql})'
        self._connection.execute(query)
        self._connection.commit()

    def _recreate_table(self, table_name: str, headers: list[str]) -> None:
        """Удаляет существующие таблицы и создаёт новую схему для импорта."""
        fts_table_name = self._get_fts_table_name(table_name)
        self._connection.execute(f'DROP TABLE IF EXISTS "{fts_table_name}"')
        self._connection.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        self._connection.commit()
        self._create_table_if_not_exists(table_name, headers)

    @staticmethod
    def _open_csv_reader(csv_path: str) -> tuple[csv.DictReader, object]:
        """Открывает CSV-файл и возвращает DictReader вместе с файловым объектом."""
        csv_file_path = Path(csv_path)
        if not csv_file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_file_path}")
        csv_file = csv_file_path.open("r", newline="", encoding="utf-8-sig")
        return csv.DictReader(csv_file), csv_file

    @staticmethod
    def _build_insert_query(table_name: str, headers: list[str]) -> str:
        """Строит SQL-запрос INSERT под заданные колонки."""
        placeholders = ", ".join("?" for _ in headers)
        quoted_columns = ", ".join(f'"{header}"' for header in headers)
        return f'INSERT INTO "{table_name}" ({quoted_columns}) VALUES ({placeholders})'

    def _insert_rows(self, reader: csv.DictReader, headers: list[str], insert_query: str) -> int:
        """Построчно вставляет данные из CSV и возвращает число вставленных строк."""
        cursor = self._connection.cursor()
        rows_count = 0
        for row in reader:
            values = [self._convert_value(header, row.get(header)) for header in headers]
            cursor.execute(insert_query, values)
            rows_count += 1
        self._connection.commit()
        return rows_count

    @staticmethod
    def _resolve_sql_type(header: str) -> str:
        """Определяет SQLite-тип колонки на основе имени поля."""
        if header == "size_bytes":
            return "INTEGER"
        if header == "error":
            return "INTEGER"
        return "TEXT"

    @staticmethod
    def _convert_value(header: str, value: str | None):
        """Преобразует строковое значение CSV в подходящий тип для SQLite."""
        if value is None:
            if header in {"size_bytes", "error"}:
                return 0
            return ""

        if header == "size_bytes":
            try:
                return int(value)
            except (TypeError, ValueError):
                return 0

        if header == "error":
            lowered = value.strip().lower()
            return 1 if lowered in {"1", "true", "yes"} else 0

        return value

    @classmethod
    def _normalize_table_name(cls, table_name: str) -> str:
        """Проверяет имя таблицы и возвращает безопасную нормализованную строку."""
        normalized = table_name.strip()
        if not cls._table_name_pattern.match(normalized):
            raise ValueError(f"Invalid table name: {table_name}")
        return normalized

    @staticmethod
    def _get_fts_table_name(table_name: str) -> str:
        """Возвращает техническое имя FTS-таблицы для основной таблицы."""
        return f"{table_name}_fts"

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass