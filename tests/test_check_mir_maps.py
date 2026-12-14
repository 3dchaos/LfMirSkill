"""Static fixtures only. No game, server or external artwork needed."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codex-skills" /
                       "lf-mir200-knowledge" / "scripts"))
from check_mir_maps import MapFile, compare, main


def fixture(stride=14, width=2, height=3):
    data = bytearray(52 + width * height * stride)
    struct.pack_into("<HH", data, 0, width, height)
    data[4:18] = b"\rLegend of mir"
    if stride != 12:
        data[4] = 15
        data[18:20] = b"\r\n"
        data[28] = 6 if stride == 36 else 2
    return data


class MapVerification(unittest.TestCase):
    def test_column_order_and_direction(self):
        for stride in (12, 14, 36):
            with self.subTest(stride=stride):
                a, b = fixture(stride), fixture(stride)
                a[52 + 4 * stride + 1] = 128    # (1,1) on a 2 x 3 map
                b[52 + 2 * stride + 5] = 128    # (0,2)
                a[52 + 1] = b[52 + 5] = 128    # both blocked, different layers
                a[52 + stride + 6] = 129
                a[52 + 3 * stride + 3] = 128   # middle layer is not a blocker
                game = MapFile.parse(a)
                result = compare(game, MapFile.parse(b), 2)
                self.assertEqual(game.point(1, 1)["block_mask"], 1)
                self.assertEqual(result["block_mask_changes"], 3)
                self.assertEqual(result["server_blocked_client_open"], 1)
                self.assertEqual(result["client_blocked_server_open"], 1)
                self.assertEqual(result["door_changes"], 1)
                self.assertEqual(result["changed_cells"], 5)
                point = result["samples"]["client_blocked_server_open"][0]
                self.assertEqual((point["x"], point["y"]), (0, 2))
                with self.assertRaises(ValueError):
                    game.point(-1, 1)

    def test_header_tail_and_extension_must_match(self):
        a = fixture(12)
        b = a + bytes(12)
        b[20] = 1
        result = compare(MapFile.parse(a), MapFile.parse(b), 0)
        self.assertTrue(result["header_changed"] and result["tail_changed"])
        self.assertEqual(result["changed_cells"], 0)
        self.assertEqual(result["status"], "different")
        c = fixture(36)
        c[-1] = 5
        result = compare(MapFile.parse(c), MapFile.parse(fixture(36)), 0)
        self.assertEqual(result["changed_cells"], 1)
        self.assertEqual(result["block_mask_changes"], 0)
        self.assertEqual(result["samples"], {})

    def test_formats_and_lengths(self):
        for data in (b"", fixture(12)[:-1], fixture(14) + b"x", fixture(36, 0, 1)):
            with self.assertRaises(ValueError):
                MapFile.parse(data)
        a = MapFile.parse(fixture(12))
        b = MapFile.parse(fixture(14))
        result = compare(a, b, 3)
        self.assertTrue(result["stride_changed"])
        self.assertEqual(result["block_mask_changes"], 0)
        resized = MapFile.parse(fixture(12, 3, 2))
        self.assertNotIn("changed_cells", compare(a, resized, 1))

    def test_multiple_destinations_and_leading_zeros(self):
        with tempfile.TemporaryDirectory() as temp:
            server, patch, installed = [Path(temp) / p for p in ("服", "补丁", "客户端")]
            for folder in (server, patch, installed):
                folder.mkdir()
                (folder / "0102.map").write_bytes(fixture())
            args = ["--server", str(server), "--client", str(patch), "--client", str(installed)]
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(args + ["--all-server"]), 0)
            self.assertEqual(len(json.loads(buf.getvalue())["clients"]), 2)
            change = fixture()
            change[53] = 128
            (installed / "0102.map").write_bytes(change)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(args + ["--maps", "0102", "--point", "0", "0"]), 1)
                self.assertEqual(main(args + ["--maps", "102"]), 2)
                self.assertEqual(main(args + ["--maps", "0102", "missing.map"]), 2)
                (installed / "0102.map").write_bytes(b"")
                self.assertEqual(main(args + ["--maps", "0102.map"]), 2)
            self.assertEqual((server / "0102.map").read_bytes(), fixture())


if __name__ == "__main__":
    unittest.main()
