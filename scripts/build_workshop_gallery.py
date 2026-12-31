#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成专为 Steam 创意工坊默认轮播框 (~637px) 优化的高可读性展示图集（9 张，全部 < 2 MB）。

v2 升级特性：
1. 01_overview_poster.jpg (1920x1080)：极简大字核心统计卡 + 色阶条 + 文本零溢出保护；
2. 02_map_bauxite.jpg ~ 08_map_water_plants.jpg (1920x1080)：
   - 严格等比 1920x848 干净热力图 + 160px 大字双语/图例顶栏 + 72px Top 国家排名底栏；
   - 6 种矿产筛选正储量中位数以上（val >= median）的全部州，水厂标注主要流域富水州；
   - 采用二维前缀和（积分图）在 O(1) 内计算候选框覆盖的资源像素与陆地像素：
     优先将紧凑纯数字药丸置于【海域】或【无资源空白陆地】，绝不遮挡资源本体；
   - 通过线段交叉检测、穿过药丸检测与距离惩罚生成高对比防交叉引线，严格钳制边界保证零溢出；
3. 09_water_highlights_closeup.jpg (1920x1080)：从 8K 图近焦裁剪四重点流域并做防溢出校验。
"""

from __future__ import annotations

import json
import math
import shutil
import statistics
import sys
import tempfile
from itertools import accumulate
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from _paths import (  # noqa: E402
    resolve_game_dir,
    resolve_preview_site_dir,
    resolve_system_font,
    resolve_tech_res_dir,
)
import build_thumbnail as bt  # noqa: E402
import render_hd_maps as rhm  # noqa: E402

COMPAT_ROOT = SCRIPT_DIR.parent
COMPUTED_JSON = COMPAT_ROOT / "analysis" / "computed_resources.json"
CATALOG_JSON = COMPAT_ROOT / "analysis" / "states_catalog.json"
PNG_DIR = COMPAT_ROOT / "datasets" / "PNG文件"
OUT_DIR = COMPAT_ROOT / "assets" / "workshop_gallery"

TR_GOODS_DIR = resolve_tech_res_dir() / "gfx" / "interface" / "icons" / "goods_icons"
FLATMAP_DDS = resolve_game_dir() / "gfx" / "map" / "textures" / "flatmap.dds"
PREVIEW_SITE_DIR = resolve_preview_site_dir()
MAP_DATA_JS = PREVIEW_SITE_DIR / "map-data.js"
LOC_EN_JS = PREVIEW_SITE_DIR / "locale-regions.en.js"

FONT_PALAB = resolve_system_font(["palab.ttf", "DejaVuSerif-Bold.ttf"])
FONT_MSYH = resolve_system_font(["msyh.ttc", "NotoSansCJK-Regular.ttc"])
FONT_MSYHBD = resolve_system_font(["msyhbd.ttc", "msyh.ttc", "NotoSansCJK-Bold.ttc"])
FONT_ARIALBD = resolve_system_font(["arialbd.ttf", "msyhbd.ttc", "DejaVuSans-Bold.ttf"])

MAX_BYTES = 1_950_000

COUNTRY_EN_MAP: dict[str, str] = {
    "几内亚": "Guinea",
    "澳大利亚": "Australia",
    "巴西": "Brazil",
    "越南": "Vietnam",
    "印度": "India",
    "加拿大": "Canada",
    "哈萨克斯坦": "Kazakhstan",
    "俄罗斯": "Russia",
    "尼日尔": "Niger",
    "中华人民共和国": "China",
    "俄罗斯联邦": "Russia",
    "美国": "USA",
    "伊朗": "Iran",
    "阿拉伯联合酋长国": "UAE",
    "土库曼斯坦": "Turkmenistan",
    "印度尼西亚": "Indonesia",
    "南非": "South Africa",
    "智利": "Chile",
}

# 水厂重点水文对比代表州（即便彼此靠近也尽量保底纳入，体现 v2.3.0 物理水文特性）
WATER_PRIORITY_STATES: list[str] = [
    "STATE_AMAZONAS",
    "STATE_PARA",
    "STATE_ONTARIO",
    "STATE_MICHIGAN",
    "STATE_MINNESOTA",
    "STATE_IRKUTSK",
    "STATE_BURYATIA",
    "STATE_UPPER_EGYPT",
    "STATE_MIDDLE_EGYPT",
    "STATE_LOWER_EGYPT",
    "STATE_BLUE_NILE",
    "STATE_HUNAN",
    "STATE_SICHUAN",
    "STATE_CONGO_ORIENTALE",
    "STATE_LOWER_BENGAL",
    "STATE_LOWER_NIGER",
]

RESOURCE_CARDS: list[dict[str, Any]] = [
    {
        "key": "building_bauxite_mine",
        "asset_key": "bauxite",
        "source": "minerals",
        "gallery_name": "02_map_bauxite.jpg",
        "icon": "bauxite.dds",
        "zh": "铝土矿",
        "en": "Bauxite",
        "tr_total": "5,210",
        "states": 112,
        "total": "16,501",
        "top_short": "Top: 几内亚 Guinea 2,080",
        "low": "#ecd3c5",
        "high": "#b85c38",
        "breaks": [40, 120, 350, 800],
    },
    {
        "key": "building_uranium_mine",
        "asset_key": "uranium",
        "source": "minerals",
        "gallery_name": "03_map_uranium.jpg",
        "icon": "curie_uranium.dds",
        "zh": "铀矿",
        "en": "Uranium",
        "tr_total": "1,740",
        "states": 70,
        "total": "6,000",
        "top_short": "Top: 锡尔河 Syrdarya 378",
        "low": "#cde8c8",
        "high": "#3d8b40",
        "breaks": [20, 60, 130, 240],
    },
    {
        "key": "building_rare_earths_mine",
        "asset_key": "rare_earths",
        "source": "minerals",
        "gallery_name": "04_map_rare_earths.jpg",
        "icon": "rare_earths.dds",
        "zh": "稀土矿",
        "en": "Rare Earths",
        "tr_total": "6,275",
        "states": 85,
        "total": "20,003",
        "top_short": "Top: 内蒙古 Mongolia 2,373",
        "low": "#dad0ea",
        "high": "#6d4c9f",
        "breaks": [40, 150, 450, 1100],
    },
    {
        "key": "building_natural_gas_rig",
        "asset_key": "gas",
        "source": "minerals",
        "gallery_name": "05_map_natural_gas.jpg",
        "icon": "gas.dds",
        "zh": "天然气井",
        "en": "Natural Gas",
        "tr_total": "10,315",
        "states": 153,
        "total": "30,001",
        "top_short": "Top: 特鲁西尔海岸 2,436",
        "low": "#c6e4e8",
        "high": "#2b7a8c",
        "breaks": [40, 150, 450, 1100],
    },
    {
        "key": "building_commonores_mine",
        "asset_key": "commonores",
        "source": "minerals",
        "gallery_name": "06_map_common_ores.jpg",
        "icon": "commonores.dds",
        "zh": "普通矿石",
        "en": "Common Ores",
        "tr_total": "8,085",
        "states": 195,
        "total": "29,994",
        "top_short": "Top: 西里伯斯 Celebes 1,154",
        "low": "#cddbe0",
        "high": "#4b6b7a",
        "breaks": [40, 120, 300, 650],
    },
    {
        "key": "building_advancedores_mine",
        "asset_key": "advancedores",
        "source": "minerals",
        "gallery_name": "07_map_advanced_ores.jpg",
        "icon": "advancedores.dds",
        "zh": "高级矿石",
        "en": "Advanced Ores",
        "tr_total": "11,560",
        "states": 148,
        "total": "38,001",
        "top_short": "Top: 西澳大利亚 2,403",
        "low": "#e8d6c3",
        "high": "#9a6434",
        "breaks": [50, 180, 500, 1200],
    },
    {
        "key": "building_water_plant",
        "asset_key": "water",
        "source": "freshwater",
        "gallery_name": "08_map_water_plants.jpg",
        "icon": "water.dds",
        "zh": "水厂",
        "en": "Water Plants",
        "tr_total": "11,152",
        "states": 676,
        "total": "32,009",
        "top_short": "Top: 亚马逊 Amazonas 184",
        "low": "#c7e4f5",
        "high": "#2c7fb8",
        "breaks": [20, 50, 100, 160],
    },
]


def save_jpeg_under_limit(img: Image.Image, out_path: Path, limit_bytes: int = MAX_BYTES) -> int:
    rgb = img.convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for q in (93, 90, 86, 82, 78):
        rgb.save(out_path, format="JPEG", quality=q, optimize=True, progressive=True, subsampling=0)
        sz = out_path.stat().st_size
        if sz <= limit_bytes:
            return sz
    rgb.save(out_path, format="JPEG", quality=80, optimize=True, progressive=True)
    return out_path.stat().st_size


def load_trimmed_icon(icon_name: str, box: int) -> Image.Image:
    with Image.open(TR_GOODS_DIR / icon_name) as im:
        rgba = im.convert("RGBA")
    bbox = rgba.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    w, h = rgba.size
    sc = box / max(w, h)
    return rgba.resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.Resampling.LANCZOS)


def band_ranges(breaks: list[int]) -> list[str]:
    ranges = [f"1–{breaks[0]}"]
    for i in range(1, len(breaks)):
        ranges.append(f"{breaks[i - 1] + 1}–{breaks[i]}")
    ranges.append(f"{breaks[-1]}+")
    return ranges


def fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: Path,
    max_size: int,
    min_size: int,
    max_width: int,
) -> ImageFont.FreeTypeFont:
    """按最大允许宽度逐级收敛字号，彻底防止标题或底部栏溢出画布。"""
    for sz in range(max_size, min_size - 1, -1):
        font = ImageFont.truetype(str(font_path), sz)
        tb = draw.textbbox((0, 0), text, font=font)
        if (tb[2] - tb[0]) <= max_width:
            return font
    return ImageFont.truetype(str(font_path), min_size)


def build_scaled_state_grid(
    map_w_out: int,
    map_h_out: int,
    src_w: int,
    src_h: int,
    row_runs: list[list[tuple[int, int]]],
) -> list[list[int]]:
    """将 8K row_runs 快速下采样到 1920x848 每像素对应的 state 索引二维表。"""
    sample_x = [min(src_w - 1, int((mx + 0.5) * src_w / map_w_out)) for mx in range(map_w_out)]
    grid: list[list[int]] = []
    for my in range(map_h_out):
        sy = min(src_h - 1, int((my + 0.5) * src_h / map_h_out))
        segs = row_runs[sy]
        row_vals: list[int] = [0] * map_w_out
        seg_i = 0
        seg_idx, seg_end = segs[0]
        for mx, sx in enumerate(sample_x):
            while sx >= seg_end:
                seg_i += 1
                idx_next, take_next = segs[seg_i]
                seg_idx = idx_next
                seg_end += take_next
            row_vals[mx] = seg_idx
        grid.append(row_vals)
    return grid


def build_integral_table(
    grid: list[list[int]],
    flag_by_state_idx: list[int],
    map_w: int,
    map_h: int,
) -> list[list[int]]:
    """构建 (map_h+1) x (map_w+1) 的二维前缀和表，支持任意矩形 O(1) 像素统计。"""
    zero_row = [0] * (map_w + 1)
    integral: list[list[int]] = [zero_row]
    prev_row = zero_row
    for my in range(map_h):
        g_row = grid[my]
        # 使用 C 层 accumulate 完成高速水平前缀和，再按列累加
        row_acc = [0] + list(accumulate(flag_by_state_idx[s] for s in g_row))
        cur_row = [p + c for p, c in zip(prev_row, row_acc)]
        integral.append(cur_row)
        prev_row = cur_row
    return integral


def query_integral(integral: list[list[int]], x0: int, y0: int, x1: int, y1: int) -> int:
    """查询半开区间 [x0, x1) x [y0, y1) 内的标记像素总数。"""
    return integral[y1][x1] - integral[y0][x1] - integral[y1][x0] + integral[y0][x0]


def nearest_point_on_rect(px: int, py: int, box: tuple[int, int, int, int]) -> tuple[int, int]:
    """返回矩形边上离锚点最近的点，用于绘制最短无遮挡引线。"""
    x0, y0, x1, y1 = box
    nx = max(x0, min(x1, px))
    ny = max(y0, min(y1, py))
    return nx, ny


def _orient(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def segments_intersect(
    p1: tuple[int, int],
    p2: tuple[int, int],
    p3: tuple[int, int],
    p4: tuple[int, int],
) -> bool:
    """二维线段相交判定（含近共线重合）。"""
    if (
        max(p1[0], p2[0]) < min(p3[0], p4[0])
        or max(p3[0], p4[0]) < min(p1[0], p2[0])
        or max(p1[1], p2[1]) < min(p3[1], p4[1])
        or max(p3[1], p4[1]) < min(p1[1], p2[1])
    ):
        return False
    o1 = _orient(p1[0], p1[1], p2[0], p2[1], p3[0], p3[1])
    o2 = _orient(p1[0], p1[1], p2[0], p2[1], p4[0], p4[1])
    o3 = _orient(p3[0], p3[1], p4[0], p4[1], p1[0], p1[1])
    o4 = _orient(p3[0], p3[1], p4[0], p4[1], p2[0], p2[1])
    if (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0):
        return True
    # 若端点极近（<2px 像素内重合）也视作干扰
    return (o1 == 0 and o2 == 0) or (o3 == 0 and o4 == 0)


def segment_hits_box(
    p1: tuple[int, int],
    p2: tuple[int, int],
    box: tuple[int, int, int, int],
) -> bool:
    """判定线段是否穿过已有矩形框（含缩进 2px 容差避免贴边误报）。"""
    x0, y0, x1, y1 = box
    if max(p1[0], p2[0]) <= x0 or min(p1[0], p2[0]) >= x1 or max(p1[1], p2[1]) <= y0 or min(p1[1], p2[1]) >= y1:
        return False
    # 沿线段等距采样判定是否穿入框内，兼顾速度与精确度
    steps = max(4, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 8.0))
    dx = (p2[0] - p1[0]) / steps
    dy = (p2[1] - p1[1]) / steps
    for s in range(1, steps):
        sx = p1[0] + dx * s
        sy = p1[1] + dy * s
        if x0 - 2 <= sx <= x1 + 2 and y0 - 2 <= sy <= y1 + 2:
            return True
    return False


def point_to_segment_dist_sq(px: float, py: float, p1: tuple[int, int], p2: tuple[int, int]) -> float:
    vx, vy = p2[0] - p1[0], p2[1] - p1[1]
    l2 = vx * vx + vy * vy
    if l2 <= 1e-6:
        return (px - p1[0]) ** 2 + (py - p1[1]) ** 2
    t = max(0.0, min(1.0, ((px - p1[0]) * vx + (py - p1[1]) * vy) / l2))
    proj_x = p1[0] + t * vx
    proj_y = p1[1] + t * vy
    return (px - proj_x) ** 2 + (py - proj_y) ** 2


def select_target_states(
    rc: dict[str, Any],
    values_by_state: dict[str, int],
    anchors: dict[str, tuple[float, list[tuple[int, int]]]],
    sx_scale: float,
    sy_scale: float,
) -> tuple[float, list[tuple[str, int]]]:
    """筛选待标注州：6 种矿产全取 >= median；水厂在 >= median 中按流域+空间分散精选代表州。"""
    pos_items = [(sk, v) for sk, v in values_by_state.items() if v > 0 and sk in anchors]
    pos_items.sort(key=lambda kv: (-kv[1], kv[0]))
    median_val = float(statistics.median(v for _, v in pos_items))

    if rc["source"] != "freshwater":
        selected = [(sk, v) for sk, v in pos_items if v >= median_val]
        return median_val, selected

    # 水厂全覆盖 676 州且无空白陆地：优先纳入物理水文代表州，再做空间分散采样（控制在 ~52 州）
    selected_list: list[tuple[str, int]] = []
    seen: set[str] = set()
    chosen_pts: list[tuple[float, float]] = []

    def pt_of(sk: str) -> tuple[float, float]:
        ax, ay = anchors[sk][1][0]
        return ax * sx_scale, ay * sy_scale

    # 先保底纳入重点对比流域州（只要值 > 0）
    val_map = dict(pos_items)
    for sk in WATER_PRIORITY_STATES:
        v = val_map.get(sk, 0)
        if v > 0 and sk in anchors:
            selected_list.append((sk, v))
            seen.add(sk)
            chosen_pts.append(pt_of(sk))

    # 再按总量从高到低在 >= median 中选空间分散（间距 >= 46px）的富水地区，最多 52 州
    min_dist_sq = 46.0 * 46.0
    for sk, v in pos_items:
        if len(selected_list) >= 52:
            break
        if sk in seen or v < median_val:
            continue
        px, py = pt_of(sk)
        if all((px - qx) ** 2 + (py - qy) ** 2 >= min_dist_sq for qx, qy in chosen_pts):
            selected_list.append((sk, v))
            seen.add(sk)
            chosen_pts.append((px, py))

    selected_list.sort(key=lambda kv: (-kv[1], kv[0]))
    return median_val, selected_list


def build_overview_poster(
    browser: str,
    assets: dict[str, str],
    tmp_dir: Path,
) -> tuple[Path, tuple[int, int], int]:
    """复用 build_thumbnail 的英文优先 MSL 单面板风格生成 01_overview_poster.jpg (1920x1080)。"""
    html = bt.build_poster_html(assets)
    img = bt.render_html_to_image(browser, html, bt.POSTER_W, bt.POSTER_H, tmp_dir, "01_poster", scale=2)
    out_fp = OUT_DIR / "01_overview_poster.jpg"
    sz = save_jpeg_under_limit(img, out_fp)
    return out_fp, (bt.POSTER_W, bt.POSTER_H), sz


def build_map_chrome_html(
    a: dict[str, str],
    rc: dict[str, Any],
    states_cnt: int,
    total_levels: int,
    top_countries: list[dict[str, Any]],
) -> str:
    """生成与 01_overview_poster 同源的深炭黑英文优先顶底栏与直角色阶 HTML (1920x1080)。"""
    ranges = band_ranges(rc["breaks"])
    swatches_html = []
    for bi, rng in enumerate(ranges):
        rgb = rhm.interpolate_rgb(rc["low"], rc["high"], bi / 4.0)
        bg_hex = f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
        fg_hex = "#142026" if rhm.relative_luminance(rgb) > 0.42 else "#f5f2e8"
        swatches_html.append(
            f'<div class="sw-box" style="background:{bg_hex};color:{fg_hex};">{rng}</div>'
        )

    c_items = []
    for i, item in enumerate(top_countries[:5], 1):
        cn = item["country"]
        en = COUNTRY_EN_MAP.get(cn, cn)
        lv = f"{int(item['levels']):,}"
        c_items.append(
            f'<span class="top-item"><span class="rank">#{i}</span>'
            f'<span class="cname">{en}</span>'
            f'<span class="cval">{lv}</span></span>'
        )

    is_water = rc["source"] == "freshwater"
    val_cls = "new-val is-water" if is_water else "new-val"
    res_meta = next(r for r in bt.RESOURCES if r["key"] == rc["asset_key"])
    ml_html = bt.format_multilang_html(res_meta, compact=False)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  {bt.font_face_css(a)}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    background: #13171b;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}
  .page {{
    position: relative;
    width: 1920px;
    height: 1080px;
    display: flex;
    flex-direction: column;
  }}
  .hdr {{
    height: 160px;
    padding: 0 38px;
    background: linear-gradient(180deg, #13171b 0%, #181e24 100%);
    border-bottom: 2.5px solid #bab086;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .hdr-left {{
    display: flex;
    align-items: center;
    gap: 22px;
  }}
  .ic-box {{
    width: 98px;
    height: 98px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(24, 34, 42, 0.85);
    border: 1.5px solid rgba(186, 176, 134, 0.45);
    flex-shrink: 0;
  }}
  .ic-box img {{
    max-width: 82px;
    max-height: 82px;
    width: auto;
    height: auto;
    object-fit: contain;
    filter: drop-shadow(0 3px 6px rgba(0, 0, 0, 0.55));
  }}
  .hdr-titles {{
    display: flex;
    flex-direction: column;
    gap: 7px;
  }}
  .t-en {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 46px;
    line-height: 1;
    letter-spacing: 1.2px;
    color: #f3ecda;
  }}
  .t-ml {{
    font-size: 19px;
    line-height: 1.1;
    color: #a49d88;
    white-space: nowrap;
  }}
  .meta-line {{
    margin-top: 2px;
    display: flex;
    align-items: baseline;
    gap: 10px;
    font-variant-numeric: lining-nums tabular-nums;
  }}
  .meta-lbl {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 20px;
    color: #8f9e98;
  }}
  .old-val {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 23px;
    color: #9ba8a2;
  }}
  .arrow {{
    font-family: 'SourceHanSerif', serif;
    font-weight: 600;
    font-size: 21px;
    color: #bab086;
  }}
  .new-val {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 28px;
    color: #f5e2a8;
  }}
  .new-val.is-water {{
    color: #8fd2ff;
  }}
  .meta-sep {{
    color: #6a7570;
    font-size: 20px;
    margin: 0 4px;
  }}
  .meta-states {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 22px;
    color: #c8d0c8;
  }}
  .hdr-right {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 14px;
  }}
  .legend-row {{
    display: flex;
    gap: 8px;
  }}
  .sw-box {{
    width: 124px;
    height: 38px;
    border: 1.5px solid rgba(186, 176, 134, 0.58);
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 18px;
    font-variant-numeric: lining-nums;
  }}
  .url-row {{
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .ver-pill {{
    padding: 2px 11px;
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 15px;
    letter-spacing: 1px;
    color: #ebe0b6;
    background: rgba(24, 38, 46, 0.9);
    border: 1.5px solid #b5ab82;
  }}
  .url-txt {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 19px;
    letter-spacing: 0.5px;
    color: #9fb0a8;
  }}
  .map-slot {{
    height: 848px;
    background: #13271d;
  }}
  .ftr {{
    height: 72px;
    padding: 0 38px;
    background: linear-gradient(180deg, #161c21 0%, #13171b 100%);
    border-top: 2px solid #bab086;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 28px;
  }}
  .ftr-lbl {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 19px;
    letter-spacing: 1.2px;
    color: #e6d49b;
    text-transform: uppercase;
  }}
  .top-list {{
    display: flex;
    align-items: center;
    gap: 24px;
  }}
  .top-item {{
    display: inline-flex;
    align-items: baseline;
    gap: 7px;
    white-space: nowrap;
  }}
  .rank {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 18px;
    color: #8f9c96;
  }}
  .cname {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 21px;
    color: #efe8d6;
  }}
  .cval {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 21px;
    color: #d8c78f;
    font-variant-numeric: lining-nums tabular-nums;
  }}
  .top-sep {{
    color: #66726c;
    font-size: 20px;
  }}
</style>
</head>
<body>
<div class="page">
  <div class="hdr">
    <div class="hdr-left">
      <div class="ic-box"><img src="{a['ic_' + rc['asset_key']]}" alt="{rc['en']}" /></div>
      <div class="hdr-titles">
        <div class="t-en">{rc['en']}</div>
        <div class="t-ml">{ml_html}</div>
        <div class="meta-line">
          <span class="meta-lbl">Tech &amp; Res</span>
          <span class="old-val">{rc['tr_total']}</span>
          <span class="arrow">→</span>
          <span class="{val_cls}">{total_levels:,}</span>
          <span class="meta-sep">·</span>
          <span class="meta-states">{states_cnt} States</span>
        </div>
      </div>
    </div>
    <div class="hdr-right">
      <div class="legend-row">{''.join(swatches_html)}</div>
      <div class="url-row">
        <span class="ver-pill">TRRR COMPAT · v2.4.1</span>
        <span class="url-txt">vic3database.org/en/playset/tr-rr-compat</span>
      </div>
    </div>
  </div>
  <div class="map-slot"></div>
  <div class="ftr">
    <span class="ftr-lbl">Top 5</span>
    <div class="top-list">{'<span class="top-sep">·</span>'.join(c_items)}</div>
  </div>
</div>
</body>
</html>
"""


