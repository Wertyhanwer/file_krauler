from __future__ import annotations

import shutil
from io import BytesIO
from pathlib import Path

from core.decompressor.base_decompressor import BaseDecompressor, DecompressItem

try:
    import rarfile
except ImportError:
    rarfile = None


class RarDecompressor(BaseDecompressor):
    """Декомпрессор для архивов формата .rar."""

    @classmethod
    def supports(cls, file_name: str) -> bool:
        """Проверяет, что файл имеет расширение .rar."""
        return Path(file_name).suffix.lower() == ".rar"

    def scan_from_path(self, archive_path: Path, archive_virtual_path: str) -> list[DecompressItem]:
        """Читает rar-архив с диска и возвращает элементы."""
        if rarfile is None:
            return []

        self._configure_rar_tool()
        with rarfile.RarFile(archive_path, mode="r") as archive_obj:
            return self._scan_archive(archive_obj, archive_virtual_path)

    def scan_from_bytes(
        self,
        archive_name: str,
        archive_bytes: bytes,
        archive_virtual_path: str,
    ) -> list[DecompressItem]:
        """Читает rar-архив из байтов и возвращает элементы."""
        if rarfile is None:
            return []

        self._configure_rar_tool()
        with rarfile.RarFile(BytesIO(archive_bytes), mode="r") as archive_obj:
            return self._scan_archive(archive_obj, archive_virtual_path)

    def _scan_archive(self, archive_obj, archive_virtual_path: str) -> list[DecompressItem]:
        """Обходит файлы внутри rar-архива и формирует DecompressItem."""
        items: list[DecompressItem] = []
        for entry_info in archive_obj.infolist():
            if entry_info.isdir():
                continue

            entry_virtual_path = f"{archive_virtual_path}!/{entry_info.filename}"
            with archive_obj.open(entry_info, "r") as nested_file:
                entry_bytes = nested_file.read()
            items.append(
                DecompressItem(
                    virtual_path=entry_virtual_path,
                    file_name=entry_info.filename,
                    file_bytes=entry_bytes,
                )
            )

        return items

    @staticmethod
    def _configure_rar_tool() -> None:
        """Настраивает путь к внешней утилите unrar/unar/7z для rarfile."""
        if rarfile is None:
            return

        project_root = Path(__file__).resolve().parents[2]
        local_candidates = (
            project_root / "tools" / "unrar" / "unrar.exe",
            project_root / "auxiliary_utilities" / "UnRAR.exe",
            project_root / "auxiliary_utilities" / "unrar.exe",
            project_root / "auxiliary_utilities" / "unrar" / "unrar.exe",
            project_root / "auxuary_utilites" / "unrar.exe",
            project_root / "auxuary utilites" / "unrar.exe",
            project_root / "auxiliary utilities" / "unrar.exe",
        )
        for candidate in local_candidates:
            if candidate.exists():
                rarfile.UNRAR_TOOL = str(candidate)
                return

        for tool_name in ("unrar", "unar", "7z"):
            resolved = shutil.which(tool_name)
            if resolved:
                rarfile.UNRAR_TOOL = resolved
                return
