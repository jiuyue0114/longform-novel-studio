#!/usr/bin/env python3
"""写章前上下文简报：汇总当前状态、活跃角色、开放伏笔、最近章节摘要与资源台账。"""
import argparse
import json
import re
import sys
from pathlib import Path

VALID_STATUS = {"活跃", "负伤", "失联", "退场", "待核对"}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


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
    return rows[1:] if rows else []  # 去表头


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--chapter", type=int, default=None)
    args = ap.parse_args()

    root = Path(args.root)
    state = {}
    sp = root / "state.json"
    if sp.exists():
        try:
            state = json.loads(sp.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"[警告] state.json 解析失败: {e}", file=sys.stderr)

    book = state.get("book", {})
    print("=== 当前总状态 ===")
    print(f"书名: {book.get('title') or '待补'}  题材: {book.get('genre') or '待补'}  "
          f"当前章号: {book.get('current_chapter') or '待补'}  状态: {book.get('status') or '待补'}")
    print(f"当前地点: {state.get('current_location') or '待补'}  "
          f"故事内时间: {state.get('story_date') or '待补'}")
    if state.get("open_threads"):
        print(f"开放线程: {', '.join(state['open_threads'])}")
    if state.get("pending_checks"):
        print(f"待核对项: {'; '.join(state['pending_checks'])}")

    # 活跃角色（跳过空白占位行）
    char_rows = [r for r in parse_table(read_text(root / "角色/角色卡.md")) if r and r[0].strip() and r[1].strip()]
    active = [r for r in char_rows if len(r) >= 5 and r[4] not in ("退场",)]
    if active:
        print("\n=== 活跃角色 ===")
        for r in active:
            status = r[4] if r[4] in VALID_STATUS else "待核对"
            print(f"- {r[0]} | {r[1]} | 阵营: {r[2]} | 位置: {r[3]} | 状态: {status}")

    # 开放伏笔（跳过空白占位行）
    fo_rows = [r for r in parse_table(read_text(root / "伏笔/伏笔台账.md")) if r and r[0].strip() and r[2].strip()]
    open_fo = [r for r in fo_rows if len(r) >= 5 and r[4] in ("未回收", "推进中")]
    if open_fo:
        print("\n=== 未收束伏笔 ===")
        for r in open_fo:
            print(f"- [{r[0]}] 第{r[1]}章埋设: {r[2]}（{r[4]}）")

    # 最近三章摘要（跳过空白占位行）
    sum_rows = [r for r in parse_table(read_text(root / "章节摘要/章节摘要.md")) if r and r[0].strip() and (len(r) > 1 and r[1].strip() or len(r) > 4 and r[4].strip())]
    if sum_rows:
        def chap_no(r):
            m = re.search(r"\d+", r[0])
            return int(m.group()) if m else -1
        sum_rows.sort(key=chap_no)
        recent = sum_rows[-3:]
        print("\n=== 最近章节摘要 ===")
        for r in recent:
            title = r[1] if len(r) > 1 else ""
            syn = r[4] if len(r) > 4 else ""
            print(f"- 第{r[0]}章 {title}: {syn}")

    # 资源台账
    ledger = read_text(root / "账本/资源与状态.md")
    if ledger:
        print("\n=== 资源与状态台账（原文摘录，写入前核对）===")
        for line in ledger.splitlines():
            if line.strip().startswith("|"):
                print(line)

    print("\n=== 待办 ===")
    print("1. 确认本章推进的伏笔编号；2. 核对出场角色最新状态；3. 核对可用资源与信物；4. 对齐故事内时间与地点。")


if __name__ == "__main__":
    main()
