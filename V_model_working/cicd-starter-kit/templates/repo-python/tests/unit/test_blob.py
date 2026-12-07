"""UT của npu_tool.blob. Tên mỗi hàm là mã test trong docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx."""
import pytest

from npu_tool import blob


def NPU_UT_0101():
    """pack rồi unpack trả lại đúng dữ liệu ban đầu."""
    data = bytes(range(16))
    assert blob.unpack(blob.pack(data)) == data


def NPU_UT_0102():
    """Weights rỗng: ValueError EMPTY_INPUT."""
    with pytest.raises(ValueError, match="EMPTY_INPUT"):
        blob.pack(b"")


def NPU_UT_0103():
    """Blob sai magic: ValueError BAD_BLOB."""
    with pytest.raises(ValueError, match="BAD_BLOB"):
        blob.unpack(b"\0" * 12)
