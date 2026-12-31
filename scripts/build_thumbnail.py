#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《Tech&Res - 真实资源兼容包（v2.4.1）》MSL 风格极简扁平封面与总览海报（英文优先 + 多语支持，零 AI 绘图）。

设计原则：
- 英文优先、极简克制，拒绝堆砌标签与口号；
- 品牌主标统一为 `TRRR COMPAT`；
- 核心视觉直击对比：展示 7 类重制资源相对 Tech & Res 本体从多少级变为了多少级；
- 多语种覆盖全球五大文字圈（English + 简体中文 / 日本語 / 한국어 / Русский）。

产物：
1. assets/thumbnail.png & mod/thumbnail.png
   - 4:3 画幅（1200×900 PNG，体积严格 < 950 KB）
   - 核心排版严格收束于居中 1:1 安全区（900×900，x ∈ [150, 1050]）
   - 支持 `--thumb-variant en|multi|both` 生成纯英文极简版或英文+中/日/韩/俄版
2. assets/workshop_gallery/01_overview_poster.jpg
   - 16:9 画幅（1920×1080 JPEG，体积严格 < 1.95 MB）
"""

from __future__ import annotations

import argparse
import base64
import io
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from _paths import (  # noqa: E402
    PROJECT_ROOT,
    resolve_game_dir,
    resolve_preview_site_dir,
    resolve_system_font,
    resolve_tech_res_dir,
)

ASSETS_THUMB = PROJECT_ROOT / "assets" / "thumbnail.png"
ASSETS_THUMB_EN = PROJECT_ROOT / "assets" / "thumbnail_preview_en.png"
ASSETS_THUMB_MULTI = PROJECT_ROOT / "assets" / "thumbnail_preview_multi.png"
MOD_THUMB = PROJECT_ROOT / "mod" / "thumbnail.png"
POSTER_OUT = PROJECT_ROOT / "assets" / "workshop_gallery" / "01_overview_poster.jpg"

THUMB_W, THUMB_H = 1200, 900
POSTER_W, POSTER_H = 1920, 1080
THUMB_MAX_BYTES = 950 * 1024
POSTER_MAX_BYTES = 1_950_000

# 全部数值核校自 analysis/mod_analysis_report.json (Tech & Res 1.7') 与 analysis/build_summary.json (v2.4.1)
RESOURCES = [
    {
        "key": "bauxite",
        "icon": "bauxite.dds",
        "en": "Bauxite",
        "zh": "铝土矿",
        "ja": "ボーキサイト",
        "ko": "보크사이트",
        "ru": "Бокситы",
        "tr_total": "5,210",
        "new_total": "16,501",
        "states": "112",
        "top_state": "Guinea",
        "top_val": "2,080",
        "accent": "#c96f4a",
    },
    {
        "key": "uranium",
        "icon": "curie_uranium.dds",
        "en": "Uranium",
        "zh": "铀矿",
        "ja": "ウラン",
        "ko": "우라늄",
        "ru": "Уран",
        "tr_total": "1,740",
        "new_total": "6,000",
        "states": "70",
        "top_state": "Syrdarya",
        "top_val": "378",
        "accent": "#58b85c",
    },
    {
        "key": "rare_earths",
        "icon": "rare_earths.dds",
        "en": "Rare Earths",
        "zh": "稀土矿",
        "ja": "希土類",
        "ko": "희토류",
        "ru": "РЗЭ",
        "tr_total": "6,275",
        "new_total": "20,003",
        "states": "85",
        "top_state": "Inner Mongolia",
        "top_val": "2,373",
        "accent": "#9a7cd4",
    },
    {
        "key": "gas",
        "icon": "gas.dds",
        "en": "Natural Gas",
        "zh": "天然气井",
        "ja": "天然ガス",
        "ko": "천연 가스",
        "ru": "Природный газ",
        "tr_total": "10,315",
        "new_total": "30,001",
        "states": "153",
        "top_state": "Trucial Coast",
        "top_val": "2,436",
        "accent": "#46a8bd",
    },
    {
        "key": "commonores",
        "icon": "commonores.dds",
        "en": "Common Ores",
        "zh": "普通矿石",
        "ja": "一般鉱石",
        "ko": "일반 광물",
        "ru": "Обычные руды",
        "tr_total": "8,085",
        "new_total": "29,994",
        "states": "195",
        "top_state": "Celebes",
        "top_val": "1,154",
        "accent": "#7b9eb0",
    },
    {
        "key": "advancedores",
        "icon": "advancedores.dds",
        "en": "Advanced Ores",
        "zh": "高级矿石",
        "ja": "先端鉱石",
        "ko": "고급 광물",
        "ru": "Редкие руды",
        "tr_total": "11,560",
        "new_total": "38,001",
        "states": "148",
        "top_state": "Western Australia",
        "top_val": "2,403",
        "accent": "#c79256",
    },
    {
        "key": "water",
        "icon": "water.dds",
        "en": "Water Plants",
        "zh": "水厂",
        "ja": "浄水場",
        "ko": "정수장",
        "ru": "Водоочистной завод",
        "tr_total": "11,152",
        "new_total": "32,009",
        "states": "676",
        "top_state": "Amazonas",
        "top_val": "184",
        "accent": "#4da3e0",
    },
]


def format_multilang_html(res: dict[str, str], compact: bool = False) -> str:
    """渲染中·日·韩·俄四语行内 HTML，译名全部核校自各语种官方 Tech & Res 本地化模组。"""
    ru_txt = res["ru"]
    if compact and res["key"] == "gas":
        ru_txt = "Природный газ"
    return (
        f'<span class="ml-zh">{res["zh"]}</span>'
        f'<span class="ml-sep">·</span>'
        f'<span class="ml-ja">{res["ja"]}</span>'
        f'<span class="ml-sep">·</span>'
        f'<span class="ml-ko">{res["ko"]}</span>'
        f'<span class="ml-sep">·</span>'
        f'<span class="ml-ru">{ru_txt}</span>'
    )


def find_browser() -> str:
    env_browser = os.environ.get("CHROME_BIN", "").strip()
    if env_browser and os.path.exists(env_browser):
        return env_browser
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("未找到本机 Chrome / Edge 浏览器用于无头渲染。")


def file_uri(p: Path) -> str:
    return p.resolve().as_uri()


def try_font_uri(p: Path) -> str:
    try:
        if p.is_file():
            return file_uri(p)
    except OSError:
        pass
    return ""


def resolve_brand_logo_svg() -> Path:
    preview_site = resolve_preview_site_dir()
    candidates = [
        preview_site.parent / "assets" / "brand" / "vicdata-icon-compact.svg",
        PROJECT_ROOT.parents[1] / "vic3database" / "site" / "assets" / "brand" / "vicdata-icon-compact.svg",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"未找到 Vic3Data 品牌徽标 SVG: {candidates[0]}")


def svg_to_data_uri(src: Path) -> str:
    b64 = base64.b64encode(src.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def dds_to_trimmed_data_uri(src: Path) -> str:
    if not src.is_file():
        raise FileNotFoundError(f"缺少游戏/模组图标素材: {src}")
    with Image.open(src) as raw:
        im = raw.convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def prepare_assets() -> dict[str, str]:
    tr_goods = resolve_tech_res_dir() / "gfx" / "interface" / "icons" / "goods_icons"
    game_fonts = resolve_game_dir() / "fonts"
    assets: dict[str, str] = {
        "brand_logo": svg_to_data_uri(resolve_brand_logo_svg()),
    }
    for res in RESOURCES:
        assets[f"ic_{res['key']}"] = dds_to_trimmed_data_uri(tr_goods / res["icon"])

    assets["f_zh_heavy"] = try_font_uri(resolve_system_font(["SourceHanSerifSC-Heavy.otf", "STZHONGS.TTF"]))
    assets["f_zh_bold"] = try_font_uri(resolve_system_font(["SourceHanSerifSC-Bold.otf", "STZHONGS.TTF"]))
    assets["f_zh_semibold"] = try_font_uri(resolve_system_font(["SourceHanSerifSC-SemiBold.otf", "STZHONGS.TTF"]))
    assets["f_zh_med"] = try_font_uri(resolve_system_font(["SourceHanSerifSC-Medium.otf", "STZHONGS.TTF"]))
    assets["f_ja_semi"] = try_font_uri(resolve_system_font(["yumindb.ttf", "yumin.ttf", "meiryo.ttc"]))
    assets["f_ko_med"] = try_font_uri(resolve_system_font(["malgun.ttf", "malgunbd.ttf"]))
    assets["f_playfair_bold"] = try_font_uri(game_fonts / "PlayfairDisplay" / "PlayfairDisplay-Bold.ttf") or try_font_uri(
        resolve_system_font(["palab.ttf", "georgiab.ttf"])
    )
    assets["f_garamond_semi"] = try_font_uri(game_fonts / "EBGaramond" / "EBGaramond-SemiBold.ttf") or try_font_uri(
        resolve_system_font(["pala.ttf", "georgia.ttf"])
    )
    return assets


def font_face_css(a: dict[str, str]) -> str:
    def fmt(uri: str) -> str:
        low = uri.lower()
        if low.endswith(".otf"):
            return "opentype"
        return "truetype"

    blocks: list[str] = []
    if a["f_zh_med"]:
        blocks.append(f"@font-face {{ font-family: 'SourceHanSerif'; src: url('{a['f_zh_med']}') format('{fmt(a['f_zh_med'])}'); font-weight: 500; }}")
    if a["f_zh_semibold"]:
        blocks.append(f"@font-face {{ font-family: 'SourceHanSerif'; src: url('{a['f_zh_semibold']}') format('{fmt(a['f_zh_semibold'])}'); font-weight: 600; }}")
    if a["f_zh_bold"]:
        blocks.append(f"@font-face {{ font-family: 'SourceHanSerif'; src: url('{a['f_zh_bold']}') format('{fmt(a['f_zh_bold'])}'); font-weight: 700; }}")
    if a["f_zh_heavy"]:
        blocks.append(f"@font-face {{ font-family: 'SourceHanSerif'; src: url('{a['f_zh_heavy']}') format('{fmt(a['f_zh_heavy'])}'); font-weight: 900; }}")
    if a.get("f_ja_semi"):
        blocks.append(f"@font-face {{ font-family: 'JaSerif'; src: url('{a['f_ja_semi']}') format('{fmt(a['f_ja_semi'])}'); font-weight: 600; }}")
    if a.get("f_ko_med"):
        blocks.append(f"@font-face {{ font-family: 'KoSans'; src: url('{a['f_ko_med']}') format('{fmt(a['f_ko_med'])}'); font-weight: 600; }}")
    if a["f_playfair_bold"]:
        blocks.append(f"@font-face {{ font-family: 'EdSerif'; src: url('{a['f_playfair_bold']}') format('{fmt(a['f_playfair_bold'])}'); font-weight: 700; }}")
    if a["f_garamond_semi"]:
        blocks.append(f"@font-face {{ font-family: 'EdSub'; src: url('{a['f_garamond_semi']}') format('{fmt(a['f_garamond_semi'])}'); font-weight: 600; }}")
    blocks.append(
        """
  .ml-zh { font-family: 'SourceHanSerif', serif; font-weight: 600; }
  .ml-ja { font-family: 'JaSerif', 'Yu Mincho', serif; font-weight: 600; }
  .ml-ko { font-family: 'KoSans', 'Malgun Gothic', sans-serif; font-weight: 600; font-size: 0.92em; }
  .ml-ru { font-family: 'EdSub', Georgia, serif; font-weight: 600; }
  .ml-sep { color: #6d7570; margin: 0 6px; font-family: 'EdSub', Georgia, serif; }"""
    )
    return "\n".join(blocks)


