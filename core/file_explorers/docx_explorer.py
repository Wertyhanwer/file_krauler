from docx import Document

from core.file_explorers.base_explorer import BaseExplorer


class DocxExplorer(BaseExplorer):
    """Извлекает текст из .docx через python-docx."""

    def _get_file_data(self) -> str:
        """Читает абзацы документа и объединяет их в одну строку."""
        document = Document(str(self._path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()
