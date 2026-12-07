import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import generate


class GeneratorTests(unittest.TestCase):
    def test_joins_wrapped_titles_without_losing_hyphenated_words(self):
        text = """DD-BOOT-008                   Thiết kế chi tiết quá trình xử lý Linux Image và FIT image theo
                              các boot mode được hỗ trợ
Phát biểu                     Nội dung thiết kế.
Chi tiết hoá                  AD-006, AD-007

AT-008                        Kiểm tra khả năng lưu và sử dụng lại biến U-
                              Boot qua các lần khởi động
Kiểm chứng                    UR-008
"""
        designs, design_links = generate.extract_codes([text], "DD")
        tests, test_links = generate.extract_codes([text], "AT")
        self.assertEqual(designs[0]["title"],
                         "Thiết kế chi tiết quá trình xử lý Linux Image và FIT image theo các boot mode được hỗ trợ")
        self.assertEqual(tests[0]["title"],
                         "Kiểm tra khả năng lưu và sử dụng lại biến U-Boot qua các lần khởi động")
        self.assertEqual({(link["source"], link["target"]) for link in design_links},
                         {("DD-BOOT-008", "AD-006"), ("DD-BOOT-008", "AD-007")})
        self.assertEqual([(link["source"], link["target"]) for link in test_links],
                         [("AT-008", "UR-008")])

    def test_joins_parent_id_split_at_line_end(self):
        text = """AD-005                        Thiết kế Driver Layer
Đáp ứng                       SR-HW-001, SR-HW-002, SR-HW-
                              005, SR-BOOT-003
Tiêu chí đạt                  Kiểm tra interface.
"""
        definitions, relations = generate.extract_codes([text], "AD")
        self.assertEqual([item["id"] for item in definitions], ["AD-005"])
        self.assertEqual({link["target"] for link in relations},
                         {"SR-HW-001", "SR-HW-002", "SR-HW-005", "SR-BOOT-003"})

    def test_extracts_only_explicit_relationships(self):
        text = """ST-BOOT-001                 Boot test
Kiểm chứng                  SR-BOOT-001,
                            SR-BOOT-002
Điều kiện trước             ST-BOOT-002 đạt.
Các bước                    1. Kiểm tra SR-BOOT-003.
ST-BOOT-002                 Handoff test
Kiểm chứng                  SR-BOOT-003
"""
        definitions, relations = generate.extract_codes([text], "ST")
        self.assertEqual([d["id"] for d in definitions], ["ST-BOOT-001", "ST-BOOT-002"])
        self.assertEqual(
            {(r["source"], r["target"], r["kind"]) for r in relations},
            {
                ("ST-BOOT-001", "SR-BOOT-001", "verifies"),
                ("ST-BOOT-001", "SR-BOOT-002", "verifies"),
                ("ST-BOOT-002", "SR-BOOT-003", "verifies"),
            },
        )

    def test_pdf_discovery_and_missing_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            nested = root / "nested"
            nested.mkdir()
            (nested / "a.PDF").touch()
            (nested / "a.docx").touch()
            self.assertEqual(generate.pdfs_in(root), [nested / "a.PDF"])
            with self.assertRaises(generate.GeneratorError):
                generate.pdfs_in(root / "missing")

    def test_json_cannot_close_script_tag(self):
        encoded = generate.safe_json({"text": "</script><script>alert(1)</script>"})
        self.assertNotIn("<", encoded)
        self.assertEqual(generate.json.loads(encoded)["text"], "</script><script>alert(1)</script>")


if __name__ == "__main__":
    unittest.main()
