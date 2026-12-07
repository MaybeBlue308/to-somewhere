"""Workbook layout for the eight V-model documents."""

from pathlib import Path

TOOL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DOCS = TOOL_ROOT.parent / "yaml"
DEFAULT_OUTPUT = TOOL_ROOT.parent / "output/xlsx/VModel_Traceability_Matrix_V0.1.xlsx"
SOURCES = {
    "UR": "urs_user_requirements.yaml", "SR": "srs_system_requirements.yaml",
    "AD": "sad_sw_architecture.yaml", "DD": "dds_sw_detailed_design.yaml",
    "AT": "ats_acceptance_test_specification.yaml", "ST": "sts_system_test_specification.yaml",
    "IT": "its_integration_test_specification.yaml", "UT": "uts_unit_test_specification.yaml",
}
PARENT = {"SR": ("UR", "derives"), "AD": ("SR", "satisfies"),
          "DD": ("AD", "refines"), "AT": ("UR", "verifies"),
          "ST": ("SR", "verifies"), "IT": ("AD", "verifies"),
          "UT": ("DD", "verifies")}
HEADERS = {kind: ["ID", "Parent IDs", "Title", "Description / Objective", "Preconditions / Status",
                  "Procedure", "Expected / Acceptance", "Evidence Required"] for kind in SOURCES}
TABLE_NAMES = {kind: f"VModel{kind}Table" for kind in SOURCES}
PREFERRED_WIDTHS = {"ID": 20, "Parent IDs": 38, "Title": 55, "Description / Objective": 85,
                    "Preconditions / Status": 85, "Procedure": 100,
                    "Expected / Acceptance": 85, "Evidence Required": 75}
