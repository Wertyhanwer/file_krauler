from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path

from core.data.doc_record import DocRecord


class BaseExplorer(ABC):
    """Базовый класс для извлечения данных из файлов разных форматов."""

    def __init__(self, path_to_file: str) -> None:
        """Сохраняет путь к файлу и подготавливает служебные поля."""
        self._path_to_file = path_to_file
        self._path = Path(path_to_file)
        self._last_error_message = ""

    def explore_file_and_get_data(self) -> DocRecord:
        """Собирает метаданные и текст, возвращает итоговый DocRecord."""
        meta = self._get_meta_data()
        text = ""
        error = False
        self._last_error_message = ""
        try:
            text = self._get_file_data()
        except Exception as exc:
            error = True
            self._last_error_message = str(exc)

        return DocRecord(
            path=meta["path"],
            name=meta["name"],
            ext=meta["ext"],
            size_bytes=meta["size_bytes"],
            mtime=meta["mtime"],
            title=meta["title"],
            text=text,
            error=error,
        )

    def _get_meta_data(self) -> dict:
        """Извлекает стандартные метаданные файла с диска."""
        stat = self._path.stat()
        return {
            "path": str(self._path.resolve()),
            "name": self._path.name,
            "ext": self._path.suffix.lower(),
            "size_bytes": stat.st_size,
            "mtime": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "title": self._path.stem,
        }

    @abstractmethod
    def _get_file_data(self) -> str:
        """Возвращает текстовое содержимое файла в строковом виде."""
        ...

    @property
    def last_error_message(self) -> str:
        """Возвращает текст последней ошибки извлечения данных."""
        return self._last_error_message