def build_gear_atom_svg() -> str:
    """用严格三角函数生成左侧「半齿轮 × 原子轨道」纯矢量几何徽标（零手抖、零 AI 味）。"""
    cx, cy = 120.0, 120.0
    r_out = 90.0
    r_root = 70.0
    r_inner = 45.0
    # 5 颗清晰工业轮齿分布在左半圆（100° 到 260°）
    n_teeth = 5
    angles = [108.0 + i * 36.0 for i in range(n_teeth)]
    pts: list[tuple[float, float]] = []

    def polar(r: float, deg: float) -> tuple[float, float]:
        rad = math.radians(deg)
        return cx + r * math.cos(rad), cy + r * math.sin(rad)

    # 起点在顶部正中略左 (92°)
    pts.append(polar(r_root, 92.0))
    for ang in angles:
        pts.append(polar(r_root, ang - 10.5))
        pts.append(polar(r_out, ang - 6.8))
        pts.append(polar(r_out, ang + 6.8))
        pts.append(polar(r_root, ang + 10.5))
    pts.append(polar(r_root, 268.0))

    gear_d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    top_in = polar(r_inner, 92.0)
    bot_in = polar(r_inner, 268.0)
    inner_arc = f"M {top_in[0]:.2f},{top_in[1]:.2f} A {r_inner:.2f},{r_inner:.2f} 0 0,0 {bot_in[0]:.2f},{bot_in[1]:.2f}"

    return f"""<svg viewBox="0 0 240 240" width="296" height="296" xmlns="http://www.w3.org/2000/svg" fill="none">
  <g stroke="#d2c396" stroke-width="6.2" stroke-linecap="round" stroke-linejoin="round">
    <path d="{gear_d}" />
    <path d="{inner_arc}" />
    <line x1="{pts[0][0]:.2f}" y1="{pts[0][1]:.2f}" x2="{top_in[0]:.2f}" y2="{top_in[1]:.2f}" />
    <line x1="{pts[-1][0]:.2f}" y1="{pts[-1][1]:.2f}" x2="{bot_in[0]:.2f}" y2="{bot_in[1]:.2f}" />
  </g>
  <!-- 深钢蓝避让底描边：让原子双轨在交汇处利落浮于齿轮之上 -->
  <g stroke="#213140" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
    <ellipse cx="136" cy="120" rx="72" ry="30" transform="rotate(-38 136 120)" />
    <ellipse cx="136" cy="120" rx="72" ry="30" transform="rotate(38 136 120)" />
  </g>
  <g stroke="#e6d6a6" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round">
    <ellipse cx="136" cy="120" rx="72" ry="30" transform="rotate(-38 136 120)" />
    <ellipse cx="136" cy="120" rx="72" ry="30" transform="rotate(38 136 120)" />
    <circle cx="136" cy="120" r="14.5" fill="#1e2d3b" stroke="#f0dfb0" stroke-width="5.6" />
    <circle cx="192" cy="76" r="6.5" fill="#f0dfb0" stroke="none" />
    <circle cx="192" cy="164" r="6.5" fill="#f0dfb0" stroke="none" />
  </g>
</svg>"""


