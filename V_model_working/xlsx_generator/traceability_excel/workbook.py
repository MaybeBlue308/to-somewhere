"""Render a validated matrix as a styled XLSX workbook."""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo

from .vmodel_schema import HEADERS, PREFERRED_WIDTHS, TABLE_NAMES
from .vmodel_source import Matrix


def write_workbook(matrix: Matrix, output: Path, project_name: str = "V-model") -> None:
    workbook = Workbook()
    workbook.remove(workbook.active)
    workbook.properties.title = f"{project_name} Traceability Matrix"
    workbook.properties.subject = "UR to SR to AD to DD and AT/ST/IT/UT traceability"
    workbook.properties.creator = project_name

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)
    thin_border = Border(bottom=Side(style="thin", color="B4C6E7"))

    for sheet_name, rows in matrix.items():
        worksheet = workbook.create_sheet(sheet_name)
        worksheet.freeze_panes = "A2"
        worksheet.sheet_view.showGridLines = False
        worksheet.append(HEADERS[sheet_name])
        for row in rows:
            worksheet.append(row)

        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        worksheet.row_dimensions[1].height = 32

        for row in worksheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                cell.border = thin_border
            worksheet.row_dimensions[row[0].row].height = 72

        for index, heading in enumerate(HEADERS[sheet_name], 1):
            column = worksheet.cell(1, index).column_letter
            worksheet.column_dimensions[column].width = PREFERRED_WIDTHS.get(heading, 30)

        if rows:
            table = Table(displayName=TABLE_NAMES[sheet_name], ref=worksheet.dimensions)
            table.tableStyleInfo = TableStyleInfo(
                name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False,
                showRowStripes=True, showColumnStripes=False,
            )
            worksheet.add_table(table)

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f".{output.name}.tmp.xlsx")
    workbook.save(temporary)
    temporary.replace(output)
