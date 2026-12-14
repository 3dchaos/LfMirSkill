"""Generated structural fixtures. No game assets or real user configuration."""
import json
import struct
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codex-skills" /
                       "lf-mir200-knowledge" / "scripts"))
import inspect_lf_ui as ui
import lf_kb


def stream(payload=b""):
    return struct.pack("<Q", len(payload)) + payload


def tagged(payload):
    return struct.pack("<I", 3) + b"png" + stream(payload)


def wrap(body):
    crc = zlib.crc32(body, 0xDBC66688) & 0xFFFFFFFF
    return ui.SIGNATURE + struct.pack("<III", 20220522, len(body), crc) + body


def skin_fixture():
    # These opaque bytes have image signatures only. No pixels are decoded.
    marker = tagged(b"\x89PNG\r\n\x1a\nBM")
    button = bytes(4) + stream(b"BM") + stream() * 3
    body = bytearray(1 + 30 * 55 + 121)
    struct.pack_into("<4i", body, 1 + 12 * 55, -8, 210, 139, 45)
    body += marker + bytes(96) + bytes([2]) + bytes(43)
    body += stream(b"\x89PNG\r\n\x1a\n" + bytes(14)) + stream() * 43
    body += stream() * 4 + button
    body += bytes(15 * 55) + marker + bytes(20) + stream() * 20
    for count in (15, 15, 21):
        body += bytes(count * 55) + marker + marker + bytes(8) + stream() * 8
    body += bytes(20 * 55 + 19) + marker + bytes(20) + stream() * 20
    return body


class UiTest(unittest.TestCase):
    def test_layout_and_stream_boundaries(self):
        data = wrap(skin_fixture())
        result = ui.inspect(data, True)
        self.assertEqual((109, 125, 11), (result["editable"], result["slots"], result["images"]))
        self.assertEqual([53, 21, 10, 10, 10, 21], [p["slots"] for p in result["pages"]])
        self.assertEqual((-8, 210, 139, 45), result["pages"][0]["controls"][12]["box"])
        self.assertEqual(len(data), result["pages"][-1]["images"][-1]["offset"])
        self.assertEqual(22, result["pages"][0]["images"][-1]["owner"])

    def test_reject_even_if_crc_recomputed(self):
        body = skin_fixture()
        wrong_type = body.copy()
        wrong_type[1800 - 28 + 7] = 255
        for bad in (body[:-1], body + b"?", wrong_type):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                ui.inspect(wrap(bad))
        body[1 + 46] = 2
        with self.assertRaises(ValueError):
            ui.inspect(wrap(body))

    def test_checksum_and_unsupported_version(self):
        data = bytearray(wrap(skin_fixture()))
        data[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "CRC"):
            ui.inspect(data)
        data[16] ^= 1
        with self.assertRaisesRegex(ValueError, "版本"):
            ui.inspect(data)

    def test_newui_group_byte_length(self):
        header = bytearray(56)
        struct.pack_into("<HII", header, 38, 1, 20221028, 2)
        name = "测试".encode("gbk")
        data = bytes(header) + struct.pack("<I", len(name)) + name + bytes(176)
        self.assertEqual(64, ui.inspect(data)["first_record"])
        with self.assertRaises(ValueError):
            ui.inspect(data[:-1])
        with self.assertRaises(ValueError):
            ui.inspect(data[:56] + b"\xff" * 4)

    def test_batch_is_read_only_and_reports_bad_input(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "loginskin"
            original = wrap(skin_fixture())
            path.write_bytes(original)
            output = StringIO()
            with redirect_stdout(output):
                status = ui.main([str(path), str(path) + ".missing"])
            rows = json.loads(output.getvalue())
            self.assertEqual(1, status)
            self.assertEqual(109, rows[0]["editable"])
            self.assertIn("error", rows[1])
            self.assertEqual(original, path.read_bytes())
            self.assertEqual([path], list(Path(t).iterdir()))

    def test_explicit_repo_root(self):
        with tempfile.TemporaryDirectory() as t:
            packaged = Path(t) / "codex-skills" / "lf-mir200-knowledge"
            kb = packaged / "knowledge_base"
            kb.mkdir(parents=True)
            (kb / "index.md").write_text("fixture", encoding="utf-8")
            self.assertEqual(lf_kb.find_root(explicit_root=t).root, packaged.resolve())

    def test_reference_search_section_line(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            path = root / "note.md"
            path.write_text("# 主标题\n## 未命中\nabc\n## 选中\n~~~txt\n# example\n~~~\n校验样本\n",
                            encoding="utf-8")
            hits = lf_kb.search_records(lf_kb.reference_records(root), "校验样本")
            self.assertEqual(1, len(hits))
            self.assertEqual("4", hits[0]["line"])
            self.assertIn("选中", hits[0]["title"])
            self.assertEqual("references/note.md", hits[0]["relative_path"])


if __name__ == "__main__":
    unittest.main()
