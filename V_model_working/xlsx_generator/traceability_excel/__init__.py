"""Excel traceability generator for an eight-document V-model YAML suite."""

from .vmodel_source import build_matrix, validate_matrix
from .workbook import write_workbook

__all__ = ["build_matrix", "validate_matrix", "write_workbook"]
