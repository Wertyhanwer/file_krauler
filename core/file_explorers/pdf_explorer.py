from pypdf import PdfReader

from core.file_explorers.base_explorer import BaseExplorer


class PdfExplorer(BaseExplorer):
    """Извлекает текст из PDF-документов постранично."""

    def _get_file_data(self) -> str:
        """Читает все страницы PDF и объединяет текст в одну строку."""
        reader = PdfReader(str(self._path))
        parts: list[str] = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        return "\n".join(parts).strip()
