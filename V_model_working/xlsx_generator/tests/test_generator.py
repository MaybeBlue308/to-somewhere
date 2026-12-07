"""Contract tests for the V-model Excel generator."""

import tempfile
import unittest
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openpyxl import load_workbook

from traceability_excel.vmodel_schema import DEFAULT_DOCS, HEADERS
from traceability_excel.vmodel_source import build_matrix, validate_matrix
from traceability_excel.workbook import write_workbook


class ExcelGeneratorTest(unittest.TestCase):
    def test_source_counts_and_parent_links(self):
        matrix = build_matrix(DEFAULT_DOCS)
        self.assertEqual(
            {sheet: len(rows) for sheet, rows in matrix.items()},
            {"UR": 4, "SR": 31, "AD": 16, "DD": 37,
             "AT": 4, "ST": 31, "IT": 20, "UT": 43},
        )

    def test_workbook_has_expected_sheets_and_headers(self):
        matrix = build_matrix(DEFAULT_DOCS)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "matrix.xlsx"
            write_workbook(matrix, output)
            workbook = load_workbook(output, read_only=False, data_only=True)
            self.assertEqual(workbook.sheetnames, list(HEADERS))
            for sheet_name, headers in HEADERS.items():
                worksheet = workbook[sheet_name]
                self.assertEqual([cell.value for cell in worksheet[1]], headers)
                self.assertEqual(worksheet.max_row - 1, len(matrix[sheet_name]))
                self.assertEqual(worksheet.freeze_panes, "A2")

    def test_missing_parent_is_rejected(self):
        matrix = deepcopy(build_matrix(DEFAULT_DOCS))
        matrix["UT"][0][1] = "DD-BOOT-999"
        with self.assertRaisesRegex(ValueError, "invalid DD parent"):
            validate_matrix(matrix)


if __name__ == "__main__":
    unittest.main()
