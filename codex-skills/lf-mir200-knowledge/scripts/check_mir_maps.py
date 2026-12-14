"""Read-only comparison of plaintext Mir MAPs. Usage and format notes in references/mir-maps.md."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
import sys


@dataclass
class MapFile:
    data: bytes
    width: int
    height: int
    stride: int
    end: int
    sha256: str

    @classmethod
    def parse(cls, raw):
        if len(raw) < 52:
            raise ValueError("MAP 头不足 52 字节")
        width, height = struct.unpack_from("<HH", raw)
        if not width or not height:
            raise ValueError("地图宽高不能为零")
        extended = raw[18:20] == b"\r\n"
        stride = (36 if raw[28] == 6 else 14) if extended else 12
        end = 52 + width * height * stride
        # Some classic maps carry complete extra records beyond their declared grid.
        tail_ok = (stride == 12 and raw[4:18] == b"\rLegend of mir"
                   and (len(raw) - end) % 12 == 0)
        if len(raw) < end or (len(raw) > end and not tail_ok):
            raise ValueError(f"尺寸或记录格式无法确认，预期 {end} 字节，实际 {len(raw)}")
        return cls(raw, width, height, stride, end, hashlib.sha256(raw).hexdigest())

    def describe(self):
        return {"width": self.width, "height": self.height, "stride": self.stride,
                "tail_bytes": len(self.data) - self.end, "sha256": self.sha256}

    def flags(self, offset):
        # Diagnostic bitmask, not the engine's final cell flag.
        return (self.data[offset + 1] >> 7) | ((self.data[offset + 5] >> 7) << 1)

    def point(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise ValueError(f"坐标 ({x},{y}) 超出 {self.width}×{self.height}")
        pos = 52 + (x * self.height + y) * self.stride
        return {"x": x, "y": y, "block_mask": self.flags(pos),
                "door_index_raw": self.data[pos + 6], "door_offset_raw": self.data[pos + 7]}


def compare(server, client, limit):
    """Require exact file identity. Explain comparable cell differences separately."""
    if server.sha256 == client.sha256:
        return {"status": "identical"}
    result = {"status": "different",
              "header_changed": server.data[:52] != client.data[:52],
              "tail_changed": server.data[server.end:] != client.data[client.end:]}
    if (server.width, server.height) != (client.width, client.height):
        result["reason"] = "尺寸不同，跳过逐格对比"
        return result
    changed = masks = doors = server_only = client_only = 0
    samples = {"server_blocked_client_open": [], "client_blocked_server_open": [],
               "other_block_mask_changes": [], "door_changes": [], "other_records": []}
    a, b = server.data, client.data
    for i in range(server.width * server.height):
        j, k = 52 + i * server.stride, 52 + i * client.stride
        if a[j:j + server.stride] == b[k:k + client.stride]:
            continue
        changed += 1
        left, right = server.flags(j), client.flags(k)
        door = a[j+6:j+8] != b[k+6:k+8]
        masks += left != right
        doors += door
        if left and not right:
            server_only += 1
            kind = "server_blocked_client_open"
        elif right and not left:
            client_only += 1
            kind = "client_blocked_server_open"
        elif left != right:
            kind = "other_block_mask_changes"
        elif door:
            kind = "door_changes"
        else:
            kind = "other_records"
        if len(samples[kind]) < limit:
            x, y = divmod(i, server.height)
            samples[kind].append({"x": x, "y": y, "server_mask": left, "client_mask": right})
    result.update(stride_changed=server.stride != client.stride, changed_cells=changed,
                  block_mask_changes=masks, door_changes=doors,
                  server_blocked_client_open=server_only, client_blocked_server_open=client_only,
                  samples={key: val for key, val in samples.items() if val})
    return result


def map_index(folder):
    entries = {}
    for path in folder.iterdir():
        if path.is_file() and path.suffix.lower() == ".map":
            key = path.name.casefold()
            if key in entries:
                raise ValueError(f"同目录存在大小写重名 MAP，无法确认加载对象 {path}")
            entries[key] = path
    return entries


def lookup_name(label):
    if label.lower().endswith(".map"):
        label = label[:-4]
    if not label.strip() or label in (".", "..") or any(c in label for c in "/\\:*?"):
        raise ValueError(f"请传物理地图文件名或编号 {label!r}")
    return label + ".map"


def inspect_file(path, points, row):
    row["path"] = str(path)
    item = MapFile.parse(path.read_bytes())
    row.update(item.describe())
    if points:
        row["points"] = [item.point(x, y) for x, y in points]
    return item


def main(argv=None):
    parser = argparse.ArgumentParser(description="只读检查 MAP 双端一致性。目录直接指向存放 .map 的层级。")
    parser.add_argument("--server", type=Path, required=True, help="服务端实际 MapDir")
    parser.add_argument("--client", type=Path, required=True, action="append",
                        help="实际客户端或补丁地图目录，可重复")
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--maps", nargs="+", help="本次要核对的物理地图编号，可带 .map")
    choice.add_argument("--all-server", action="store_true", help="核对服务端目录每一份地图")
    parser.add_argument("--point", type=int, nargs=2, metavar=("X", "Y"), action="append",
                        help="附加输出指定格的静态阻挡与门字节，可重复")
    parser.add_argument("--limit", type=int, default=6, help="每类差异最多列出多少个坐标")
    opts = parser.parse_args(argv)
    if opts.limit < 0:
        parser.error("--limit 不能为负")
    try:
        base = opts.server.resolve(strict=True)
        peers = [p.resolve(strict=True) for p in opts.client]
        if base in peers:
            parser.error("服务端和客户端指向同一目录，请核对真实加载路径")
        sources = map_index(base)
        targets = [(p, map_index(p)) for p in peers]
        names = ([lookup_name(n) for n in opts.maps] if opts.maps
                 else sorted(p.name for p in sources.values()))
        if not names:
            parser.error("服务端目录没有地图，无法确认一致性")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    code = 0
    for name in names:
        key = name.casefold()
        row = {"map": name, "server": {}, "clients": []}
        try:
            origin = inspect_file(sources.get(key, base / name), opts.point, row["server"])
        except (OSError, ValueError) as error:
            code = 2
            row["server"]["error"] = str(error)
        else:
            for folder, entries in targets:
                entry = {}
                row["clients"].append(entry)
                try:
                    item = inspect_file(entries.get(key, folder / name), opts.point, entry)
                    entry.update(compare(origin, item, opts.limit))
                    if entry["status"] != "identical":
                        code = max(code, 1)
                except (OSError, ValueError) as error:
                    code = 2
                    entry.update(status="error", error=str(error))
        print(json.dumps(row, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
