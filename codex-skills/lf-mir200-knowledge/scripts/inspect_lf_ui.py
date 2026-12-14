#!/usr/bin/env python3
"""Read-only LF NewUI header and 20220522 launcher skin inspection. No image extraction."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib

SIGNATURE = bytes.fromhex("40dbaee67043f94b96d5457d91ac8736")
MAX_BYTES = 128 * 1024 * 1024
PAGES = (
    ("登录器主界面", 30, (0, 1, *range(12, 21))),
    ("游戏设置", 15, (9, 10, 12, 13, 14)),
    ("注册新账户", 15, (13, 14)),
    ("修改密码", 15, (13, 14)),
    ("找回密码", 21, (19, 20)),
    ("编辑游戏", 20, (14, 15, 16, 17, 18)),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Reader:
    def __init__(self, data, offset):
        self.data = memoryview(data)
        self.pos = offset

    def take(self, size):
        start = self.pos
        require(0 <= size <= len(self.data) - start, f"字段越界 @ {start}")
        self.pos += size
        return self.data[start:self.pos]

    def uint(self, size=4):
        return int.from_bytes(self.take(size), "little")

    def tag(self):
        size = self.uint()
        require(size <= 32, f"图片类型长度异常 @ {self.pos - 4}")
        return bytes(self.take(size)).decode("ascii").lower()


def newui_header(data):
    require(len(data) >= 56, "文件头不完整")
    groups, version, count = struct.unpack_from("<HII", data, 38)
    require(version == 20221028, f"无法识别的文件或 NewUI 版本 {version}")
    require(0 < groups <= count, "分组或控件数异常")
    stream = Reader(data, 56)
    for _ in range(groups):
        stream.take(stream.uint())
    require(len(data) - stream.pos >= count * (40 + 48), "控件数超过剩余数据可容纳的上限")
    return dict(format="NewUI", scope="header_and_group_table_only", version=version,
                client_type=data[36], groups=groups, controls=count, first_record=stream.pos)


def image_type(blob):
    if not blob:
        return "empty"
    for sig, name in ((b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpg"), (b"BM", "bmp")):
        if blob[:len(sig)] == sig:
            return name
    raise ValueError("未识别的图片签名")


def skin(data, details):
    require(len(data) >= 29, "皮肤文件头不完整")
    version, size, stored = struct.unpack_from("<III", data, 16)
    require(version == 20220522, f"不支持的皮肤版本 {version}")
    require(size == len(data) - 28, "正文长度不匹配")
    actual = zlib.crc32(memoryview(data)[28:], 0x24399977 ^ 0xffffffff) & 0xffffffff
    require(actual == stored, "皮肤 CRC 不符")
    stream = Reader(data, 29)
    pages = []
    slots = []

    def picture(owner, state, expected=None):
        start = stream.pos
        blob = stream.take(stream.uint(8))
        kind = image_type(blob)
        if expected and kind != "empty":
            require(kind == expected, f"图片类型与签名不一致 @ {start}")
        slots.append(dict(owner=owner, state=state, offset=start + 8, size=len(blob), type=kind))

    def buttons(ids):
        types = iter(stream.take(4 * len(ids)))
        for index in ids:
            for state in ("default", "hover", "pressed", "disabled"):
                code = next(types)
                require(code in (0, 2), f"未验证的按钮图片类型 {code}")
                picture(index, state, "png" if code == 2 else "bmp")

    for page, (name, total, ids) in enumerate(PAGES):
        first = len(slots)
        visible_count = 23 if page == 0 else total
        controls = []
        for index in range(total):
            start = stream.pos
            raw = stream.take(55)
            if index >= visible_count:
                continue
            require(raw[16] <= 20 and raw[46] <= 1, f"控件字段异常 @ {start}")
            controls.append(dict(index=index, offset=start, box=struct.unpack_from("<4i", raw),
                                 visible=bool(raw[46])))
        if page == 0:
            stream.take(76 + 19 + 13 + 13)
        elif page == 5:
            stream.take(19)
        picture("background", "normal", stream.tag())
        if page == 0:
            stream.take(96)
        elif page in (2, 3, 4):
            picture(total - 5, "image", stream.tag())
        buttons(ids)
        if page == 0:
            for bar in (8, 10):
                for part in ("track", "fill"):
                    picture(bar, part, "bmp")
            buttons((22,))
        info = dict(name=name, records=total, editable=len(controls), slots=len(slots) - first)
        if details:
            info.update(controls=controls, images=slots[first:])
        pages.append(info)
    require(stream.pos == len(data), f"存在未知尾段 @ {stream.pos}")
    return dict(format="loginskin", scope="layout_and_stream_signatures", version=version,
                crc32=f"{stored:08x}", pages=pages, editable=sum(p["editable"] for p in pages),
                slots=len(slots), images=sum(bool(p["size"]) for p in slots))


def inspect(data, details=False):
    require(len(data) <= MAX_BYTES, "文件超过 128 MiB")
    result = skin(data, details) if data.startswith(SIGNATURE) else newui_header(data)
    result.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--details", action="store_true", help="列出皮肤控件矩形和图片流索引")
    args = parser.parse_args(argv)
    results = []
    failed = False
    for path in args.files:
        try:
            with path.open("rb") as src:
                item = inspect(src.read(MAX_BYTES + 1), args.details)
        except (OSError, ValueError) as exc:
            item = {"error": str(exc)}
            failed = True
        results.append({"file": str(path), **item})
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
