import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codex-skills/lf-mir200-knowledge/scripts"))
import check_lf_patch as checker


class PatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "client"
        (self.root / "Wav").mkdir(parents=True)
        self.sound = self.root / "Wav" / "脚步 甲.wav"
        self.sound.write_bytes(b"abc")
        self.manifest = self.base / "hashes.sha256"
        self.line = hashlib.sha256(b"abc").hexdigest() + "  Wav/脚步 甲.wav"
        self.manifest.write_text(self.line + "\n", encoding="utf-8-sig")

    def run_check(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = checker.main(["--root", str(self.root), *args])
        return code, json.loads(out.getvalue())

    def test_multiple_roots_and_same_size_change(self):
        copy = self.base / "second"
        (copy / "Wav").mkdir(parents=True)
        alt = copy / "Wav" / self.sound.name
        alt.write_bytes(b"xyz")
        code, reports = self.run_check("--root", str(copy), "--manifest", str(self.manifest))
        self.assertEqual(code, 1)
        self.assertEqual([r["matched"] for r in reports], [1, 0])
        self.assertEqual(reports[1]["errors"][0]["reason"], "sha256_mismatch")
        self.assertEqual(alt.read_bytes(), b"xyz")
        self.assertEqual(self.sound.read_bytes(), b"abc")

    def test_invalid_or_ambiguous_manifest(self):
        for text in ["", "no hash", self.line + "\n" + self.line.upper().replace("/", "\\"),
                     self.line[:66] + "../x", self.line[:66] + "C:foo"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.manifest.write_text(text, encoding="utf8")
                checker.manifest_entries(self.manifest)

    def test_windows_paths(self):
        for name in ("..\\x", "/x", "\\\\server\\x", "C:\\x", "x:stream", "aux.txt",
                     "Wav//file", "Wav/../x", "foo./x", "x/.. /file"):
            with self.subTest(path=name), self.assertRaises(ValueError):
                checker.relative_name(name)

    def test_missing_file(self):
        self.manifest.write_text(self.line + "\n" + self.line[:66] + "missing", encoding="utf8")
        code, reports = self.run_check("--manifest", str(self.manifest))
        self.assertEqual(code, 1)
        self.assertEqual(reports[0]["errors"], [{"path": "missing", "reason": "missing_file"}])

    def test_sound_order_is_only_a_warning_and_shared_file_is_not_an_error(self):
        table = self.root / "Wav/sound.lst"
        data = ";注释\n9:\tWav\\脚步 甲.wav\n3: Wav/脚步 甲.wav\n5: Wav/脚步 甲.wav\n"
        table.write_bytes(data.encode("gbk"))
        code, reports = self.run_check("--sound", "Wav/sound.lst", "--manifest", str(self.manifest))
        result = reports[0]["sounds"][0]
        self.assertEqual(code, 0)
        self.assertEqual([w["id"] for w in result["warnings"]], [3, 5])
        self.assertEqual(result["shared"]["wav/脚步 甲.wav"], [3, 5, 9])
        self.assertEqual(table.read_bytes(), data.encode("gbk"))

    def test_sound_row_errors(self):
        table = self.root / "Wav/sound.lst"
        table.write_text("4: Wav/脚步 甲.wav\n4: missing\nwrong\n7: ../outside", encoding="utf-8-sig")
        code, reports = self.run_check("--sound", "Wav/sound.lst", "--encoding", "utf-8-sig")
        self.assertEqual(code, 1)
        reasons = [e["reason"] for e in reports[0]["sounds"][0]["errors"]]
        self.assertEqual(reasons, ["duplicate_id", "missing_file", "invalid_sound_row", "invalid_relative_path"])


if __name__ == "__main__":
    unittest.main()