def build_globe_pickaxe_svg() -> str:
    """用严格几何路径生成右侧「经纬地球 × 矿镐麦穗」纯矢量几何徽标（零 AI 味）。"""
    return """<svg viewBox="0 0 240 240" width="296" height="296" xmlns="http://www.w3.org/2000/svg" fill="none">
  <defs>
    <clipPath id="globe-clip">
      <circle cx="112" cy="112" r="82" />
    </clipPath>
    <mask id="globe-cutout">
      <rect width="240" height="240" fill="white" />
      <circle cx="166" cy="166" r="50" fill="black" />
    </mask>
  </defs>
  <!-- 经纬地球本体（右下角干净避让前景矿镐与麦穗） -->
  <g mask="url(#globe-cutout)" stroke="#d2c396" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="112" cy="112" r="82" />
    <g clip-path="url(#globe-clip)">
      <ellipse cx="112" cy="112" rx="40" ry="82" />
      <line x1="112" y1="30" x2="112" y2="194" />
      <line x1="30" y1="112" x2="194" y2="112" />
      <path d="M 40,72 Q 112,90 184,72" />
      <path d="M 40,152 Q 112,134 184,152" />
    </g>
  </g>
  <!-- 右下前景：交叉矿镐 + 麦穗（带深墨绿交错避让描边，层次利落） -->
  <g transform="translate(4,4)">
    <g stroke="#f0dfb0" stroke-width="5.8" stroke-linecap="round" stroke-linejoin="round">
      <!-- 矿镐柄与弯头 -->
      <line x1="138" y1="138" x2="198" y2="198" />
      <path d="M 122,160 Q 134,132 162,122" stroke-width="6.6" />
    </g>
    <!-- 麦穗底描边，让麦穗清晰叠在矿镐柄前方 -->
    <line x1="132" y1="196" x2="196" y2="132" stroke="#183427" stroke-width="12" stroke-linecap="round" />
    <g stroke="#f0dfb0" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round">
      <line x1="132" y1="196" x2="196" y2="132" />
      <path d="M 164,164 C 154,154 156,144 166,144 C 166,154 174,154 164,164 Z" fill="#183427" stroke-width="4.4" />
      <path d="M 176,152 C 166,142 168,132 178,132 C 178,142 186,142 176,152 Z" fill="#183427" stroke-width="4.4" />
      <path d="M 164,164 C 174,174 184,172 184,162 C 174,162 174,154 164,164 Z" fill="#183427" stroke-width="4.4" />
      <path d="M 176,152 C 186,162 196,160 196,150 C 186,150 186,142 176,152 Z" fill="#183427" stroke-width="4.4" />
      <path d="M 196,132 C 190,124 198,118 206,122 C 204,130 202,134 196,132 Z" fill="#f0dfb0" stroke-width="3.2" />
    </g>
  </g>
</svg>"""


