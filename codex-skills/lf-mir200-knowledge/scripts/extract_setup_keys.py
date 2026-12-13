#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 M2Share.pas 导出 !Setup.txt 全量键表（Markdown）。

用法:
    python scripts/extract_setup_keys.py --pas <M2Share.pas> --out <输出.md>

原理: 扫描所有 Config.Read{Integer,String,Bool}('节','键',默认值) 调用点,
按 (节,键) 去重, 取同行或上方 3 行内的注释作为说明。
输出为「分节 → 键表」的 Markdown 表格, 头部说明需人工维护, 本脚本只产出表格。
"""
import argparse
import collections
import re

READ_RE = re.compile(
    r"Config\.Read(Integer|String|Bool)\s*\(\s*'([^']*)'\s*,\s*'([^']*)'\s*,\s*([^)]*)\)"
)


def collect(src_path):
    lines = open(src_path, encoding="utf-8", errors="replace").read().split("\n")
    seen = {}
    for i, line in enumerate(lines, 1):
        for m in READ_RE.finditer(line):
            key = (m.group(2), m.group(3))
            if key in seen:
                continue
            cmt = ""
            q = line.find("//")
            if q >= 0:
                cmt = line[q + 2:].strip()
            for back in (2, 3, 4):
                if cmt or i - back < 0:
                    break
                prev = lines[i - back].strip()
                if prev.startswith("//"):
                    cmt = prev[2:].strip()
                elif prev.startswith("{") and prev.endswith("}"):
                    cmt = prev[1:-1].strip()
            seen[key] = (m.group(1), m.group(4).strip(), cmt)
    return seen


def render(seen):
    secs = collections.OrderedDict()
    for (sec, key), (typ, dflt, cmt) in seen.items():
        secs.setdefault(sec, []).append((key, typ, dflt, cmt))
    out = []
    for sec, rows in secs.items():
        rows.sort()
        out.append("\n### [%s]（%d 项）\n\n| 键 | 类型 | 默认值 | 源码说明 |\n|---|---|---|---|\n" % (sec, len(rows)))
        for key, typ, dflt, cmt in rows:
            d = dflt.replace("|", "\\|")[:40]
            c = cmt.replace("|", "\\|")[:120] or "—"
            out.append("| `%s` | %s | `%s` | %s |\n" % (key, typ, d, c))
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pas", required=True, help="M2Share.pas 路径")
    ap.add_argument("--out", required=True, help="输出 Markdown 路径")
    args = ap.parse_args()
    seen = collect(args.pas)
    table = render(seen)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(table)
    secs = collections.Counter(k[0] for k in seen)
    print("唯一键: %d" % len(seen))
    print("分节: %s" % dict(secs))
    print("写出: %s" % args.out)


if __name__ == "__main__":
    main()
