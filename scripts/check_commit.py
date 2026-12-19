#!/usr/bin/env python3
"""入账后账本校验：检查 state.json 完整性、章节摘要登记、伏笔编号悬空与状态合法性。"""
import argparse
import json
import re
import sys
from pathlib import Path

VALID_CHAR_STATUS = {"活跃", "负伤", "失联", "退场", "待核对"}
VALID_FO_STATUS = {"未回收", "推进中", "已回收", "废弃"}


def parse_table(md: str):
    rows = []
    for line in md.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c or "---") for c in cells):
            continue
        rows.append(cells)
    return rows[1:] if rows else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--chapter", type=int, required=True)
    args = ap.parse_args()

    root = Path(args.root)
    errors, warnings = [], []

    sp = root / "state.json"
    if not sp.exists():
        errors.append("缺少 state.json")
        state = {}
    else:
        try:
            state = json.loads(sp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"state.json 解析失败: {e}")
            state = {}

    book = state.get("book", {})
    if book.get("current_chapter") is None:
        warnings.append("state.json 未记录当前章号")
    elif int(book["current_chapter"]) < args.chapter:
        warnings.append(f"state.json 章号({book['current_chapter']})落后于本章({args.chapter})")

    # 章节摘要登记（空白占位行不计入）
    sum_file = root / "章节摘要/章节摘要.md"
    sum_rows = [r for r in parse_table(sum_file.read_text(encoding="utf-8")) if r and r[0].strip()] if sum_file.exists() else []
    def is_entry(r):
        title = r[1] if len(r) > 1 else ""
        syn = r[4] if len(r) > 4 else ""
        return bool(title or syn)
    if not any(re.search(rf"\b{args.chapter}\b", r[0]) and is_entry(r) for r in sum_rows):
        errors.append(f"章节摘要中未找到第{args.chapter}章条目")

    # 伏笔编号悬空检查
    fo_file = root / "伏笔/伏笔台账.md"
    fo_rows = [r for r in parse_table(fo_file.read_text(encoding="utf-8")) if r and r[0].strip()] if fo_file.exists() else []
    fo_ids = {r[0] for r in fo_rows}
    for r in sum_rows:
        if len(r) > 6:
            for fid in re.findall(r"F-\d+", r[6]):
                if fid not in fo_ids:
                    errors.append(f"摘要引用了台账不存在的伏笔编号 {fid}")

    # 角色状态合法性
    char_file = root / "角色/角色卡.md"
    char_rows = [r for r in parse_table(char_file.read_text(encoding="utf-8")) if r and r[0].strip()] if char_file.exists() else []
    for r in char_rows:
        if len(r) >= 5 and r[4] and r[4] not in VALID_CHAR_STATUS:
            warnings.append(f"角色 {r[0]} 状态值不规范: {r[4]}")

    # 伏笔状态合法性
    for r in fo_rows:
        if len(r) >= 5 and r[4] and r[4] not in VALID_FO_STATUS:
            warnings.append(f"伏笔 {r[0]} 状态值不规范: {r[4]}")

    print("=== 校验结果 ===")
    for w in warnings:
        print(f"[建议] {w}")
    for e in errors:
        print(f"[阻断] {e}")
    if errors:
        sys.exit(1)
    print("账本校验通过。")


if __name__ == "__main__":
    main()
