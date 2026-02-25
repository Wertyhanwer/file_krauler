from openpyxl import load_workbook

from core.file_explorers.base_explorer import BaseExplorer


class XlsxExplorer(BaseExplorer):
    """Извлекает текстовые данные из .xlsx листов и строк."""

    def _get_file_data(self) -> str:
        """Читает значения ячеек .xlsx и формирует строковое представление."""
        workbook = load_workbook(filename=str(self._path), data_only=True, read_only=True)
        lines: list[str] = []
        for sheet in workbook.worksheets:
            for row in sheet.iter_rows(values_only=True):
                values = [str(cell) for cell in row if cell is not None]
                if values:
                    lines.append(" | ".join(values))
        return "\n".join(lines).strip()
