"""Đóng gói weight thành blob có header (module ví dụ của template). @trace NPU_DD_0101"""
import struct

MAGIC = 0x4E505542  # "NPUB"


def pack(weights: bytes) -> bytes:
    """Header 8 byte (magic, size) rồi đến dữ liệu; weights rỗng là lỗi."""
    if not weights:
        raise ValueError("EMPTY_INPUT")
    return struct.pack("<II", MAGIC, len(weights)) + weights


def unpack(blob: bytes) -> bytes:
    magic, size = struct.unpack_from("<II", blob)
    if magic != MAGIC or size != len(blob) - 8:
        raise ValueError("BAD_BLOB")
    return blob[8:]
