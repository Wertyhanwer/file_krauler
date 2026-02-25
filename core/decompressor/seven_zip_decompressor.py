from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from core.decompressor.base_decompressor import BaseDecompressor, DecompressItem

try:
    import py7zr
except ImportError:
    py7zr = None


class SevenZipDecompressor(BaseDecompressor):
    """Декомпрессор для архивов формата .7z."""

    @classmethod
    def supports(cls, file_name: str) -> bool:
        """Проверяет, что файл имеет расширение .7z."""
        return Path(file_name).suffix.lower() == ".7z"

    def scan_from_path(self, archive_path: Path, archive_virtual_path: str) -> list[DecompressItem]:
        """Читает 7z-архив с диска и возвращает элементы."""
        if py7zr is None:
            return []

        return self._scan_archive_from_path(archive_path, archive_virtual_path)

    def scan_from_bytes(
        self,
        archive_name: str,
        archive_bytes: bytes,
        archive_virtual_path: str,
    ) -> list[DecompressItem]:
        """Читает 7z-архив из байтов и возвращает элементы."""
        if py7zr is None:
            return []

        suffix = Path(archive_name).suffix or ".7z"
        with NamedTemporaryFile(suffix=suffix, delete=False) as temp_archive:
            temp_archive.write(archive_bytes)
            temp_archive_path = Path(temp_archive.name)

        try:
            return self._scan_archive_from_path(temp_archive_path, archive_virtual_path)
        finally:
            temp_archive_path.unlink(missing_ok=True)

    def _scan_archive_from_path(self, archive_path: Path, archive_virtual_path: str) -> list[DecompressItem]:
        """Распаковывает 7z во временную директорию и собирает элементы."""
        items: list[DecompressItem] = []
        with TemporaryDirectory() as extract_dir:
            extract_path = Path(extract_dir)
            with py7zr.SevenZipFile(archive_path, mode="r") as archive_obj:
                archive_obj.extractall(path=extract_path)

            for extracted_file in extract_path.rglob("*"):
                if not extracted_file.is_file():
                    continue

                relative_name = extracted_file.relative_to(extract_path).as_posix()
                entry_virtual_path = f"{archive_virtual_path}!/{relative_name}"
                entry_bytes = extracted_file.read_bytes()
                items.append(
                    DecompressItem(
                        virtual_path=entry_virtual_path,
                        file_name=relative_name,
                        file_bytes=entry_bytes,
                    )
                )

        return items
