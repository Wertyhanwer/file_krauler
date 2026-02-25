import xlrd

from core.file_explorers.base_explorer import BaseExplorer


class XlsExplorer(BaseExplorer):
    """Извлекает данные из .xls с fallback между xlrd и Excel COM."""

    def _get_file_data(self) -> str:
        """Пытается прочитать .xls через xlrd, затем через COM при ошибке."""
        try:
            return self._read_with_xlrd()
        except Exception:
            return self._read_with_excel_com()

    def _read_with_xlrd(self) -> str:
        """Читает .xls через xlrd и объединяет строки в текст."""
        workbook = xlrd.open_workbook(str(self._path))
        lines: list[str] = []
        for sheet in workbook.sheets():
            for row_index in range(sheet.nrows):
                row_values = [str(cell) for cell in sheet.row_values(row_index) if cell not in ("", None)]
                if row_values:
                    lines.append(" | ".join(row_values))
        return "\n".join(lines).strip()

    def _read_with_excel_com(self) -> str:
        """Читает .xls через Microsoft Excel COM."""
        try:
            import pythoncom
            import win32com.client
        except ImportError as exc:
            raise ImportError("Для fallback чтения .xls нужен pywin32.") from exc

        pythoncom.CoInitialize()
        excel = None
        workbook = None
        try:
            excel = win32com.client.Dispatch("Excel.Application")
            excel.Visible = False
            excel.DisplayAlerts = False
            workbook = excel.Workbooks.Open(str(self._path))
            lines: list[str] = []
            for sheet in workbook.Worksheets:
                used_range = sheet.UsedRange
                values = used_range.Value
                if values is None:
                    continue

                rows = values if isinstance(values, tuple) else ((values,),)
                for row in rows:
                    cells = row if isinstance(row, tuple) else (row,)
                    row_values = [str(cell) for cell in cells if cell not in ("", None)]
                    if row_values:
                        lines.append(" | ".join(row_values))

            return "\n".join(lines).strip()
        finally:
            if workbook is not None:
                workbook.Close(False)
            if excel is not None:
                excel.Quit()
            pythoncom.CoUninitialize()