def build_icon_thumbnail_html(a: dict[str, str]) -> str:
    """生成 4:3 纯矢量双分屏扁平主封面（针对 Steam 列表小缩略图优化大字与高对比识别度）。"""
    gear_svg = build_gear_atom_svg()
    globe_svg = build_globe_pickaxe_svg()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  {font_face_css(a)}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    width: {THUMB_W}px;
    height: {THUMB_H}px;
    overflow: hidden;
    background: #13171b;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}

  .canvas {{
    position: relative;
    width: {THUMB_W}px;
    height: {THUMB_H}px;
    overflow: hidden;
  }}

  /* 上半双分屏底色（全宽 4:3，左深钢蓝 × 右深墨绿） */
  .split-left {{
    position: absolute;
    left: 0;
    top: 0;
    width: 600px;
    height: 604px;
    background: linear-gradient(180deg, #253747 0%, #1c2a37 100%);
  }}

  .split-right {{
    position: absolute;
    left: 600px;
    top: 0;
    width: 600px;
    height: 604px;
    background: linear-gradient(180deg, #1d3c2e 0%, #142b21 100%);
  }}

  .vert-divider {{
    position: absolute;
    left: 598.5px;
    top: 0;
    width: 3px;
    height: 604px;
    background: #bab086;
    z-index: 15;
  }}

  .horiz-divider {{
    position: absolute;
    left: 0;
    right: 0;
    top: 604px;
    height: 3px;
    background: #bab086;
    z-index: 30;
  }}

  /* 左右主体铺满各自 600px 宽，小缩略图下字号与徽标大幅提升 */
  .side-col {{
    position: absolute;
    top: 0;
    height: 604px;
    width: 600px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 24px;
    padding-top: 8px;
    z-index: 10;
  }}

  .side-col.is-left {{
    left: 0;
    padding-right: 16px;
  }}

  .side-col.is-right {{
    left: 600px;
    padding-left: 16px;
  }}

  .emblem-wrap {{
    width: 296px;
    height: 296px;
    display: flex;
    align-items: center;
    justify-content: center;
    filter: drop-shadow(0 6px 14px rgba(0, 0, 0, 0.36));
  }}

  .mod-label {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    text-align: center;
  }}

  .mod-line-1 {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 76px;
    line-height: 0.98;
    letter-spacing: 5.5px;
    color: #f3ecda;
    text-shadow: 0 4px 12px rgba(0, 0, 0, 0.44);
    white-space: nowrap;
  }}

  .mod-line-2 {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 62px;
    line-height: 1;
    letter-spacing: 4px;
    color: #e6dbb8;
    text-shadow: 0 4px 12px rgba(0, 0, 0, 0.44);
    white-space: nowrap;
  }}

  /* 正中 × 圆形徽章（对齐双行大字水平中线） */
  .cross-badge {{
    position: absolute;
    left: 554px;
    top: 408px;
    width: 92px;
    height: 92px;
    border-radius: 50%;
    background: #14191f;
    border: 3px solid #bab086;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.52);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 25;
  }}

  /* 下半炭黑品牌底栏（296px，放超大标题与可读数据条） */
  .bottom-band {{
    position: absolute;
    left: 0;
    top: 604px;
    width: {THUMB_W}px;
    height: 296px;
    background: linear-gradient(180deg, #13171b 0%, #171c22 100%);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 22px;
    z-index: 20;
  }}

  .brand-row {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 24px;
  }}

  .brand-logo {{
    width: 82px;
    height: 82px;
    object-fit: contain;
    transform: translateY(3px);
    filter: drop-shadow(0 4px 10px rgba(0, 0, 0, 0.5));
  }}

  .brand-title {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 102px;
    line-height: 0.96;
    letter-spacing: 7px;
    color: #f3ecda;
    text-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
    white-space: nowrap;
  }}

  .brand-accent {{
    color: #f7e4a8;
  }}

  .meta-strip {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 30px;
  }}

  .spec-pill {{
    padding: 6px 20px;
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 30px;
    letter-spacing: 2px;
    color: #ebe0b6;
    background: rgba(24, 38, 46, 0.94);
    border: 2px solid #b5ab82;
    font-variant-numeric: lining-nums;
    white-space: nowrap;
  }}

  .res-delta {{
    display: inline-flex;
    align-items: baseline;
    gap: 12px;
    font-variant-numeric: lining-nums tabular-nums;
  }}

  .delta-old {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 40px;
    color: #a4b2ac;
  }}

  .delta-arrow {{
    font-family: 'SourceHanSerif', serif;
    font-weight: 600;
    font-size: 36px;
    color: #bab086;
  }}

  .delta-new {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 48px;
    color: #f5e2a8;
  }}

  .delta-unit {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 36px;
    letter-spacing: 1px;
    color: #cfc49e;
  }}
</style>
</head>
<body>
<div class="canvas">
  <div class="split-left"></div>
  <div class="split-right"></div>
  <div class="vert-divider"></div>
  <div class="horiz-divider"></div>

  <div class="side-col is-left">
    <div class="emblem-wrap">{gear_svg}</div>
    <div class="mod-label">
      <div class="mod-line-1">TECH</div>
      <div class="mod-line-2">&amp; RES</div>
    </div>
  </div>

  <div class="side-col is-right">
    <div class="emblem-wrap">{globe_svg}</div>
    <div class="mod-label">
      <div class="mod-line-1">REAL</div>
      <div class="mod-line-2">RESOURCES</div>
    </div>
  </div>

  <div class="cross-badge">
    <svg viewBox="0 0 40 40" width="38" height="38" xmlns="http://www.w3.org/2000/svg">
      <line x1="9" y1="9" x2="31" y2="31" stroke="#f0dfb0" stroke-width="4" stroke-linecap="round" />
      <line x1="31" y1="9" x2="9" y2="31" stroke="#f0dfb0" stroke-width="4" stroke-linecap="round" />
    </svg>
  </div>

  <div class="bottom-band">
    <div class="brand-row">
      <img class="brand-logo" src="{a['brand_logo']}" alt="V" />
      <div class="brand-title"><span class="brand-accent">TRRR</span> COMPAT</div>
    </div>
    <div class="meta-strip">
      <div class="spec-pill">1.15.* &nbsp;·&nbsp; v2.4.1</div>
      <div class="res-delta">
        <span class="delta-old">54K</span>
        <span class="delta-arrow">→</span>
        <span class="delta-new">172K</span>
        <span class="delta-unit">Reserves</span>
      </div>
    </div>
  </div>
