from pathlib import Path

from core.file_explorers.base_explorer import BaseExplorer
from core.file_explorers.doc_explorer import DocExplorer
from core.file_explorers.docx_explorer import DocxExplorer
from core.file_explorers.pdf_explorer import PdfExplorer
from core.file_explorers.xls_explorer import XlsExplorer
from core.file_explorers.xlsx_explorer import XlsxExplorer


class ExplorerFactory:
    """Подбирает Explorer по расширению входного файла."""

    _map: dict[str, type[BaseExplorer]] = {
        ".pdf": PdfExplorer,
        ".doc": DocExplorer,
        ".docx": DocxExplorer,
        ".xls": XlsExplorer,
        ".xlsx": XlsxExplorer,
    }

    @classmethod
    def get_explorer(cls, file_path: str) -> BaseExplorer | None:
        """Возвращает экземпляр Explorer для файла или None, если формат не поддержан."""
        suffix = Path(file_path).suffix.lower()
        explorer_cls = cls._map.get(suffix)
        if explorer_cls is None:
            return None
        return explorer_cls(file_path)
