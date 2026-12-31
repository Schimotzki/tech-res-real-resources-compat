#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 docs/WORKSHOP_DESCRIPTIONS.md（单一数据源）自动导出 Steam 工坊发布台
（vic3-workshop-manager）原生支持的 10 语种 locales.json 与 .bbcode 文件包。

输出目录：docs/workshop_locales/
- locales.json
- description_<code_slug>.bbcode (10 语种)
- changenote_latest.bbcode (第 11 节更新日志)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MD_PATH = PROJECT_ROOT / "docs" / "WORKSHOP_DESCRIPTIONS.md"
OUT_DIR = PROJECT_ROOT / "docs" / "workshop_locales"

LANG_MAP: list[tuple[str, str, str]] = [
    ("zh-Hans", "schinese", "description_zh_CN.bbcode"),
    ("en", "english", "description_en.bbcode"),
    ("zh-Hant", "tchinese", "description_zh_TW.bbcode"),
    ("ja", "japanese", "description_ja.bbcode"),
    ("ko", "koreana", "description_ko.bbcode"),
    ("ru", "russian", "description_ru.bbcode"),
    ("de", "german", "description_de.bbcode"),
    ("fr", "french", "description_fr.bbcode"),
    ("es", "spanish", "description_es.bbcode"),
    ("pt-BR", "brazilian", "description_pt_BR.bbcode"),
]


def main() -> int:
    text = MD_PATH.read_text(encoding="utf-8")
    sections = re.split(r"(?=^## \d+\.)", text, flags=re.M)[1:]
    title_pat = re.compile(r"^- \*\*[^*]*Title[^*]*\*\*[：:]\s*`([^`]+)`", re.M)
    bb_pat = re.compile(r"```bbcode\r?\n(.*?)```", re.S)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, str]] = []

    for idx, (code, steam_lang, filename) in enumerate(LANG_MAP, 1):
        sec = sections[idx - 1]
        m_title = title_pat.search(sec)
        m_bb = bb_pat.search(sec)
        if not m_title or not m_bb:
            raise ValueError(f"第 {idx} 节 ({code}) 缺少标题或 BBCode 块")
        title = m_title.group(1).strip()
        body = m_bb.group(1).strip("\r\n").replace("\r\n", "\n") + "\n"
        (OUT_DIR / filename).write_text(body, encoding="utf-8", newline="\n")
        manifest.append(
            {
                "code": code,
                "steam_language": steam_lang,
                "title": title,
                "file": filename,
            }
        )
        print(f"  [{idx:>2}] {steam_lang:<10} | {len(body.encode('utf-8')):>4} B | {title}")

    (OUT_DIR / "locales.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    if len(sections) >= 11:
        m_notes = bb_pat.search(sections[10])
        if m_notes:
            notes_body = m_notes.group(1).strip("\r\n").replace("\r\n", "\n") + "\n"
            (OUT_DIR / "changenote_latest.bbcode").write_text(notes_body, encoding="utf-8", newline="\n")
            print(f"  [11] changenote | {len(notes_body.encode('utf-8')):>4} B | changenote_latest.bbcode")

    print(f"EXPORT_OK: {OUT_DIR / 'locales.json'} ({len(manifest)} locales)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
