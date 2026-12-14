#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Desktop Organizer - safely organize desktop files into category folders.

Subcommands:
  scan      Read-only inventory and report. Never modifies anything.
  organize  Back up, then move files into category folders in verified batches.
  undo      Restore files to the desktop using a previous run's log.

Safety guarantees:
  - No file is ever deleted by this tool.
  - `scan` is strictly read-only.
  - A full backup is verified before any file is moved.
  - Moves are verified one by one in small batches; the first failure stops the run.
  - Name collisions are never overwritten.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_CATEGORIES: dict[str, list[str]] = {
    "图片": [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".avif",
             ".heic", ".svg", ".tif", ".tiff", ".ico"],
    "视频音频": [".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm",
                 ".m4a", ".mp3", ".wav", ".flac", ".aac", ".ogg"],
    "文档": [".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt",
             ".ppt", ".pptx", ".pptm", ".pps", ".wps"],
    "表格": [".xls", ".xlsx", ".xlsm", ".xlsb", ".csv", ".tsv", ".et"],
    "设计源文件": [".psd", ".ai", ".sketch", ".fig", ".xd", ".eps", ".indd"],
    "压缩包": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
}

DEFAULT_OTHER_CATEGORY = "其他"

# Nothing here is ever moved: shortcuts, software/installers, launchers, system/temp files.
DEFAULT_SKIP_EXTENSIONS = {
    ".lnk", ".url",
    ".exe", ".msi", ".app", ".dmg", ".deb", ".rpm",
    ".bat", ".cmd", ".ps1", ".sh",
    ".ini", ".tmp", ".temp", ".log",
}


