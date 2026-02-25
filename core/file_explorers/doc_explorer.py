from core.file_explorers.base_explorer import BaseExplorer


class DocExplorer(BaseExplorer):
    """Извлекает текст из legacy .doc через Microsoft Word COM."""

    def _get_file_data(self) -> str:
        """Открывает .doc в Word и возвращает полный текст документа."""
        try:
            import pythoncom
            import win32com.client
        except ImportError as exc:
            raise ImportError("Для чтения .doc установи pywin32.") from exc

        pythoncom.CoInitialize()
        word = None
        document = None
        try:
            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0
            document = word.Documents.Open(str(self._path), ReadOnly=True)
            return document.Content.Text.strip()
        finally:
            if document is not None:
                document.Close(False)
            if word is not None:
                word.Quit()
            pythoncom.CoUninitialize()
