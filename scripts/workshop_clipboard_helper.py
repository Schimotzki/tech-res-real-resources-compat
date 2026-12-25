#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Steam 创意工坊多语言简介剪贴板助手（零第三方依赖，Win32 CF_UNICODETEXT 无损写入）。

用途：
读取 docs/WORKSHOP_DESCRIPTIONS.md 中全部 10 种语言的标题与 Steam BBCode 正文，
按顺序自动送入 Windows 剪贴板，在浏览器编辑页面只需“切语言 -> Ctrl+V -> 保存”即可快速完成提交。
"""

from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DEFAULT_MD_PATH = Path(__file__).resolve().parent.parent / "docs" / "WORKSHOP_DESCRIPTIONS.md"
STEAM_BODY_BYTE_LIMIT = 8000

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


@dataclass(frozen=True)
class LangEntry:
    index: int
    heading: str
    title: str
    body_crlf: str
    body_utf8_bytes: int


def _setup_win32() -> tuple[ctypes.WinDLL, ctypes.WinDLL]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalFree.restype = wintypes.HGLOBAL

    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL

    return user32, kernel32


_USER32, _KERNEL32 = _setup_win32()


def _open_clipboard_retry(retries: int = 10, delay_sec: float = 0.03) -> None:
    for attempt in range(retries):
        if _USER32.OpenClipboard(None):
            return
        if attempt + 1 < retries:
            time.sleep(delay_sec)
    err = ctypes.get_last_error()
    raise OSError(f"无法打开 Windows 剪贴板（WinError={err}）")


def set_clipboard_text(text: str) -> None:
    """使用 Win32 CF_UNICODETEXT 将 Unicode 字符串无损写入系统剪贴板。"""
    raw = text.encode("utf-16-le") + b"\x00\x00"
    h_mem = _KERNEL32.GlobalAlloc(GMEM_MOVEABLE, len(raw))
    if not h_mem:
        raise MemoryError(f"GlobalAlloc 失败（WinError={ctypes.get_last_error()}）")

    ptr = _KERNEL32.GlobalLock(h_mem)
    if not ptr:
        _KERNEL32.GlobalFree(h_mem)
        raise MemoryError(f"GlobalLock 失败（WinError={ctypes.get_last_error()}）")

    try:
        ctypes.memmove(ptr, raw, len(raw))
    finally:
        _KERNEL32.GlobalUnlock(h_mem)

    _open_clipboard_retry()
    try:
        if not _USER32.EmptyClipboard():
            raise OSError(f"EmptyClipboard 失败（WinError={ctypes.get_last_error()}）")
        if not _USER32.SetClipboardData(CF_UNICODETEXT, h_mem):
            raise OSError(f"SetClipboardData 失败（WinError={ctypes.get_last_error()}）")
        # SetClipboardData 成功后所有权移交系统，不能调用 GlobalFree
        h_mem = None
    finally:
        _USER32.CloseClipboard()
        if h_mem:
            _KERNEL32.GlobalFree(h_mem)


def get_clipboard_text() -> str | None:
    """从系统剪贴板读取 CF_UNICODETEXT 文本；当前非文本格式时返回 None。"""
    if not _USER32.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return None
    _open_clipboard_retry()
    try:
        h_data = _USER32.GetClipboardData(CF_UNICODETEXT)
        if not h_data:
            return None
        ptr = _KERNEL32.GlobalLock(h_data)
        if not ptr:
            return None
        try:
            return ctypes.wstring_at(ptr)
        finally:
            _KERNEL32.GlobalUnlock(h_data)
    finally:
        _USER32.CloseClipboard()


def parse_workshop_descriptions(md_path: Path) -> list[LangEntry]:
    """解析 WORKSHOP_DESCRIPTIONS.md 中的多语种工坊标题与 Steam BBCode 正文。"""
    if not md_path.exists():
        raise FileNotFoundError(f"未找到工坊描述文件: {md_path}")

    text = md_path.read_text(encoding="utf-8")
    sections = re.split(r"(?=^## \d+\.)", text, flags=re.M)
    entries: list[LangEntry] = []

    title_pat = re.compile(r"^- \*\*[^*]*Title[^*]*\*\*[：:]\s*`([^`]+)`", re.M)
    bb_pat = re.compile(r"```bbcode\r?\n(.*?)```", re.S)
    hdr_pat = re.compile(r"^## (\d+)\.\s*(.+)$")

    for sec in sections[1:]:
        first_line = sec.splitlines()[0].strip()
        m_hdr = hdr_pat.match(first_line)
        if not m_hdr:
            continue
        idx = int(m_hdr.group(1))
        heading = m_hdr.group(2).strip()

        m_title = title_pat.search(sec)
        if not m_title or not m_title.group(1).strip():
            raise ValueError(f"第 {idx} 节 ({heading}) 缺少工坊标题")
        title = m_title.group(1).strip()

        m_bb = bb_pat.search(sec)
        if not m_bb or not m_bb.group(1).strip():
            raise ValueError(f"第 {idx} 节 ({heading}) 缺少 bbcode 正文块")

        body_norm = m_bb.group(1).strip("\r\n").replace("\r\n", "\n")
        body_crlf = body_norm.replace("\n", "\r\n")
        utf8_bytes = len(body_crlf.encode("utf-8"))

        entries.append(
            LangEntry(
                index=idx,
                heading=heading,
                title=title,
                body_crlf=body_crlf,
                body_utf8_bytes=utf8_bytes,
            )
        )

    if not entries:
        raise ValueError(f"未能从 {md_path} 解析出任何语言章节")
    return entries


def print_entries_table(entries: list[LangEntry]) -> None:
    print("=== 可用工坊语言清单 ===")
    for e in entries:
        warn = " [超 8000B!]" if e.body_utf8_bytes > STEAM_BODY_BYTE_LIMIT else ""
        print(f"  [{e.index:>2}] {e.heading}")
        print(f"       标题: {e.title}")
        print(f"       正文: {e.body_utf8_bytes} bytes (CRLF UTF-8){warn}")


def parse_selection(raw: str, max_idx: int) -> list[int]:
    """解析用户输入的编号选择，支持回车全选、单号、空格/逗号分隔与 a-b 区间。"""
    cleaned = raw.strip()
    if not cleaned:
        return list(range(1, max_idx + 1))

    selected: list[int] = []
    seen: set[int] = set()
    for token in re.split(r"[\s,，]+", cleaned):
        if not token:
            continue
        m_range = re.fullmatch(r"(\d+)\s*[-~到]\s*(\d+)", token)
        if m_range:
            a, b = int(m_range.group(1)), int(m_range.group(2))
            step = 1 if a <= b else -1
            for n in range(a, b + step, step):
                if not (1 <= n <= max_idx):
                    raise ValueError(f"编号超出范围: {n}")
                if n not in seen:
                    selected.append(n)
                    seen.add(n)
        elif token.isdigit():
            n = int(token)
            if not (1 <= n <= max_idx):
                raise ValueError(f"编号超出范围: {n}")
            if n not in seen:
                selected.append(n)
                seen.add(n)
        else:
            raise ValueError(f"无法识别的输入: {token}")

    if not selected:
        raise ValueError("未选中任何语种")
    return selected


def run_selftest(entries: list[LangEntry]) -> int:
    assert len(entries) == 10, f"期望解析出 10 个语种，实际得到 {len(entries)}"
    for e in entries:
        assert e.title, f"{e.heading} 标题为空"
        assert e.body_crlf, f"{e.heading} 正文为空"
        assert e.body_utf8_bytes <= STEAM_BODY_BYTE_LIMIT, f"{e.heading} 超限: {e.body_utf8_bytes}"

    prev_clip = get_clipboard_text()
    test_payload = (
        "简中: 真实资源 | 繁體: 相容補丁 | 日: 互換 | 한: 호환 | "
        "RU: Патч совместимости | DE: äöüß | FR: éèê | ES: ñ | PT: çãõ\r\n第二行"
    )
    try:
        set_clipboard_text(test_payload)
        got = get_clipboard_text()
        assert got == test_payload, f"剪贴板往返校验失败: got={got!r}"
        # 再抽检俄语完整正文写入与读回
        ru_entry = entries[5]
        set_clipboard_text(ru_entry.body_crlf)
        got_ru = get_clipboard_text()
        assert got_ru == ru_entry.body_crlf, "俄语正文剪贴板往返校验失败"
    finally:
        if prev_clip is not None:
            set_clipboard_text(prev_clip)

    print(f"SELFTEST PASSED (解析 {len(entries)} 语种成功，全部 < {STEAM_BODY_BYTE_LIMIT} B，Win32 Unicode 剪贴板往返无损通过)")
    return 0


def run_interactive(entries: list[LangEntry]) -> int:
    by_idx = {e.index: e for e in entries}
    print_entries_table(entries)
    print("\n操作说明：直接回车处理全部 1-10；也可输入编号如 `6`、`1 6 8` 或 `6-10`。")

    while True:
        try:
            raw_sel = input("请输入要复制的语种编号 [默认 1-10]: ")
        except EOFError:
            return 0
        if raw_sel.strip().lower() == "q":
            return 0
        try:
            queue = parse_selection(raw_sel, max(by_idx))
            queue = [n for n in queue if n in by_idx]
            break
        except ValueError as exc:
            print(f"[输入有误] {exc}，请重试或输入 q 退出。")

    pos = 0
    while pos < len(queue):
        entry = by_idx[queue[pos]]
        warn = (
            f" [警告：超出 {STEAM_BODY_BYTE_LIMIT} B！]"
            if entry.body_utf8_bytes > STEAM_BODY_BYTE_LIMIT
            else ""
        )
        print("\n" + "=" * 68)
        print(f"进度 [{pos + 1}/{len(queue)}]  #{entry.index} {entry.heading}")
        print("=" * 68)

        # 第一步：复制标题
        set_clipboard_text(entry.title)
        print(f"[已复制标题 -> 剪贴板] {entry.title}")
        action = _prompt_step("请在 Steam 标题框按 Ctrl+V，随后直接回车复制到【正文】 (r=重复制 s=跳过 b=上一项 q=退出): ")
        if action == "q":
            return 0
        if action == "b":
            pos = max(0, pos - 1)
            continue
        if action == "s":
            pos += 1
            continue
        while action == "r":
            set_clipboard_text(entry.title)
            print(f"[已重新复制标题] {entry.title}")
            action = _prompt_step("回车继续到【正文】 (r=重复制 s=跳过 b=上一项 q=退出): ")
            if action == "q":
                return 0
            if action == "b":
                pos = max(0, pos - 1)
                break
            if action == "s":
                pos += 1
                break
        if action in ("b", "s"):
            continue

        # 第二步：复制正文
        set_clipboard_text(entry.body_crlf)
        print(f"[已复制正文 -> 剪贴板] UTF-8 长度 {entry.body_utf8_bytes} bytes{warn}")
        action2 = _prompt_step("请在 Steam 描述框按 Ctrl+V 并保存，随后回车进入下一语种 (r=重复制 t=回本语种标题 b=上一项 q=退出): ")
        if action2 == "q":
            return 0
        if action2 == "t":
            continue
        if action2 == "b":
            pos = max(0, pos - 1)
            continue
        while action2 == "r":
            set_clipboard_text(entry.body_crlf)
            print(f"[已重新复制正文] UTF-8 长度 {entry.body_utf8_bytes} bytes{warn}")
            action2 = _prompt_step("回车进入下一语种 (r=重复制 t=回本语种标题 b=上一项 q=退出): ")
            if action2 == "q":
                return 0
            if action2 in ("t", "b"):
                break
        if action2 == "t":
            continue
        if action2 == "b":
            pos = max(0, pos - 1)
            continue

        pos += 1

    print("\n所选语种全部处理完毕！")
    return 0


def _prompt_step(msg: str) -> str:
    try:
        val = input(msg).strip().lower()
    except EOFError:
        return "q"
    return val


def main() -> int:
    parser = argparse.ArgumentParser(description="Steam 创意工坊多语言描述剪贴板助手")
    parser.add_argument("--file", type=Path, default=DEFAULT_MD_PATH, help="WORKSHOP_DESCRIPTIONS.md 路径")
    parser.add_argument("--list", action="store_true", help="列出全部语种与字节数")
    parser.add_argument("--lang", type=int, help="直接复制指定编号语种 (1-10)")
    parser.add_argument("--part", choices=("title", "body"), default="body", help="配合 --lang 指定复制 title 或 body")
    parser.add_argument("--selftest", action="store_true", help="运行解析与 Win32 Unicode 剪贴板自测")
    args = parser.parse_args()

    entries = parse_workshop_descriptions(args.file)

    if args.selftest:
        return run_selftest(entries)

    if args.list:
        print_entries_table(entries)
        return 0

    if args.lang is not None:
        by_idx = {e.index: e for e in entries}
        if args.lang not in by_idx:
            print(f"[ERROR] 未找到语种编号: {args.lang}", file=sys.stderr)
            return 1
        entry = by_idx[args.lang]
        if args.part == "title":
            set_clipboard_text(entry.title)
            print(f"[已复制] #{entry.index} {entry.heading} 标题: {entry.title}")
        else:
            set_clipboard_text(entry.body_crlf)
            print(f"[已复制] #{entry.index} {entry.heading} 正文 ({entry.body_utf8_bytes} bytes)")
        return 0

    return run_interactive(entries)


if __name__ == "__main__":
    raise SystemExit(main())
