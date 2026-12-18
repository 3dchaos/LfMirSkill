"""Read-only LF patch checks. No server, DLL, archive extraction or file changes."""
import argparse
import hashlib
import json
import re
from pathlib import Path, PureWindowsPath


def relative_name(value):
    """Use Windows path rules even when inspecting a copy on another OS."""
    name = value.replace("\\", "/")
    parts = name.split("/")
    if (any(p in ("", ".", "..") or p.rstrip(" .") != p or PureWindowsPath(p).is_reserved()
            for p in parts) or re.search(r'[<>:"|?*\x00-\x1f]', name)):
        raise ValueError("invalid_relative_path")
    return name


def inside(root, name):
    path = (root / relative_name(name)).resolve()
    if root not in path.parents:
        raise ValueError("outside_root")
    return path


def manifest_entries(path):
    entries = {}
    names = set()
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r"([A-Fa-f0-9]{64})  (.+)", line)
        if not match:
            raise ValueError(f"invalid_manifest_line {number}")
        name = relative_name(match[2])
        if name.casefold() in names:
            raise ValueError(f"duplicate_manifest_path {number}")
        names.add(name.casefold())
        entries[name] = match[1].lower()
    if not entries:
        raise ValueError("empty_manifest")
    return entries


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def sound_audit(root, table, encoding):
    errors, warnings, seen, by_path = [], [], {}, {}
    lines = inside(root, table).read_text(encoding=encoding).splitlines()
    highest = None
    for line_no, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith((";", "#", "//")):
            continue
        match = re.fullmatch(r"([0-9]{1,10})\s*:\s*(.+)", line)
        if not match:
            errors.append({"line": line_no, "reason": "invalid_sound_row"})
            continue
        key, name = int(match[1]), match[2]
        if key in seen:
            errors.append({"line": line_no, "id": key, "reason": "duplicate_id", "first": seen[key]})
        else:
            seen[key] = line_no
        if highest is not None and key < highest:
            warnings.append({"line": line_no, "id": key, "reason": "out_of_order", "prior_max": highest})
        highest = max(key, highest) if highest is not None else key
        try:
            name = relative_name(name)
            if not inside(root, name).is_file():
                raise ValueError("missing_file")
        except (ValueError, OSError, RuntimeError) as exc:
            errors.append({"line": line_no, "id": key, "reason": str(exc)})
            continue
        by_path.setdefault(name.casefold(), set()).add(key)
    if not seen:
        errors.append({"reason": "no_sound_rows"})
    return {"table": table, "unique_ids": len(seen), "errors": errors, "warnings": warnings,
            "shared": {p: sorted(ids) for p, ids in by_path.items() if len(ids) > 1}}


def audit(root, entries, sounds, encoding):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root_not_directory")
    result = {"root": str(root), "matched": 0, "errors": [], "sounds": []}
    for name, expected in entries.items():
        try:
            file = inside(root, name)
            if not file.is_file():
                raise ValueError("missing_file")
            actual = digest(file)
        except (OSError, ValueError, RuntimeError) as exc:
            result["errors"].append({"path": name, "reason": str(exc)})
            continue
        if actual == expected:
            result["matched"] += 1
        else:
            result["errors"].append({"path": name, "reason": "sha256_mismatch", "actual": actual})
    for table in sounds:
        try:
            result["sounds"].append(sound_audit(root, table, encoding))
        except (OSError, ValueError, RuntimeError) as exc:
            result["errors"].append({"table": table, "reason": str(exc)})
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="只读核对 LF 补丁清单和音效编号，不加载插件。")
    parser.add_argument("--root", action="append", type=Path, required=True, help="补丁或客户端根，可重复")
    parser.add_argument("--manifest", type=Path, help="UTF-8 SHA-256 双空格相对路径清单")
    parser.add_argument("--sound", action="append", default=[], help="音效表相对路径，可重复")
    parser.add_argument("--encoding", choices=["gbk", "gb18030", "utf-8-sig"], default="gbk")
    args = parser.parse_args(argv)
    if not args.manifest and not args.sound:
        parser.error("请指定 --manifest 或 --sound")
    try:
        entries = manifest_entries(args.manifest) if args.manifest else {}
        results = [audit(root, entries, args.sound, args.encoding) for root in args.root]
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return int(any(r["errors"] or any(t["errors"] for t in r["sounds"]) for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