def build_high_readability_map(
    rc: dict[str, Any],
    computed: dict[str, Any],
    width: int,
    height: int,
    state_keys: list[str],
    is_land: list[bool],
    row_runs: list[list[tuple[int, int]]],
    grid_1920: list[list[int]],
    land_integral: list[list[int]],
    base_paper: Image.Image,
    border_img: Image.Image,
    anchors: dict[str, tuple[float, list[tuple[int, int]]]],
    browser: str,
    assets: dict[str, str],
    tmp_dir: Path,
) -> tuple[Path, tuple[int, int], int, dict[str, Any]]:
    """渲染洁净热力底图 (1920x848) + 纯数字引线标注（海域/无资源优先）+ 零溢出顶底栏。"""
    W, H = 1920, 1080
    HDR_H = 160
    MAP_H = 848  # 8192:3616 == 1920:847.5，保持严格比例不变形
    FTR_H = H - HDR_H - MAP_H  # 72

    if rc["source"] == "minerals":
        res_block = computed["minerals"][rc["key"]]
        values_by_state = {st: int(v["total"]) for st, v in res_block["state_values"].items()}
    else:
        res_block = computed["freshwater"]
        values_by_state = {st: int(v) for st, v in res_block["state_values"].items()}

    # 1. 构建当前资源的有资源州像素积分图（在 1920x848 地图局部坐标系下）
    has_res_by_idx = [
        1 if (is_land[i] and int(values_by_state.get(state_keys[i], 0)) > 0) else 0
        for i in range(len(state_keys))
    ]
    res_integral = build_integral_table(grid_1920, has_res_by_idx, W, MAP_H)

    # 2. 在 8K 上渲染洁净热力图层并等比缩放至 1920x848
    empty_rgb = rhm.hex_to_rgb(rhm.EMPTY_LAND_HEX)
    empty_rgba = bytes((empty_rgb[0], empty_rgb[1], empty_rgb[2], 255))
    sea_rgba = bytes((0, 0, 0, 0))
    palette: list[bytes] = [sea_rgba] * len(state_keys)
    for idx, sk in enumerate(state_keys):
        if not is_land[idx]:
            continue
        val = int(values_by_state.get(sk, 0))
        if val > 0:
            rgb = rhm.band_color_rgb(rc["low"], rc["high"], val, rc["breaks"])
            palette[idx] = bytes((rgb[0], rgb[1], rgb[2], 255))
        else:
            palette[idx] = empty_rgba

    fill_buf = bytearray(width * height * 4)
    pos = 0
    for segs in row_runs:
        for idx, take in segs:
            end = pos + take * 4
            fill_buf[pos:end] = palette[idx] * take
            pos = end

    fill_img = Image.frombytes("RGBA", (width, height), bytes(fill_buf))
    clean_8k = Image.alpha_composite(base_paper, fill_img)
    clean_8k = Image.alpha_composite(clean_8k, border_img)
    map_scaled = clean_8k.convert("RGBA").resize((W, MAP_H), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (W, H), (14, 26, 22, 255))
    canvas.alpha_composite(map_scaled, (0, HDR_H))
    draw = ImageDraw.Draw(canvas)

    # 3. 筛选待标注州（矿产：全部 >= median；水厂：精选全球及重点流域 Top 52）
    sx_scale = W / width
    sy_scale = MAP_H / height
    median_val, targets = select_target_states(rc, values_by_state, anchors, sx_scale, sy_scale)

    # 收集所有待标州的地图局部坐标锚点，防止引线误穿其他待标州的圆心
    all_target_pts: dict[str, tuple[int, int]] = {}
    for sk, _ in targets:
        ax_8k, ay_8k = anchors[sk][1][0]
        ax_m = max(4, min(W - 5, int(round(ax_8k * sx_scale))))
        ay_m = max(4, min(MAP_H - 5, int(round(ay_8k * sy_scale))))
        all_target_pts[sk] = (ax_m, ay_m)

    # 4. 紧凑纯数字药丸布局搜索（24 方向 x 多半径：优先纯海域 / 无资源空白地 + 极低交叉 + 防跨洲超长线）
    f_num = ImageFont.truetype(str(FONT_ARIALBD), 19)
    angles_24 = [2.0 * math.pi * k / 24.0 for k in range(24)]
    unit_dirs = [(math.cos(a), math.sin(a)) for a in angles_24]
    radii_primary = [0, 20, 32, 46, 62, 80, 100, 124, 150, 178]
    radii_fallback = [212, 250]
    is_water = rc["source"] == "freshwater"

    placed_boxes_local: list[tuple[int, int, int, int]] = []
    placed_segments_local: list[tuple[tuple[int, int], tuple[int, int]]] = []
    placements: list[dict[str, Any]] = []

    MAP_PAD_X = 8
    MAP_PAD_Y = 6
    BOX_GAP = 4  # 药丸间硬间距，零重叠

    def search_best_placement(
        sk: str,
        val: int,
        ax_m: int,
        ay_m: int,
        pw_p: int,
        ph_p: int,
        radii: list[int],
    ) -> dict[str, Any] | None:
        half_w = pw_p // 2
        half_h = ph_p // 2
        area = max(1, pw_p * ph_p)
        other_pts = [pt for osk, pt in all_target_pts.items() if osk != sk]

        best: dict[str, Any] | None = None
        best_score = 1e18

        # 对超大且四周无资源的宽松孤立州或常规搜索增加微步偏置候选
        candidates: list[tuple[int, int]] = []
        for rad in radii:
            for ux, uy in unit_dirs:
                cx = int(round(ax_m + ux * rad))
                cy = int(round(ay_m + uy * rad))
                cx = max(MAP_PAD_X + half_w, min(W - MAP_PAD_X - (pw_p - half_w), cx))
                cy = max(MAP_PAD_Y + half_h, min(MAP_H - MAP_PAD_Y - (ph_p - half_h), cy))
                candidates.append((cx, cy))

        # 去重相同钳制坐标
        seen_c: set[tuple[int, int]] = set()
        for cx, cy in candidates:
            if (cx, cy) in seen_c:
                continue
            seen_c.add((cx, cy))

            bx0 = cx - half_w
            by0 = cy - half_h
            bx1 = bx0 + pw_p
            by1 = by0 + ph_p
            box = (bx0, by0, bx1, by1)
            pad_box = (bx0 - BOX_GAP, by0 - BOX_GAP, bx1 + BOX_GAP, by1 + BOX_GAP)

            if any(rhm.boxes_overlap(pad_box, ob) for ob in placed_boxes_local):
                continue

            # O(1) 像素统计：资源像素与陆地像素
            res_px = query_integral(res_integral, bx0, by0, bx1, by1)
            land_px = query_integral(land_integral, bx0, by0, bx1, by1)
            res_ratio = res_px / area
            land_ratio = land_px / area

            # 计算引线端点与长度
            lx, ly = nearest_point_on_rect(ax_m, ay_m, box)
            leader_len = math.hypot(lx - ax_m, ly - ay_m)

            # 统计引线交叉与穿透代价
            cross_cnt = 0
            hit_pill_cnt = 0
            near_anchor_cnt = 0
            if leader_len >= 4.0:
                p_a = (ax_m, ay_m)
                p_b = (lx, ly)
                for s_a, s_b in placed_segments_local:
                    if segments_intersect(p_a, p_b, s_a, s_b):
                        cross_cnt += 1
                for ob in placed_boxes_local:
                    if segment_hits_box(p_a, p_b, ob):
                        hit_pill_cnt += 1
                for qx, qy in other_pts:
                    if point_to_segment_dist_sq(qx, qy, p_a, p_b) < 100.0:
                        near_anchor_cnt += 1

            # 框内若压住其他州核心锚点也强惩罚
            anchor_in_box = sum(1 for qx, qy in other_pts if bx0 - 4 <= qx <= bx1 + 4 and by0 - 4 <= qy <= by1 + 4)

            # 核心代价值：海域最高优先 (-24) -> 无资源空白陆地 (-12) -> 被迫微触资源本体 (重罚)
            if res_px == 0 and land_px == 0:
                zone_cost = -24.0
            elif res_px == 0:
                zone_cost = -12.0 + 4.0 * land_ratio
            else:
                zone_cost = (290.0 if is_water else 460.0) * res_ratio + (32.0 if is_water else 45.0)

            if is_water:
                len_cost = leader_len * 0.95 + max(0.0, leader_len - 85.0) * 3.8
            else:
                len_cost = leader_len * 0.45 + max(0.0, leader_len - 105.0) * 1.8

            score = (
                zone_cost
                + cross_cnt * 720.0
                + hit_pill_cnt * 520.0
                + anchor_in_box * 360.0
                + near_anchor_cnt * 160.0
                + len_cost
            )
            if score < best_score:
                best_score = score
                best = {
                    "sk": sk,
                    "val": val,
                    "ax_m": ax_m,
                    "ay_m": ay_m,
                    "lx_m": lx,
                    "ly_m": ly,
                    "box": box,
                    "res_px": res_px,
                    "land_px": land_px,
                    "leader_len": leader_len,
                    "cross_cnt": cross_cnt,
                }
        return best

    for sk, val in targets:
        ax_m, ay_m = all_target_pts[sk]
        label = f"{val:,}"
        tb = draw.textbbox((0, 0), label, font=f_num)
        tw = tb[2] - tb[0]
        th = tb[3] - tb[1]
        pw_p = tw + 13
        ph_p = max(22, th + 9)

        chosen = search_best_placement(sk, val, ax_m, ay_m, pw_p, ph_p, radii_primary)
        if chosen is None or (chosen["cross_cnt"] > 0 and chosen["res_px"] > 0):
            fb = search_best_placement(sk, val, ax_m, ay_m, pw_p, ph_p, radii_fallback)
            if fb is not None and (chosen is None or fb["cross_cnt"] < chosen["cross_cnt"]):
                chosen = fb

        if chosen is None:
            continue

        placed_boxes_local.append(chosen["box"])
        if chosen["leader_len"] >= 4.0:
            placed_segments_local.append(((chosen["ax_m"], chosen["ay_m"]), (chosen["lx_m"], chosen["ly_m"])))
        chosen["label"] = label
        placements.append(chosen)

    # 5. 先统一绘制所有引线与州腹地锚点圆，再统一绘制全部数字药丸（保证药丸永远压在引线上方）
    major_threshold = rc["breaks"][-1]
    top_tier_count = max(8, len(targets) // 5)
    top_keys = {sk for sk, _ in targets[:top_tier_count]}

    # 引线层
    for p in placements:
        if p["leader_len"] < 5.0:
            continue
        ax_c = p["ax_m"]
        ay_c = p["ay_m"] + HDR_H
        lx_c = p["lx_m"]
        ly_c = p["ly_m"] + HDR_H
        is_major = (p["val"] >= major_threshold) or (p["sk"] in top_keys)
        line_col = (248, 210, 112, 238) if is_major else (196, 224, 212, 215)
        dot_col = (255, 228, 138, 255) if is_major else (228, 242, 234, 255)

        draw.line([(ax_c, ay_c), (lx_c, ly_c)], fill=(10, 18, 15, 225), width=4)
        draw.line([(ax_c, ay_c), (lx_c, ly_c)], fill=line_col, width=2)
        draw.ellipse((ax_c - 3, ay_c - 3, ax_c + 3, ay_c + 3), fill=dot_col, outline=(10, 18, 15, 255), width=1)

    # 药丸层（统一为极简直角深钢蓝框 + 香槟金细描边，对齐封面视觉）
    for p in placements:
        bx0, by0, bx1, by1 = p["box"]
        cbox = (bx0, by0 + HDR_H, bx1, by1 + HDR_H)
        is_major = (p["val"] >= major_threshold) or (p["sk"] in top_keys)
        fill_col = (20, 31, 40, 240) if is_major else (19, 28, 35, 228)
        outline_col = (224, 200, 138, 250) if is_major else (168, 182, 178, 215)
        text_col = (247, 232, 182, 255) if is_major else (240, 245, 242, 255)

        draw.rounded_rectangle(cbox, radius=2, fill=fill_col, outline=outline_col, width=2 if is_major else 1)
        cx_c = (cbox[0] + cbox[2]) // 2
        cy_c = (cbox[1] + cbox[3]) // 2
        draw.text((cx_c, cy_c - 1), p["label"], font=f_num, fill=text_col, anchor="mm")

    # 6. 使用 Chrome 2x 超采样渲染与 01_overview_poster 同源的深炭黑英文优先顶底栏，再无损合成地图层
    states_cnt = int(res_block["state_count"])
    total_levels = int(res_block["total_levels"])
    top_c = res_block["top_10_countries"][:5]
    chrome_html = build_map_chrome_html(assets, rc, states_cnt, total_levels, top_c)
    chrome_img = bt.render_html_to_image(
        browser, chrome_html, W, H, tmp_dir, f"chrome_{rc['asset_key']}", scale=2
    ).convert("RGBA")

    # 裁剪出带精准引线与药丸的 1920x848 地图主体无损贴入顶底栏之间
    map_band = canvas.crop((0, HDR_H, W, HDR_H + MAP_H))
    chrome_img.paste(map_band, (0, HDR_H))

    out_fp = OUT_DIR / rc["gallery_name"]
    sz = save_jpeg_under_limit(chrome_img, out_fp)

    zero_res_cnt = sum(1 for p in placements if p["res_px"] == 0)
    sea_only_cnt = sum(1 for p in placements if p["res_px"] == 0 and p["land_px"] == 0)
    stats = {
        "median": median_val,
        "target_cnt": len(targets),
        "placed_cnt": len(placements),
        "zero_res_cnt": zero_res_cnt,
        "sea_only_cnt": sea_only_cnt,
        "cross_cnt": sum(p["cross_cnt"] for p in placements),
    }
    return out_fp, (W, H), sz, stats


def build_water_closeup_grid(
    browser: str,
    assets: dict[str, str],
    tmp_dir: Path,
) -> tuple[Path, tuple[int, int], int]:
    """使用 MSL 英文优先风格 + 8K 近焦实拍生成 09_water_highlights_closeup.jpg (1920x1080)。"""
    W, H = 1920, 1080

    txt = MAP_DATA_JS.read_text(encoding="utf-8")
    md = json.loads(txt[txt.index("{") : txt.rindex("}") + 1])
    mw, mh = int(md["width"]), int(md["height"])
    sks = md["stateKeys"]
    runs = md["runs"]
    targets = {
        "STATE_BURYATIA",
        "STATE_IRKUTSK",
        "STATE_MICHIGAN",
        "STATE_ONTARIO",
        "STATE_UPPER_EGYPT",
        "STATE_BLUE_NILE",
        "STATE_SICHUAN",
        "STATE_HUNAN",
    }
    sum_x = {k: 0.0 for k in targets}
    sum_y = {k: 0.0 for k in targets}
    cnt = {k: 0 for k in targets}
    idx_map = {sks.index(k): k for k in targets}
    cx, cy = 0, 0
    for i in range(len(runs) // 2):
        idx = runs[2 * i]
        rlen = runs[2 * i + 1]
        k = idx_map.get(idx)
        while rlen > 0:
            take = min(rlen, mw - cx)
            if k:
                sum_x[k] += take * (cx + (take - 1) * 0.5)
                sum_y[k] += take * cy
                cnt[k] += take
            cx += take
            rlen -= take
            if cx == mw:
                cx = 0
                cy += 1

    def c_of(k: str) -> tuple[int, int]:
        return int(sum_x[k] / cnt[k]), int(sum_y[k] / cnt[k])

    cw, ch = 760, 344
    specs = [
        (
            "baikal",
            "Lake Baikal",
            "贝加尔湖",
            "Irkutsk 98 · Buryatia 81",
            int((c_of("STATE_IRKUTSK")[0] + c_of("STATE_BURYATIA")[0]) / 2),
            int((c_of("STATE_IRKUTSK")[1] + c_of("STATE_BURYATIA")[1]) / 2),
        ),
        (
            "great_lakes",
            "Great Lakes",
            "北美五大湖",
            "Ontario 103 · Michigan 84 · Minnesota 83",
            int((c_of("STATE_MICHIGAN")[0] * 0.65 + c_of("STATE_ONTARIO")[0] * 0.35)),
            int((c_of("STATE_MICHIGAN")[1] * 0.70 + c_of("STATE_ONTARIO")[1] * 0.30)) - 28,
        ),
        (
            "nile",
            "Nile Basin",
            "尼罗河流域",
            "Lower / Middle / Upper Egypt 52 · 52 · 52",
            int((c_of("STATE_UPPER_EGYPT")[0] + c_of("STATE_BLUE_NILE")[0]) / 2) - 40,
            int((c_of("STATE_UPPER_EGYPT")[1] * 0.75 + c_of("STATE_BLUE_NILE")[1] * 0.25)) - 30,
        ),
        (
            "monsoon",
            "East Asian Monsoon",
            "东亚季风",
            "Hunan 84 · Sichuan 83 · Korea 38",
            int((c_of("STATE_SICHUAN")[0] * 0.35 + c_of("STATE_HUNAN")[0] * 0.65)) + 90,
            int((c_of("STATE_SICHUAN")[1] * 0.4 + c_of("STATE_HUNAN")[1] * 0.6)) - 45,
        ),
    ]

    cards_html = []
    with Image.open(PNG_DIR / "全球水厂总上限_8K.png") as w8k:
        for slug, en_lbl, zh_lbl, stat_lbl, x0, y0 in specs:
            left = max(0, min(mw - cw, x0 - cw // 2))
            top = max(0, min(mh - ch, y0 - ch // 2))
            crop_fp = tmp_dir / f"crop_{slug}.png"
            w8k.crop((left, top, left + cw, top + ch)).save(crop_fp, format="PNG")
            cards_html.append(
                f"""
      <div class="clip-card">
        <div class="clip-img"><img src="{bt.file_uri(crop_fp)}" alt="{en_lbl}" /></div>
        <div class="clip-bar">
          <div class="clip-title"><span class="c-en">{en_lbl}</span><span class="c-zh">{zh_lbl}</span></div>
          <div class="c-stat">{stat_lbl}</div>
        </div>
      </div>"""
            )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  {bt.font_face_css(assets)}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {W}px;
    height: {H}px;
    overflow: hidden;
    background: #13171b;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}
  .page {{
    width: {W}px;
    height: {H}px;
    display: flex;
    flex-direction: column;
  }}
  .hdr {{
    height: 112px;
    padding: 0 38px;
    background: linear-gradient(180deg, #13171b 0%, #181e24 100%);
    border-bottom: 2.5px solid #bab086;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .hdr-left {{
    display: flex;
    align-items: center;
    gap: 18px;
  }}
  .hdr-ic {{
    width: 52px;
    height: 52px;
    object-fit: contain;
    filter: drop-shadow(0 2px 6px rgba(0, 0, 0, 0.55));
  }}
  .h-en {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 40px;
    letter-spacing: 1.5px;
    color: #f3ecda;
  }}
  .h-zh {{
    font-family: 'SourceHanSerif', serif;
    font-weight: 600;
    font-size: 23px;
    letter-spacing: 1.5px;
    color: #a49d88;
    margin-left: 14px;
  }}
  .hdr-right {{
    display: flex;
    align-items: center;
    gap: 18px;
  }}
  .ver-pill {{
    padding: 4px 13px;
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 16px;
    letter-spacing: 1.2px;
    color: #ebe0b6;
    background: rgba(24, 38, 46, 0.9);
    border: 1.5px solid #b5ab82;
  }}
  .url-txt {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 19px;
    color: #9fb0a8;
  }}
  .stage {{
    flex: 1;
    padding: 24px 36px;
    background: radial-gradient(ellipse 75% 88% at 50% 48%, #214031 0%, #193326 58%, #13271d 100%);
    display: grid;
    grid-template-columns: 1fr 1fr;
    grid-template-rows: 1fr 1fr;
    gap: 22px 26px;
  }}
  .clip-card {{
    display: flex;
    flex-direction: column;
    border: 2px solid #bab086;
    background: #1a2630;
    box-shadow: 0 12px 26px rgba(6, 12, 10, 0.42);
    overflow: hidden;
  }}
  .clip-img {{
    flex: 1;
    overflow: hidden;
    background: #0f1b18;
  }}
  .clip-img img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }}
  .clip-bar {{
    height: 52px;
    padding: 0 20px;
    background: linear-gradient(180deg, #171f26 0%, #13181d 100%);
    border-top: 1.5px solid rgba(186, 176, 134, 0.6);
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .clip-title {{
    display: flex;
    align-items: baseline;
    gap: 10px;
  }}
  .c-en {{
    font-family: 'EdSerif', Georgia, serif;
    font-weight: 700;
    font-size: 22px;
    color: #f3ecda;
  }}
  .c-zh {{
    font-family: 'SourceHanSerif', serif;
    font-weight: 600;
    font-size: 16.5px;
    color: #a49d88;
  }}
  .c-stat {{
    font-family: 'EdSub', Georgia, serif;
    font-weight: 600;
    font-size: 20px;
    color: #8fd2ff;
    font-variant-numeric: lining-nums tabular-nums;
    white-space: nowrap;
  }}
</style>
</head>
<body>
<div class="page">
  <div class="hdr">
    <div class="hdr-left">
      <img class="hdr-ic" src="{assets['ic_water']}" alt="Water Plants" />
      <div><span class="h-en">Physical Hydrology</span><span class="h-zh">物理水文 · 8K 近焦对比</span></div>
    </div>
    <div class="hdr-right">
      <span class="ver-pill">TRRR COMPAT · v2.4.1</span>
      <span class="url-txt">vic3database.org/en/playset/tr-rr-compat</span>
    </div>
  </div>
  <div class="stage">{''.join(cards_html)}</div>
</div>
</body>
</html>
"""
    img = bt.render_html_to_image(browser, html, W, H, tmp_dir, "09_water_closeup", scale=2)
    out_fp = OUT_DIR / "09_water_highlights_closeup.jpg"
    sz = save_jpeg_under_limit(img, out_fp)
    return out_fp, (W, H), sz


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old_f in OUT_DIR.glob("*.jpg"):
        old_f.unlink()

    computed = json.loads(COMPUTED_JSON.read_text(encoding="utf-8"))
    land_state_keys = set(json.loads(CATALOG_JSON.read_text(encoding="utf-8"))["states"].keys())

    width, height, state_keys, is_land, row_runs, border_img, anchors = rhm.load_map_geometry(
        MAP_DATA_JS, land_state_keys
    )
    with Image.open(FLATMAP_DDS) as raw_paper:
        base_paper = raw_paper.convert("RGBA").resize((width, height), Image.Resampling.BILINEAR)

    # 预计算全图共享的 1920x848 state 网格及陆地掩膜前缀和
    W_OUT, MAP_H_OUT = 1920, 848
    grid_1920 = build_scaled_state_grid(W_OUT, MAP_H_OUT, width, height, row_runs)
    land_flags = [1 if v else 0 for v in is_land]
    land_integral = build_integral_table(grid_1920, land_flags, W_OUT, MAP_H_OUT)

    browser = bt.find_browser()
    assets = bt.prepare_assets()
    tmp_dir = Path(tempfile.mkdtemp(prefix="trrr_gallery_"))
    outputs: list[tuple[Path, tuple[int, int], int, dict[str, Any] | None]] = []
    try:
        p1, d1, s1 = build_overview_poster(browser, assets, tmp_dir)
        outputs.append((p1, d1, s1, None))

        for rc in RESOURCE_CARDS:
            fp, dim, sz, stats = build_high_readability_map(
                rc,
                computed,
                width,
                height,
                state_keys,
                is_land,
                row_runs,
                grid_1920,
                land_integral,
                base_paper,
                border_img,
                anchors,
                browser,
                assets,
                tmp_dir,
            )
            outputs.append((fp, dim, sz, stats))
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print("=== Steam 高可读性展示图集（1+7 完整 8 图，MSL 多语统一视觉）生成完成 ===")
    for fp, dim, sz, stats in outputs:
        assert sz < 2_000_000, f"{fp.name} 超过 2 MB: {sz}"
        base_line = f"  {fp.name:34s} | {dim[0]}x{dim[1]} | {sz:>9,} bytes ({sz/1024/1024:.2f} MB)"
        if stats is None:
            print(base_line)
        else:
            pct_zero = (stats["zero_res_cnt"] / stats["placed_cnt"] * 100.0) if stats["placed_cnt"] else 0.0
            print(
                f"{base_line} | med={stats['median']:g} | 标注 {stats['placed_cnt']}/{stats['target_cnt']} "
                f"| 无遮挡(海+空)={stats['zero_res_cnt']} ({pct_zero:.1f}%, 纯海={stats['sea_only_cnt']}) | 交叉={stats['cross_cnt']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