</div>
</body>
</html>
"""


def build_thumbnail_html(a: dict[str, str], multilang: bool = False) -> str:
    rows_html: list[str] = []
    for res in RESOURCES:
        is_water = res["key"] == "water"
        val_cls = "new-val is-water" if is_water else "new-val"
        if multilang:
            names_block = (
                f'<div class="d-names is-stack">'
                f'<div class="d-en">{res["en"]}</div>'
                f'<div class="d-ml">{format_multilang_html(res, compact=True)}</div>'
                f'</div>'
            )
        else:
            names_block = f'<div class="d-names"><span class="d-en">{res["en"]}</span></div>'

        rows_html.append(
            f"""
      <div class="drow" style="--accent: {res['accent']};">
        <div class="d-icon"><img src="{a['ic_' + res['key']]}" alt="{res['en']}" /></div>
        {names_block}
        <div class="old-val">{res['tr_total']}</div>
        <div class="arrow">→</div>
        <div class="{val_cls}">{res['new_total']}</div>
      </div>"""
        )

    sub_row_html = (
        '<div class="sub-row">'
        '<div class="spec-pill">1.15.* &nbsp;·&nbsp; v2.4.1</div>'
        '</div>'
    )

    en_font_sz = "23px" if multilang else "27px"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  {font_face_css(a)}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    width: {THUMB_W}px;
    height: {THUMB_H}px;
    overflow: hidden;
    background: #151a1f;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}

  .canvas {{
    position: relative;
    width: {THUMB_W}px;
    height: {THUMB_H}px;
    overflow: hidden;
    background: #151a1f;
  }}

  .stage-top {{
    position: absolute;
    left: 0;
    top: 0;
    width: {THUMB_W}px;
    height: 224px;
    background: linear-gradient(180deg, #13171b 0%, #181e24 100%);
    z-index: 1;
  }}

  .stage-lower {{
    position: absolute;
    left: 0;
    top: 224px;
    width: {THUMB_W}px;
    height: 676px;
    background: radial-gradient(ellipse 74% 88% at 50% 48%, #214031 0%, #193326 58%, #13271d 100%);
    z-index: 1;
  }}

  .gold-divider {{
    position: absolute;
    left: 0;
    right: 0;
    top: 224px;
    height: 2.5px;
    background: #bab086;
    z-index: 30;
  }}

  .top-hero {{
    position: absolute;
    left: 155px;
    width: 890px;
    top: 0;
    height: 224px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    z-index: 15;
  }}

  .title-row {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 18px;
  }}

  .title-logo {{
    width: 58px;
    height: 58px;
    object-fit: contain;
    flex-shrink: 0;
    transform: translateY(2px);
    filter: drop-shadow(0 3px 8px rgba(0, 0, 0, 0.5));
  }}

  .title-main {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 70px;
    line-height: 1.02;
    letter-spacing: 5.5px;
    color: #f3ecda;
    text-shadow: 0 3px 10px rgba(0, 0, 0, 0.45);
    white-space: nowrap;
  }}

  .title-accent {{
    color: #f7e4a8;
  }}

  .sub-row {{
    margin-top: 15px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 16px;
  }}

  .title-ml-sub {{
    font-size: 17px;
    line-height: 1;
    color: #b9ae87;
    white-space: nowrap;
  }}

  .spec-pill {{
    padding: 4px 14px;
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 16px;
    letter-spacing: 1.5px;
    color: #ebe0b6;
    background: rgba(24, 38, 46, 0.9);
    border: 1.5px solid #b5ab82;
    font-variant-numeric: lining-nums;
    white-space: nowrap;
  }}

  /* 下半段居中对比面板（居中于 1:1 安全区：x in [190, 1010]，width=820） */
  .compare-panel {{
    position: absolute;
    left: 190px;
    width: 820px;
    top: 256px;
    height: 610px;
    background: linear-gradient(180deg, #273947 0%, #202f3b 100%);
    border: 2.5px solid #bab086;
    box-shadow: 0 18px 36px rgba(6, 12, 10, 0.46);
    display: flex;
    flex-direction: column;
    z-index: 15;
  }}

  .panel-bar {{
    height: 54px;
    padding: 0 40px 0 24px;
    background: #1a2630;
    border-bottom: 2px solid rgba(186, 176, 134, 0.65);
    display: grid;
    grid-template-columns: 1fr 112px 48px 124px;
    align-items: center;
  }}

  .bar-title {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 20px;
    letter-spacing: 1px;
    color: #f0e8d4;
  }}

  .bar-col-old {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 16px;
    letter-spacing: 0.6px;
    color: #9ba8a2;
    text-align: right;
  }}

  .bar-col-arrow {{
    font-family: 'EdSub', Georgia, serif;
    font-size: 16px;
    color: #9e9576;
    text-align: center;
  }}

  .bar-col-new {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 16px;
    letter-spacing: 0.6px;
    color: #f2dfa4;
    text-align: right;
    white-space: nowrap;
  }}

  .panel-rows {{
    flex: 1;
    padding: 14px 20px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 8px;
  }}

  .drow {{
    flex: 1;
    display: grid;
    grid-template-columns: 50px 1fr 112px 48px 124px;
    align-items: center;
    padding: 0 20px 0 14px;
    background: linear-gradient(90deg, rgba(22, 31, 39, 0.9) 0%, rgba(25, 36, 45, 0.8) 100%);
    border: 1.5px solid rgba(186, 176, 134, 0.34);
    border-left: 4.5px solid var(--accent);
  }}

  .d-icon {{
    width: 44px;
    height: 44px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .d-icon img {{
    max-width: 42px;
    max-height: 42px;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    filter: drop-shadow(0 2px 5px rgba(0, 0, 0, 0.52));
  }}

  .d-names {{
    display: flex;
    align-items: center;
    padding-left: 10px;
    min-width: 0;
  }}

  .d-names.is-stack {{
    flex-direction: column;
    align-items: flex-start;
    justify-content: center;
    gap: 5px;
  }}

  .d-en {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: {en_font_sz};
    line-height: 1;
    letter-spacing: 0.4px;
    color: #f4ecda;
    white-space: nowrap;
  }}

  .d-ml {{
    font-size: 13.5px;
    line-height: 1;
    color: #9e9986;
    white-space: nowrap;
  }}

  .d-ml .ml-sep {{
    margin: 0 4.5px;
  }}

  .old-val {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 24px;
    line-height: 1;
    color: #9ba8a2;
    font-variant-numeric: lining-nums tabular-nums;
    text-align: right;
    white-space: nowrap;
  }}

  .arrow {{
    font-family: 'SourceHanSerif', serif;
    font-weight: 600;
    font-size: 22px;
    color: #bab086;
    text-align: center;
  }}

  .new-val {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 32px;
    line-height: 1;
    color: #f5e2a8;
    font-variant-numeric: lining-nums tabular-nums;
    text-align: right;
    white-space: nowrap;
  }}

  .new-val.is-water {{
    color: #8fd2ff;
  }}
</style>
</head>
<body>
<div class="canvas">
  <div class="stage-top"></div>
  <div class="stage-lower"></div>
  <div class="gold-divider"></div>

  <div class="top-hero">
    <div class="title-row">
      <img class="title-logo" src="{a['brand_logo']}" alt="V" />
      <div class="title-main"><span class="title-accent">TRRR</span> COMPAT</div>
    </div>
    {sub_row_html}
  </div>

  <div class="compare-panel">
    <div class="panel-bar">
      <div class="bar-title">Global Resources</div>
      <div class="bar-col-old">Tech &amp; Res</div>
      <div class="bar-col-arrow">→</div>
      <div class="bar-col-new">TRRR Compat</div>
    </div>

    <div class="panel-rows">{''.join(rows_html)}
    </div>
  </div>
</div>
</body>
</html>
"""