def default_desktop() -> Path:
    """Locate the desktop across Windows / macOS / Linux (including OneDrive redirects)."""
    home = Path.home()
    candidates = [
        home / "Desktop",
        home / "OneDrive" / "Desktop",
        home / "桌面",
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return candidates[0]


def skipped_reason(name: str, skip_extensions: set[str]) -> str | None:
    low = name.lower()
    if low.startswith("~$"):
        return "Office 临时文件"
    if low in {"desktop.ini", ".ds_store", "thumbs.db"}:
        return "系统文件"
    if Path(name).suffix.lower() in skip_extensions:
        return "软件/快捷方式/脚本"
    return None


def load_config(config_path: str | None) -> dict[str, Any]:
    """Load an optional JSON config; merge over built-in defaults."""
    cfg: dict[str, Any] = {
        "categories": DEFAULT_CATEGORIES,
        "otherCategory": DEFAULT_OTHER_CATEGORY,
        "skipExtensions": sorted(DEFAULT_SKIP_EXTENSIONS),
    }
    if config_path:
        raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
        if "categories" in raw:
            cfg["categories"] = raw["categories"]
        if "otherCategory" in raw:
            cfg["otherCategory"] = raw["otherCategory"]
        if "skipExtensions" in raw:
            cfg["skipExtensions"] = raw["skipExtensions"]
    return cfg


def build_plan(root: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Classify top-level desktop entries into a move plan and a skip list."""
    ext_to_category: dict[str, str] = {}
    for category, extensions in cfg["categories"].items():
        for extension in extensions:
            ext_to_category[extension.lower()] = category

    skip_extensions = {e.lower() for e in cfg["skipExtensions"]}
    plan: dict[str, Any] = {
        "root": str(root),
        "to_move": [],
        "skipped": [],
    }
    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        if entry.is_dir():
            plan["skipped"].append({"name": entry.name, "reason": "文件夹"})
            continue
        reason = skipped_reason(entry.name, skip_extensions)
        if reason:
            plan["skipped"].append({"name": entry.name, "reason": reason})
            continue
        extension = entry.suffix.lower()
        category = ext_to_category.get(extension, cfg["otherCategory"])
        plan["to_move"].append({
            "name": entry.name,
            "path": str(entry),
            "ext": extension,
            "category": category,
            "size": entry.stat().st_size,
        })
    return plan


def print_summary(plan: dict[str, Any]) -> None:
    items = plan["to_move"]
    total_mb = sum(i["size"] for i in items) / (1024 * 1024)
    print(f"待整理: {len(items)} 个文件 / {total_mb:.1f} MB")
    by_category: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        by_category.setdefault(item["category"], []).append(item)
    for category in sorted(by_category):
        group = by_category[category]
        size_mb = sum(i["size"] for i in group) / (1024 * 1024)
        print(f"  {category:<12} {len(group):>4} 个  {size_mb:>8.1f} MB")
    print(f"跳过: {len(plan['skipped'])} 项（文件夹 / 软件 / 快捷方式 / 系统临时文件）")


def cmd_scan(args: argparse.Namespace) -> int:
    root = Path(args.path).expanduser() if args.path else default_desktop()
    if not root.is_dir():
        print(f"错误: 目录不存在: {root}", file=sys.stderr)
        return 2
    cfg = load_config(args.config)
    plan = build_plan(root, cfg)
    print(f"桌面路径: {root}")
    print_summary(plan)
    if args.json_out:
        out = Path(args.json_out)
        out.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"报告已写入: {out}")
    return 0


def cmd_organize(args: argparse.Namespace) -> int:
    root = Path(args.path).expanduser() if args.path else default_desktop()
    if not root.is_dir():
        print(f"错误: 目录不存在: {root}", file=sys.stderr)
        return 2
    cfg = load_config(args.config)
    plan = build_plan(root, cfg)
    print(f"桌面路径: {root}")
    print_summary(plan)
    items = plan["to_move"]
    if not items:
        print("没有需要整理的文件。")
        return 0

    if args.dry_run:
        print("试运行: 未做任何更改。")
        return 0
    if not args.yes:
        try:
            answer = input("确认执行整理？输入 yes 继续: ").strip().lower()
        except EOFError:
            answer = ""
        if answer != "yes":
            print("已取消，未做任何更改。")
            return 1

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = (Path(args.backup).expanduser() if args.backup
                  else root.parent / f"{root.name}_backup_{stamp}")
    if backup_dir.exists() and any(backup_dir.iterdir()):
        print(f"错误: 备份目录已存在且非空，为避免覆盖已停止: {backup_dir}", file=sys.stderr)
        return 2
    backup_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: full backup, verified before any move.
    for item in items:
        shutil.copy2(item["path"], backup_dir / item["name"])
    backup_files = [p for p in backup_dir.iterdir() if p.is_file() and p.name != "organize_log.json"]
    source_bytes = sum(i["size"] for i in items)
    backup_bytes = sum(p.stat().st_size for p in backup_files)
    if len(backup_files) != len(items) or backup_bytes != source_bytes:
        print("错误: 备份校验失败，已停止，未移动任何文件。", file=sys.stderr)
        return 2
    print(f"备份完成并校验通过: {backup_dir} ({len(backup_files)} 个文件 / {backup_bytes / (1024 * 1024):.1f} MB)")

    # Step 2: move in small verified batches; stop on first failure.
    log: dict[str, Any] = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "root": str(root),
        "backup": str(backup_dir),
        "moves": [],
        "skipped_collisions": [],
    }
    moved = 0
    failed = False
    batch_size = max(1, args.batch_size)
    for index, item in enumerate(items, start=1):
        destination_dir = root / item["category"]
        destination_dir.mkdir(exist_ok=True)
        destination = destination_dir / item["name"]
        if destination.exists():
            log["skipped_collisions"].append(item["name"])
            print(f"跳过（目标同名文件已存在）: {item['name']}")
            continue
        try:
            shutil.move(item["path"], destination)
            if Path(item["path"]).exists() or not destination.exists():
                raise RuntimeError("移动后校验失败")
            log["moves"].append({"from": item["path"], "to": str(destination)})
            moved += 1
            if moved % batch_size == 0:
                print(f"  批次校验通过: 已移动 {moved} 个")
        except Exception as exc:  # noqa: BLE001 - report and stop on any failure
            print(f"错误: 移动失败于 {item['name']}: {exc}", file=sys.stderr)
            failed = True
            break

    log_path = backup_dir / "organize_log.json"
    log_path.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"完成: 已整理 {moved} / {len(items)} 个文件。失败={failed}")
    print(f"撤销日志: {log_path}")
    return 1 if failed else 0


def cmd_undo(args: argparse.Namespace) -> int:
    log_path = Path(args.log).expanduser()
    if not log_path.is_file():
        print(f"错误: 找不到撤销日志: {log_path}", file=sys.stderr)
        return 2
    log = json.loads(log_path.read_text(encoding="utf-8"))
    restored = 0
    for record in reversed(log.get("moves", [])):
        source = Path(record["to"])
        destination = Path(record["from"])
        if source.exists() and not destination.exists():
            shutil.move(source, destination)
            restored += 1
        else:
            print(f"跳过（源缺失或目标已存在）: {source.name}")
    print(f"已还原 {restored} 个文件到桌面。备份目录保留在: {log.get('backup', '未知')}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="安全整理桌面文件（按用途分类）")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name, help_text in (
        ("scan", "只读扫描并生成整理计划"),
        ("organize", "备份后按分类移动文件"),
        ("undo", "从日志撤销上一次整理"),
    ):
        sub = subparsers.add_parser(name, help=help_text)
        if name in {"scan", "organize"}:
            sub.add_argument("--path", help="目标目录（默认自动定位桌面）")
            sub.add_argument("--config", help="自定义分类映射 JSON 文件")
        if name == "scan":
            sub.add_argument("--json-out", help="把计划写入 JSON 文件")
        if name == "organize":
            sub.add_argument("--backup", help="备份目录路径")
            sub.add_argument("--batch-size", type=int, default=10, help="每批文件数（默认 10）")
            sub.add_argument("--dry-run", action="store_true", help="只预览，不执行")
            sub.add_argument("--yes", action="store_true", help="跳过交互确认")
        if name == "undo":
            sub.add_argument("--log", required=True, help="organize_log.json 的路径")

    args = parser.parse_args()
    return {"scan": cmd_scan, "organize": cmd_organize, "undo": cmd_undo}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
