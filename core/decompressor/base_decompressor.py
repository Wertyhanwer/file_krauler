from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DecompressItem:
    """Описывает один файл, извлечённый из архива, с его байтами и виртуальным путём."""

    virtual_path: str
    file_name: str
    file_bytes: bytes


class BaseDecompressor(ABC):
    """Базовый интерфейс декомпрессоров для разных архивных форматов."""

    @classmethod
    @abstractmethod
    def supports(cls, file_name: str) -> bool:
        """Проверяет, поддерживает ли декомпрессор указанный формат."""
        ...

    @abstractmethod
    def scan_from_path(self, archive_path: Path, archive_virtual_path: str) -> list[DecompressItem]:
        """Сканирует архив по пути и возвращает список извлечённых элементов."""
        ...

    @abstractmethod
    def scan_from_bytes(
        self,
        archive_name: str,
        archive_bytes: bytes,
        archive_virtual_path: str,
    ) -> list[DecompressItem]:
        """Сканирует архив из байтов и возвращает список извлечённых элементов."""
        ...
