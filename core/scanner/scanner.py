from __future__ import annotations

import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

from core.csv_exporter import CsvExporter
from core.decompressor.base_decompressor import DecompressItem
from core.decompressor.decompressor_factory import DecompressorFactory
from core.file_explorers.explorer_factory import ExplorerFactory


class Scaner:
    """Рекурсивно обходит файлы, извлекает данные и пишет результат в CSV."""

    def __init__(self, root_path: str, csv_path: str = "output/records.csv") -> None:
        """Инициализирует сканер, CSV-экспортер и логирование."""
        self._root_path = Path(root_path)
        self._csv_path = csv_path
        self._csv_exporter = CsvExporter(csv_path=self._csv_path)
        self._errors: list[str] = []
        self._logger = self._build_logger()

    @property
    def errors(self) -> list[str]:
        """Возвращает копию списка ошибок, накопленных во время сканирования."""
        return list(self._errors)

    def scan(self) -> None:
        """Запускает полный цикл сканирования от корневого пути."""
        self._errors.clear()
        self._csv_exporter = CsvExporter(csv_path=self._csv_path)
        self._logger.info("Start scan: %s", self._root_path)
        self._scan_recursive(self._root_path)
        self._logger.info("Scan finished. errors=%s", len(self._errors))

    def _scan_recursive(self, current_path: Path) -> None:
        """Рекурсивно обходит директории и маршрутизирует обработку файлов."""
        if not current_path.exists():
            return

        if current_path.is_dir():
            for item in current_path.iterdir():
                self._scan_recursive(item)
            return

        if not current_path.is_file():
            return

        file_path = current_path.resolve()
        decompressor = DecompressorFactory.get_by_name(file_path.name)
        if decompressor is not None:
            self._scan_archive_from_path(file_path, str(file_path))
            return

        self._append_record_from_file_path(file_path)

    def _scan_archive_from_path(self, archive_path: Path, archive_virtual_path: str) -> None:
        """Обрабатывает архив, доступный по пути на диске."""
        decompressor = DecompressorFactory.get_by_name(archive_path.name)
        if decompressor is None:
            return

        try:
            items = decompressor.scan_from_path(archive_path, archive_virtual_path)
            self._append_decompress_items(items)
        except Exception as exc:
            error_msg = f"{archive_virtual_path}: {exc}"
            self._errors.append(error_msg)
            self._logger.error("Archive error: %s", error_msg)

    def _scan_archive_from_bytes(self, archive_name: str, archive_bytes: bytes, archive_virtual_path: str) -> None:
        """Обрабатывает вложенный архив, переданный как массив байтов."""
        decompressor = DecompressorFactory.get_by_name(archive_name)
        if decompressor is None:
            return

        try:
            items = decompressor.scan_from_bytes(archive_name, archive_bytes, archive_virtual_path)
            self._append_decompress_items(items)
        except Exception as exc:
            error_msg = f"{archive_virtual_path}: {exc}"
            self._errors.append(error_msg)
            self._logger.error("Archive error: %s", error_msg)

    def _append_decompress_items(self, items: list[DecompressItem]) -> None:
        """Разбирает извлечённые элементы: рекурсит архивы и читает обычные файлы."""
        for item in items:
            decompressor = DecompressorFactory.get_by_name(item.file_name)
            if decompressor is not None:
                self._scan_archive_from_bytes(item.file_name, item.file_bytes, item.virtual_path)
                continue
            self._append_record_from_file_bytes(item.file_name, item.file_bytes, item.virtual_path)

    def _append_record_from_file_path(self, file_path: Path) -> None:
        """Извлекает данные из обычного файла на диске и пишет запись в CSV."""
        explorer = ExplorerFactory.get_explorer(str(file_path))
        if explorer is None:
            self._logger.warning("Skip unsupported file: %s", file_path)
            return

        record = explorer.explore_file_and_get_data()
        if record.error:
            details = explorer.last_error_message or "unknown reason"
            error_msg = f"{file_path}: text extract failed ({details})"
            self._errors.append(error_msg)
            self._logger.error("Read error: %s", error_msg)
        else:
            self._logger.info("Read ok: %s", file_path)
        self._csv_exporter.append_record(record)

    def _append_record_from_file_bytes(self, file_name: str, file_bytes: bytes, virtual_path: str) -> None:
        """Извлекает данные из файла в байтах через временный файл и пишет запись в CSV."""
        suffix = Path(file_name).suffix
        with NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
            temp_file.write(file_bytes)
            temp_path = Path(temp_file.name)

        try:
            explorer = ExplorerFactory.get_explorer(str(temp_path))
            if explorer is None:
                self._logger.warning("Skip unsupported file in archive: %s", virtual_path)
                return

            record = explorer.explore_file_and_get_data()
            record.path = virtual_path
            record.name = Path(file_name).name
            record.ext = Path(file_name).suffix.lower()
            record.size_bytes = len(file_bytes)
            record.mtime = ""
            record.title = Path(file_name).stem
            if record.error:
                details = explorer.last_error_message or "unknown reason"
                error_msg = f"{virtual_path}: text extract failed ({details})"
                self._errors.append(error_msg)
                self._logger.error("Read error: %s", error_msg)
            else:
                self._logger.info("Read ok: %s", virtual_path)
            self._csv_exporter.append_record(record)
        except Exception as exc:
            error_msg = f"{virtual_path}: {exc}"
            self._errors.append(error_msg)
            self._logger.error("Read error: %s", error_msg)
        finally:
            temp_path.unlink(missing_ok=True)

    @staticmethod
    def _build_logger() -> logging.Logger:
        """Создаёт и настраивает консольный логгер сканера."""
        logger = logging.getLogger("Scaner")
        logger.setLevel(logging.INFO)
        if logger.handlers:
            return logger

        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        return logger

