from __future__ import annotations

from core.decompressor.base_decompressor import BaseDecompressor
from core.decompressor.rar_decompressor import RarDecompressor
from core.decompressor.seven_zip_decompressor import SevenZipDecompressor
from core.decompressor.zip_decompressor import ZipDecompressor


class DecompressorFactory:
    """Фабрика для выбора подходящего декомпрессора по имени файла."""

    _decompressors: tuple[BaseDecompressor, ...] = (
        ZipDecompressor(),
        SevenZipDecompressor(),
        RarDecompressor(),
    )

    @classmethod
    def get_by_name(cls, file_name: str) -> BaseDecompressor | None:
        """Возвращает декомпрессор для файла или None, если формат не поддержан."""
        for decompressor in cls._decompressors:
            if decompressor.supports(file_name):
                return decompressor
        return None