def build_poster_html(a: dict[str, str]) -> str:
    rows_html: list[str] = []
    for res in RESOURCES:
        is_water = res["key"] == "water"
        val_cls = "p-new is-water" if is_water else "p-new"
        rows_html.append(
            f"""
      <div class="prow" style="--accent: {res['accent']};">
        <div class="p-icon"><img src="{a['ic_' + res['key']]}" alt="{res['en']}" /></div>
        <div class="p-names">
          <div class="p-en">{res['en']}</div>
          <div class="p-ml">{format_multilang_html(res, compact=False)}</div>
        </div>
        <div class="p-states">{res['states']}</div>
        <div class="p-top">{res['top_state']} <span class="p-top-val">({res['top_val']})</span></div>
        <div class="p-old">{res['tr_total']}</div>
        <div class="p-arrow">→</div>
        <div class="{val_cls}">{res['new_total']}</div>
      </div>"""
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  {font_face_css(a)}

  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}

  html, body {{
    width: {POSTER_W}px;
    height: {POSTER_H}px;
    overflow: hidden;
    background: #151a1f;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}

  .canvas {{
    position: relative;
    width: {POSTER_W}px;
    height: {POSTER_H}px;
    overflow: hidden;
    background: #151a1f;
  }}

  .stage-top {{
    position: absolute;
    left: 0;
    top: 0;
    width: {POSTER_W}px;
    height: 214px;
    background: linear-gradient(180deg, #13171b 0%, #181e24 100%);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    z-index: 5;
  }}

  .stage-lower {{
    position: absolute;
    left: 0;
    top: 214px;
    width: {POSTER_W}px;
    height: 866px;
    background: radial-gradient(ellipse 72% 88% at 50% 48%, #214031 0%, #193326 58%, #13271d 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 5;
  }}

  .gold-divider {{
    position: absolute;
    left: 0;
    right: 0;
    top: 214px;
    height: 2.5px;
    background: #bab086;
    z-index: 30;
  }}

  .title-row {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 22px;
  }}

  .title-logo {{
    width: 64px;
    height: 64px;
    object-fit: contain;
    flex-shrink: 0;
    transform: translateY(2px);
    filter: drop-shadow(0 3px 8px rgba(0, 0, 0, 0.5));
  }}

  .title-main {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 76px;
    line-height: 1.02;
    letter-spacing: 6px;
    color: #f3ecda;
    text-shadow: 0 3px 10px rgba(0, 0, 0, 0.45);
    white-space: nowrap;
  }}

  .title-accent {{
    color: #f7e4a8;
  }}

  .sub-row {{
    margin-top: 15px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 20px;
  }}

  .title-ml-sub {{
    font-size: 20px;
    line-height: 1;
    color: #c4b88d;
    white-space: nowrap;
  }}

  .spec-pill {{
    padding: 4px 15px;
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 17px;
    letter-spacing: 1.5px;
    color: #ebe0b6;
    background: rgba(24, 38, 46, 0.9);
    border: 1.5px solid #b5ab82;
    font-variant-numeric: lining-nums;
  }}

  .hero-url {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 19px;
    letter-spacing: 0.6px;
    color: #9baea6;
    white-space: nowrap;
  }}

  /* 宽屏单面板 */
  .compare-panel {{
    width: 1560px;
    height: 774px;
    background: linear-gradient(180deg, #273947 0%, #202f3b 100%);
    border: 2.5px solid #bab086;
    box-shadow: 0 22px 44px rgba(6, 12, 10, 0.48);
    display: flex;
    flex-direction: column;
  }}

  .panel-bar {{
    height: 64px;
    padding: 0 54px 0 32px;
    background: #1a2630;
    border-bottom: 2px solid rgba(186, 176, 134, 0.65);
    display: grid;
    grid-template-columns: 1fr 112px 308px 156px 62px 170px;
    align-items: center;
  }}

  .bar-title {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 24px;
    letter-spacing: 1px;
    color: #f0e8d4;
  }}

  .bar-col-muted {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 19px;
    letter-spacing: 0.6px;
    color: #9ba8a2;
  }}

  .bar-col-states {{
    text-align: right;
    padding-right: 32px;
  }}

  .bar-col-top {{
    text-align: left;
    padding-left: 12px;
  }}

  .bar-col-old {{
    text-align: right;
  }}

  .bar-col-arrow {{
    font-family: 'EdSub', Georgia, serif;
    font-size: 19px;
    color: #9e9576;
    text-align: center;
  }}

  .bar-col-new {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 19px;
    letter-spacing: 0.6px;
    color: #f2dfa4;
    text-align: right;
    white-space: nowrap;
  }}

  .panel-rows {{
    flex: 1;
    padding: 16px 26px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 10px;
  }}

  .prow {{
    flex: 1;
    display: grid;
    grid-template-columns: 62px 1fr 112px 308px 156px 62px 170px;
    align-items: center;
    padding: 0 28px 0 18px;
    background: linear-gradient(90deg, rgba(22, 31, 39, 0.9) 0%, rgba(25, 36, 45, 0.8) 100%);
    border: 1.5px solid rgba(186, 176, 134, 0.34);
    border-left: 5px solid var(--accent);
  }}

  .p-icon {{
    width: 54px;
    height: 54px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}

  .p-icon img {{
    max-width: 52px;
    max-height: 52px;
    width: auto;
    height: auto;
    object-fit: contain;
    display: block;
    filter: drop-shadow(0 3px 6px rgba(0, 0, 0, 0.52));
  }}

  .p-names {{
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 7px;
    padding-left: 14px;
    min-width: 0;
  }}

  .p-en {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 30px;
    line-height: 1;
    letter-spacing: 0.4px;
    color: #f4ecda;
    white-space: nowrap;
  }}

  .p-ml {{
    font-size: 16.5px;
    line-height: 1;
    color: #9e9986;
    white-space: nowrap;
  }}

  .p-states {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 24px;
    line-height: 1;
    color: #9fb0a8;
    font-variant-numeric: lining-nums tabular-nums;
    text-align: right;
    padding-right: 32px;
    white-space: nowrap;
  }}

  .p-top {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 23px;
    line-height: 1;
    color: #d6d0bd;
    padding-left: 12px;
    white-space: nowrap;
  }}

  .p-top-val {{
    color: #9aa8a0;
    font-variant-numeric: lining-nums tabular-nums;
  }}

  .p-old {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 29px;
    line-height: 1;
    color: #9ba8a2;
    font-variant-numeric: lining-nums tabular-nums;
    text-align: right;
    white-space: nowrap;
  }}

  .p-arrow {{
    font-family: 'SourceHanSerif', serif;
    font-weight: 600;
    font-size: 26px;
    color: #bab086;
    text-align: center;
  }}

  .p-new {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 38px;
    line-height: 1;
    color: #f5e2a8;
    font-variant-numeric: lining-nums tabular-nums;
    text-align: right;
    white-space: nowrap;
  }}

  .p-new.is-water {{
    color: #8fd2ff;
  }}
