from __future__ import annotations

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from core.decompressor.base_decompressor import BaseDecompressor, DecompressItem


class ZipDecompressor(BaseDecompressor):
    """Декомпрессор для архивов формата .zip."""

    @classmethod
    def supports(cls, file_name: str) -> bool:
        """Проверяет, что файл имеет расширение .zip."""
        return Path(file_name).suffix.lower() == ".zip"

    def scan_from_path(self, archive_path: Path, archive_virtual_path: str) -> list[DecompressItem]:
        """Читает zip-архив с диска и возвращает элементы."""
        with ZipFile(archive_path, "r") as archive_obj:
            return self._scan_archive(archive_obj, archive_virtual_path)

    def scan_from_bytes(
        self,
        archive_name: str,
        archive_bytes: bytes,
        archive_virtual_path: str,
    ) -> list[DecompressItem]:
        """Читает zip-архив из байтов и возвращает элементы."""
        with ZipFile(BytesIO(archive_bytes), "r") as archive_obj:
            return self._scan_archive(archive_obj, archive_virtual_path)

    def _scan_archive(self, archive_obj: ZipFile, archive_virtual_path: str) -> list[DecompressItem]:
        """Обходит файлы внутри zip-архива и формирует DecompressItem."""
        items: list[DecompressItem] = []
        for entry_info in archive_obj.infolist():
            if entry_info.is_dir():
                continue

            entry_virtual_path = f"{archive_virtual_path}!/{entry_info.filename}"
            entry_bytes = archive_obj.read(entry_info.filename)
            items.append(
                DecompressItem(
                    virtual_path=entry_virtual_path,
                    file_name=entry_info.filename,
                    file_bytes=entry_bytes,
                )
            )

        return items