</style>
</head>
<body>
<div class="canvas">
  <div class="stage-top">
    <div class="title-row">
      <img class="title-logo" src="{a['brand_logo']}" alt="V" />
      <div class="title-main"><span class="title-accent">TRRR</span> COMPAT</div>
    </div>
    <div class="sub-row">
      <div class="spec-pill">1.15.* &nbsp;·&nbsp; v2.4.1</div>
      <div class="hero-url">vic3database.org/en/playset/tr-rr-compat</div>
    </div>
  </div>

  <div class="gold-divider"></div>

  <div class="stage-lower">
    <div class="compare-panel">
      <div class="panel-bar">
        <div class="bar-title">Global Resources</div>
        <div class="bar-col-muted bar-col-states">States</div>
        <div class="bar-col-muted bar-col-top">Top State</div>
        <div class="bar-col-muted bar-col-old">Tech &amp; Res</div>
        <div class="bar-col-arrow">→</div>
        <div class="bar-col-new">TRRR Compat</div>
      </div>

      <div class="panel-rows">{''.join(rows_html)}
      </div>
    </div>
  </div>
</div>
</body>
</html>
"""


def render_html_to_image(
    browser: str,
    html_text: str,
    width: int,
    height: int,
    tmp_dir: Path,
    stem: str,
    scale: int = 2,
) -> Image.Image:
    html_path = tmp_dir / f"{stem}.html"
    raw_png = tmp_dir / f"{stem}_{scale}x.png"
    profile_dir = tmp_dir / f"prof_{stem}_{scale}x"
    profile_dir.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html_text, encoding="utf-8")

    cmd = [
        browser,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-crash-reporter",
        "--hide-scrollbars",
        "--allow-file-access-from-files",
        "--run-all-compositor-stages-before-draw",
        "--disable-new-content-rendering-timeout",
        f"--force-device-scale-factor={scale}",
        f"--user-data-dir={profile_dir}",
        f"--window-size={width},{height}",
        "--virtual-time-budget=5000",
        f"--screenshot={raw_png}",
        file_uri(html_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0 or not raw_png.is_file():
        raise RuntimeError(
            f"无头渲染失败 ({stem}, scale={scale}, code={res.returncode}):\n{res.stderr}"
        )

    with Image.open(raw_png) as rendered:
        im = rendered.convert("RGB")
    if im.size != (width, height):
        im = im.resize((width, height), Image.Resampling.LANCZOS)
    return im


def verify_stage_pixels(img: Image.Image, divider_y: int) -> list[str]:
    w, h = img.size
    errors: list[str] = []
    for name, (x, y) in [
        ("divider_left", (32, divider_y + 1)),
        ("divider_mid", (w // 2, divider_y + 1)),
        ("divider_right", (w - 32, divider_y + 1)),
    ]:
        r, g, b = img.getpixel((x, y))
        if not (r > 140 and g > 130 and b > 90):
            errors.append(f"{name}@{x},{y}={r,g,b}")
    for name, (x, y) in [
        ("emerald_left", (48, divider_y + 160)),
        ("emerald_right", (w - 48, divider_y + 160)),
        ("emerald_bottom", (w // 2, h - 14)),
    ]:
        r, g, b = img.getpixel((x, y))
        if not (g > r + 6 and g > 28):
            errors.append(f"{name}@{x},{y}={r,g,b}")
    return errors


def save_png_under_limit(img: Image.Image, out_path: Path, limit_bytes: int) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = img.convert("RGB")
    rgb.save(out_path, format="PNG", optimize=True, compress_level=9)
    sz = out_path.stat().st_size
    if sz <= limit_bytes:
        return sz
    q = rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    q.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path.stat().st_size


def save_jpeg_under_limit(img: Image.Image, out_path: Path, limit_bytes: int) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = img.convert("RGB")
    for q in (93, 90, 86, 82, 78):
        rgb.save(out_path, format="JPEG", quality=q, optimize=True, progressive=True, subsampling=0)
        sz = out_path.stat().st_size
        if sz <= limit_bytes:
            return sz
    rgb.save(out_path, format="JPEG", quality=80, optimize=True, progressive=True)
    return out_path.stat().st_size


def verify_icon_pixels(img: Image.Image, divider_y: int = 604) -> list[str]:
    w, h = img.size
    errors: list[str] = []
    for name, (x, y) in [
        ("horiz_left", (40, divider_y + 1)),
        ("horiz_mid", (w // 2, divider_y + 1)),
        ("horiz_right", (w - 40, divider_y + 1)),
    ]:
        r, g, b = img.getpixel((x, y))
        if not (r > 140 and g > 130 and b > 90):
            errors.append(f"{name}@{x},{y}={r,g,b}")
    # Check left blue and right emerald fields
    r_l, g_l, b_l = img.getpixel((80, 300))
    if not (b_l > r_l + 10):
        errors.append(f"left_steel_blue={r_l,g_l,b_l}")
    r_r, g_r, b_r = img.getpixel((w - 80, 300))
    if not (g_r > r_r + 10):
        errors.append(f"right_emerald={r_r,g_r,b_r}")
    return errors


def _render_thumb_variant(
    browser: str,
    assets: dict[str, str],
    tmp_dir: Path,
    variant: str,
    out_path: Path,
    stem: str,
) -> int:
    if variant == "icon":
        html = build_icon_thumbnail_html(assets)
    else:
        html = build_thumbnail_html(assets, multilang=(variant == "multi"))
    img = None
    last_errs: list[str] = []
    for scale in (2, 1):
        cand = render_html_to_image(browser, html, THUMB_W, THUMB_H, tmp_dir, stem, scale)
        errs = verify_icon_pixels(cand) if variant == "icon" else verify_stage_pixels(cand, 224)
        if not errs:
            img = cand
            print(f"{stem} verified cleanly at {scale}x.")
            break
        last_errs = errs
    if img is None:
        raise RuntimeError(f"封面像素验收失败 ({stem}): {last_errs}")
    sz = save_png_under_limit(img, out_path, THUMB_MAX_BYTES)
    if sz >= 1024 * 1024:
        raise RuntimeError(f"封面超过 Steam 1 MB 限制 ({stem}): {sz} bytes")
    print(f"THUMB_OK: {out_path} ({THUMB_W}x{THUMB_H}, {sz:,} bytes / {sz / 1024:.1f} KB)")
    return sz


def main() -> int:
    parser = argparse.ArgumentParser(description="生成英文优先 MSL 风格 4:3 封面与 16:9 总览海报")
    parser.add_argument("--only", choices=("all", "thumbnail", "poster"), default="all")
    parser.add_argument("--thumb-variant", choices=("icon", "en", "multi", "both"), default="icon")
    args = parser.parse_args()

    browser = find_browser()
    assets = prepare_assets()
    tmp_dir = Path(tempfile.mkdtemp(prefix="trrr_visuals_"))
    try:
        if args.only in ("all", "thumbnail"):
            if args.thumb_variant == "both":
                _render_thumb_variant(browser, assets, tmp_dir, "en", ASSETS_THUMB_EN, "thumb_en")
                _render_thumb_variant(browser, assets, tmp_dir, "multi", ASSETS_THUMB_MULTI, "thumb_multi")
                shutil.copy2(ASSETS_THUMB_MULTI, ASSETS_THUMB)
                shutil.copy2(ASSETS_THUMB_MULTI, MOD_THUMB)
                print(f"THUMB_SYNC (default=multi): {ASSETS_THUMB} & {MOD_THUMB}")
            else:
                _render_thumb_variant(browser, assets, tmp_dir, args.thumb_variant, ASSETS_THUMB, f"thumb_{args.thumb_variant}")
                MOD_THUMB.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ASSETS_THUMB, MOD_THUMB)
                print(f"THUMB_SYNC: {MOD_THUMB}")

        if args.only in ("all", "poster"):
            poster_html = build_poster_html(assets)
            poster_img = None
            last_errs: list[str] = []
            for scale in (2, 1):
                cand = render_html_to_image(browser, poster_html, POSTER_W, POSTER_H, tmp_dir, "poster", scale)
                errs = verify_stage_pixels(cand, 214)
                if not errs:
                    poster_img = cand
                    print(f"POSTER verified cleanly at {scale}x.")
                    break
                last_errs = errs
            if poster_img is None:
                raise RuntimeError(f"总览海报像素验收失败: {last_errs}")

            psz = save_jpeg_under_limit(poster_img, POSTER_OUT, POSTER_MAX_BYTES)
            print(f"POSTER_OK: {POSTER_OUT} ({POSTER_W}x{POSTER_H}, {psz:,} bytes / {psz / 1024:.1f} KB)")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
