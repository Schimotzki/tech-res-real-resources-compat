#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
《Tech & Res × 真实资源储量&耕地》8K (8192×3616) 高清全球资源分布图渲染脚本（v2.2.1 精准定位版）。

核心升级（修复单行最长段定位造成的上下贴边、弯月州跑偏与跨世界边缘偏移）：
1. 兼容跨左右世界边缘州（如科雷马、斐济、东密克罗尼西亚）的周期展开质心计算；
2. 对全图 676 个陆地州执行双尺度两趟 2D Chamfer 距离变换（Pole of Inaccessibility），
   以横向 1.0 / 纵向 1.45 / 对角 1.75 的矩形感知代价找出真正居于州“腹地中心”的主锚点与候选锚点；
3. 按数值降序绘制千分位数字标签，极小/狭长州自动切用 14px 字号 + 高净空候选点碰撞避让
   与极克制 1px 柔和描边，保证清晰可读、不贴界、不落海、不严重叠字。
"""

from __future__ import annotations

import json
import sys
import time
import zipfile
from array import array
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# 输入/输出路径配置（自动发现，输入源全部只读）
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from _paths import (  # noqa: E402
    PROJECT_ROOT,
    resolve_game_dir,
    resolve_preview_site_dir,
    resolve_system_font,
)

COMPAT_ROOT = PROJECT_ROOT
PREVIEW_SITE_DIR = resolve_preview_site_dir()
COMPUTED_JSON = COMPAT_ROOT / "analysis" / "computed_resources.json"
CATALOG_JSON = COMPAT_ROOT / "analysis" / "states_catalog.json"
MAP_DATA_JS = PREVIEW_SITE_DIR / "map-data.js"
_CACHED_FLATMAP_PNG = (
    PREVIEW_SITE_DIR.parents[1] / "game" / "gfx" / "map" / "textures" / "flatmap.png"
    if len(PREVIEW_SITE_DIR.parents) >= 2
    else None
)
FLATMAP_PNG = (
    _CACHED_FLATMAP_PNG
    if (_CACHED_FLATMAP_PNG is not None and _CACHED_FLATMAP_PNG.is_file())
    else (resolve_game_dir() / "gfx" / "map" / "textures" / "flatmap.dds")
)
FONT_PATH = resolve_system_font(["arialbd.ttf", "msyhbd.ttc", "DejaVuSans-Bold.ttf"])

OUT_PNG_DIR = COMPAT_ROOT / "datasets" / "PNG文件"
OUT_ZIP_PATH = COMPAT_ROOT / "datasets" / "PNG文件.zip"

EMPTY_LAND_HEX = "#e9edeb"

RESOURCE_SPECS: list[dict[str, Any]] = [
    {
        "key": "building_bauxite_mine",
        "filename": "全球铝土矿总储量_8K.png",
        "title_zh": "铝土矿",
        "low": "#ecd3c5",
        "high": "#b85c38",
        "breaks": [40, 120, 350, 800],
        "source": "minerals",
    },
    {
        "key": "building_uranium_mine",
        "filename": "全球铀矿总储量_8K.png",
        "title_zh": "铀矿",
        "low": "#cde8c8",
        "high": "#3d8b40",
        "breaks": [20, 60, 130, 240],
        "source": "minerals",
    },
    {
        "key": "building_rare_earths_mine",
        "filename": "全球稀土矿总储量_8K.png",
        "title_zh": "稀土矿",
        "low": "#dad0ea",
        "high": "#6d4c9f",
        "breaks": [40, 150, 450, 1100],
        "source": "minerals",
    },
    {
        "key": "building_natural_gas_rig",
        "filename": "全球天然气井总储量_8K.png",
        "title_zh": "天然气井",
        "low": "#c6e4e8",
        "high": "#2b7a8c",
        "breaks": [40, 150, 450, 1100],
        "source": "minerals",
    },
    {
        "key": "building_commonores_mine",
        "filename": "全球普通矿石矿总储量_8K.png",
        "title_zh": "普通矿石矿",
        "low": "#cddbe0",
        "high": "#4b6b7a",
        "breaks": [40, 120, 300, 650],
        "source": "minerals",
    },
    {
        "key": "building_advancedores_mine",
        "filename": "全球高级矿石矿总储量_8K.png",
        "title_zh": "高级矿石矿",
        "low": "#e8d6c3",
        "high": "#9a6434",
        "breaks": [50, 180, 500, 1200],
        "source": "minerals",
    },
    {
        "key": "building_water_plant",
        "filename": "全球水厂总上限_8K.png",
        "title_zh": "水厂",
        "low": "#c7e4f5",
        "high": "#2c7fb8",
        "breaks": [20, 50, 100, 160],
        "source": "freshwater",
    },
]


# ---------------------------------------------------------------------------
# 色彩与 WCAG 对比度工具（与 app/map.js 一致）
# ---------------------------------------------------------------------------
def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def interpolate_rgb(low_hex: str, high_hex: str, t: float) -> tuple[int, int, int]:
    r1, g1, b1 = hex_to_rgb(low_hex)
    r2, g2, b2 = hex_to_rgb(high_hex)
    return (
        int(round(r1 + (r2 - r1) * t)),
        int(round(g1 + (g2 - g1) * t)),
        int(round(b1 + (b2 - b1) * t)),
    )


def band_color_rgb(low_hex: str, high_hex: str, value: int, breaks: list[int]) -> tuple[int, int, int]:
    band_idx = len(breaks)
    for idx, limit in enumerate(breaks):
        if value <= limit:
            band_idx = idx
            break
    band_count = len(breaks) + 1
    t = band_idx / (band_count - 1) if band_count > 1 else 1.0
    return interpolate_rgb(low_hex, high_hex, t)


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def chan(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def label_color_for_fill(fill_rgb: tuple[int, int, int]) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """返回 (文字主色, 极窄州克制柔和描边色)。"""
    bg = relative_luminance(fill_rgb)
    dark = relative_luminance((24, 48, 44))  # #18302c
    if ((bg + 0.05) / (dark + 0.05)) >= (1.05 / (bg + 0.05)):
        return (24, 48, 44), (242, 246, 244)
    return (255, 255, 255), (28, 42, 39)


# ---------------------------------------------------------------------------
# 双尺度 2D Chamfer 距离变换定位（Pole of Inaccessibility）
# ---------------------------------------------------------------------------
def compute_state_pole_candidates(
    idx: int,
    row_grid: list[array],
    width: int,
    height: int,
    raw_min_x: int,
    raw_max_x: int,
    min_y: int,
    max_y: int,
    sum_x: float,
    sum_y: float,
    left_count: int,
    area_count: int,
) -> tuple[float, list[tuple[int, int]]]:
    """
    计算单个州在 2D 距离变换下的核心视觉锚点及候选锚点列表。
    返回 (max_clearance_px, [(x, y), ...])。
    """
    half_w = width // 2
    wraps = (raw_max_x - raw_min_x) > half_w

    if wraps:
        # 跨世界边缘（如西边一半在 x=[width-k, width-1]，东边一半在 x=[0, m]）
        cx = ((sum_x + left_count * width) / area_count) % width
        cy = sum_y / area_count
        # 在展开坐标系中重建精确紧凑包围盒
        u_min_x = width * 2
        u_max_x = -1
        for y in range(min_y, max_y + 1):
            row = row_grid[y]
            for x in range(raw_min_x, raw_max_x + 1):
                if row[x] == idx:
                    ux = x + width if x < half_w else x
                    if ux < u_min_x:
                        u_min_x = ux
                    if ux > u_max_x:
                        u_max_x = ux
        box_min_x = u_min_x
        box_max_x = u_max_x
        cx_u = cx + width if cx < half_w else cx
    else:
        cx = sum_x / area_count
        cy = sum_y / area_count
        box_min_x = raw_min_x
        box_max_x = raw_max_x
        cx_u = cx

    bbox_w = box_max_x - box_min_x + 1
    bbox_h = max_y - min_y + 1
    step = 1 if (bbox_w * bbox_h <= 80_000) else 4

    gw = (bbox_w + step - 1) // step + 2  # +2 留出四周 1 格 0 边界缓冲
    gh = (bbox_h + step - 1) // step + 2
    dt = [0.0] * (gw * gh)

    # 填充掩码并设置极大初值
    INF = 1e6
    for gy in range(1, gh - 1):
        sy = min(max_y, min_y + (gy - 1) * step)
        row = row_grid[sy]
        base = gy * gw
        for gx in range(1, gw - 1):
            ux = min(box_max_x, box_min_x + (gx - 1) * step)
            sx = ux % width
            if row[sx] == idx:
                dt[base + gx] = INF

    W_H = 1.0
    W_V = 1.45
    W_D = 1.75

    # 第一趟：从上到下、从左到右
    for gy in range(1, gh - 1):
        base = gy * gw
        up = (gy - 1) * gw
        for gx in range(1, gw - 1):
            p = base + gx
            val = dt[p]
            if val == 0.0:
                continue
            d1 = dt[p - 1] + W_H
            d2 = dt[up + gx] + W_V
            d3 = dt[up + gx - 1] + W_D
            d4 = dt[up + gx + 1] + W_D
            m = min(val, d1, d2, d3, d4)
            dt[p] = m

    # 第二趟：从下到上、从右到左，同时记录最大值
    max_dt = 0.0
    for gy in range(gh - 2, 0, -1):
        base = gy * gw
        down = (gy + 1) * gw
        for gx in range(gw - 2, 0, -1):
            p = base + gx
            val = dt[p]
            if val == 0.0:
                continue
            d1 = dt[p + 1] + W_H
            d2 = dt[down + gx] + W_V
            d3 = dt[down + gx + 1] + W_D
            d4 = dt[down + gx - 1] + W_D
            m = min(val, d1, d2, d3, d4)
            dt[p] = m
            if m > max_dt:
                max_dt = m

    max_clearance_px = max_dt * step
    if max_dt <= 0.0:
        return 0.0, [(int(round(cx)) % width, int(round(cy)))]

    # 收集 >= 0.84 * max_dt 的核心内陆点，按综合分值排序（最接近中心质心 + 高净空优先）
    thresh = max_dt * 0.84
    scored_pts: list[tuple[float, int, int]] = []
    norm_span = max(float(max(bbox_w, bbox_h)), 10.0)
    for gy in range(1, gh - 1):
        sy = min(max_y, min_y + (gy - 1) * step)
        base = gy * gw
        for gx in range(1, gw - 1):
            d = dt[base + gx]
            if d < thresh:
                continue
            ux = min(box_max_x, box_min_x + (gx - 1) * step)
            # 距离质心越近分越低，dt 越大分越低（取负 bonus）
            dist_norm = (((ux - cx_u) ** 2 + (sy - cy) ** 2) ** 0.5) / norm_span
            score = dist_norm - 0.35 * (d / max_dt)
            scored_pts.append((score, ux % width, sy))

    scored_pts.sort(key=lambda t: t[0])

    # 选出主锚点 + 若干互相略有间距的备选锚点供极小州避让用
    candidates: list[tuple[int, int]] = []
    for _, px, py in scored_pts:
        if not candidates:
            candidates.append((px, py))
            continue
        if all((abs(px - ax) >= 18 or abs(py - ay) >= 10) for ax, ay in candidates):
            candidates.append((px, py))
            if len(candidates) >= 8:
                break

    if not candidates:
        candidates = [(int(round(cx)) % width, int(round(cy)))]
    return max_clearance_px, candidates


# ---------------------------------------------------------------------------
# 解析 map-data.js 并一次构建：行级 RLE、共享州界图层、各州 2D 距离变换锚点
# ---------------------------------------------------------------------------
def load_map_geometry(
    map_data_path: Path, land_state_keys: set[str]
) -> tuple[int, int, list[str], list[bool], list[list[tuple[int, int]]], Image.Image, dict[str, tuple[float, list[tuple[int, int]]]]]:
    t0 = time.perf_counter()
    txt = map_data_path.read_text(encoding="utf-8")
    md = json.loads(txt[txt.index("{") : txt.rindex("}") + 1])

    width = int(md["width"])
    height = int(md["height"])
    half_w = width // 2
    state_keys: list[str] = md["stateKeys"]
    runs: list[int] = md["runs"]
    num_states = len(state_keys)

    is_land = [sk in land_state_keys for sk in state_keys]

    row_runs: list[list[tuple[int, int]]] = [[] for _ in range(height)]
    sum_x = [0.0] * num_states
    sum_y = [0.0] * num_states
    area = [0] * num_states
    left_count = [0] * num_states
    min_x = [width] * num_states
    max_x = [-1] * num_states
    min_y = [height] * num_states
    max_y = [-1] * num_states

    cur_x = 0
    cur_y = 0
    total_pairs = len(runs) // 2
    for i in range(total_pairs):
        idx = runs[2 * i]
        rlen = runs[2 * i + 1]
        land_flag = is_land[idx]
        while rlen > 0:
            rem = width - cur_x
            take = rlen if rlen <= rem else rem
            row_runs[cur_y].append((idx, take))
            if land_flag:
                x_end = cur_x + take - 1
                area[idx] += take
                sum_x[idx] += take * (cur_x + (take - 1) * 0.5)
                sum_y[idx] += take * cur_y
                if cur_x < half_w:
                    left_take = min(take, half_w - cur_x)
                    left_count[idx] += left_take
                if cur_x < min_x[idx]:
                    min_x[idx] = cur_x
                if x_end > max_x[idx]:
                    max_x[idx] = x_end
                if cur_y < min_y[idx]:
                    min_y[idx] = cur_y
                if cur_y > max_y[idx]:
                    max_y[idx] = cur_y
            cur_x += take
            rlen -= take
            if cur_x == width:
                cur_x = 0
                cur_y += 1

    # 构建全图行索引数组 + 共享 8K 州界/海岸线图层 (RGBA)
    row_grid: list[array] = []
    border_buf = bytearray(width * height * 4)
    land_border_rgba = bytes((39, 54, 50, 145))
    coast_border_rgba = bytes((37, 70, 72, 175))

    prev_row: array[int] | None = None
    for y in range(height):
        cur_row = array("H", [0]) * width
        x = 0
        for idx, take in row_runs[y]:
            cur_row[x : x + take] = array("H", [idx]) * take
            x += take
        row_grid.append(cur_row)

        row_base = y * width * 4
        pos_x = 0
        segs = row_runs[y]
        for s_i, (idx_a, take_a) in enumerate(segs):
            end_x = pos_x + take_a - 1
            if s_i + 1 < len(segs):
                idx_b = segs[s_i + 1][0]
                if idx_a != idx_b and (is_land[idx_a] or is_land[idx_b]):
                    col = coast_border_rgba if (is_land[idx_a] != is_land[idx_b]) else land_border_rgba
                    p0 = row_base + end_x * 4
                    p1 = p0 + 4
                    border_buf[p0 : p0 + 4] = col
                    border_buf[p1 : p1 + 4] = col
            pos_x += take_a

        if prev_row is not None and cur_row != prev_row:
            prev_base = (y - 1) * width * 4
            for x in range(width):
                ia = prev_row[x]
                ib = cur_row[x]
                if ia != ib and (is_land[ia] or is_land[ib]):
                    col = coast_border_rgba if (is_land[ia] != is_land[ib]) else land_border_rgba
                    pa = prev_base + x * 4
                    pb = row_base + x * 4
                    border_buf[pa : pa + 4] = col
                    border_buf[pb : pb + 4] = col

        prev_row = cur_row

    t1 = time.perf_counter()
    # 对所有陆地州执行 2D 距离变换定位
    anchors: dict[str, tuple[float, list[tuple[int, int]]]] = {}
    for idx in range(1, num_states):
        if not is_land[idx] or area[idx] == 0:
            continue
        clearance, pts = compute_state_pole_candidates(
            idx=idx,
            row_grid=row_grid,
            width=width,
            height=height,
            raw_min_x=min_x[idx],
            raw_max_x=max_x[idx],
            min_y=min_y[idx],
            max_y=max_y[idx],
            sum_x=sum_x[idx],
            sum_y=sum_y[idx],
            left_count=left_count[idx],
            area_count=area[idx],
        )
        anchors[state_keys[idx]] = (clearance, pts)

    border_img = Image.frombytes("RGBA", (width, height), bytes(border_buf))
    dt_all = time.perf_counter() - t0
    dt_pole = time.perf_counter() - t1
    print(f"[预处理] 解析 RLE+8K边框={(t1 - t0):.2f}s，676州 2D距离变换定位={dt_pole:.2f}s，总计 {dt_all:.2f}s")
    return width, height, state_keys, is_land, row_runs, border_img, anchors


def boxes_overlap(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> bool:
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def render_single_map(
    spec: dict[str, Any],
    values_by_state: dict[str, int],
    width: int,
    height: int,
    state_keys: list[str],
    is_land: list[bool],
    row_runs: list[list[tuple[int, int]]],
    base_paper: Image.Image,
    border_img: Image.Image,
    anchors: dict[str, tuple[float, list[tuple[int, int]]]],
    font_lg: ImageFont.FreeTypeFont,
    font_sm: ImageFont.FreeTypeFont,
    out_path: Path,
) -> int:
    t0 = time.perf_counter()
    empty_rgb = hex_to_rgb(EMPTY_LAND_HEX)
    empty_rgba = bytes((empty_rgb[0], empty_rgb[1], empty_rgb[2], 255))
    sea_rgba = bytes((0, 0, 0, 0))

    palette: list[bytes] = [sea_rgba] * len(state_keys)
    rgb_by_idx: list[tuple[int, int, int]] = [empty_rgb] * len(state_keys)

    for idx, sk in enumerate(state_keys):
        if not is_land[idx]:
            palette[idx] = sea_rgba
            continue
        val = int(values_by_state.get(sk, 0))
        if val > 0:
            rgb = band_color_rgb(spec["low"], spec["high"], val, spec["breaks"])
            palette[idx] = bytes((rgb[0], rgb[1], rgb[2], 255))
            rgb_by_idx[idx] = rgb
        else:
            palette[idx] = empty_rgba
            rgb_by_idx[idx] = empty_rgb

    fill_buf = bytearray(width * height * 4)
    pos = 0
    for segs in row_runs:
        for idx, take in segs:
            end = pos + take * 4
            fill_buf[pos:end] = palette[idx] * take
            pos = end

    fill_img = Image.frombytes("RGBA", (width, height), bytes(fill_buf))
    canvas = Image.alpha_composite(base_paper, fill_img)
    canvas = Image.alpha_composite(canvas, border_img)

    rgb_img = canvas.convert("RGB")
    draw = ImageDraw.Draw(rgb_img)

    sk_to_idx = {sk: i for i, sk in enumerate(state_keys)}
    # 分桶空间索引加速碰撞检查（每格 64px）
    placed_buckets: dict[tuple[int, int], list[tuple[int, int, int, int]]] = {}
    labeled = 0

    for sk, val in sorted(values_by_state.items(), key=lambda kv: (-kv[1], kv[0])):
        if val <= 0:
            continue
        idx = sk_to_idx.get(sk)
        if idx is None or sk not in anchors:
            continue

        clearance, cand_pts = anchors[sk]
        use_small = clearance < 10.5
        font = font_sm if use_small else font_lg
        text = f"{val:,}"
        tb = draw.textbbox((0, 0), text, font=font, anchor="mm")
        half_w = (tb[2] - tb[0]) // 2 + 2
        half_h = (tb[3] - tb[1]) // 2 + 1

        chosen = cand_pts[0]
        for cx_pt, cy_pt in cand_pts:
            box = (cx_pt - half_w, cy_pt - half_h, cx_pt + half_w, cy_pt + half_h)
            bx0, by0 = box[0] >> 6, box[1] >> 6
            bx1, by1 = box[2] >> 6, box[3] >> 6
            hit = False
            for by in range(by0, by1 + 1):
                for bx in range(bx0, bx1 + 1):
                    for ob in placed_buckets.get((bx, by), ()):
                        if boxes_overlap(box, ob):
                            hit = True
                            break
                    if hit:
                        break
                if hit:
                    break
            if not hit:
                chosen = (cx_pt, cy_pt)
                break

        ax, ay = chosen
        fbox = (ax - half_w, ay - half_h, ax + half_w, ay + half_h)
        for by in range(fbox[1] >> 6, (fbox[3] >> 6) + 1):
            for bx in range(fbox[0] >> 6, (fbox[2] >> 6) + 1):
                placed_buckets.setdefault((bx, by), []).append(fbox)

        txt_col, stroke_col = label_color_for_fill(rgb_by_idx[idx])
        if clearance < 11.0:
            draw.text(
                (ax, ay),
                text,
                font=font,
                fill=txt_col,
                anchor="mm",
                stroke_width=1,
                stroke_fill=stroke_col,
            )
        else:
            draw.text((ax, ay), text, font=font, fill=txt_col, anchor="mm")
        labeled += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb_img.save(out_path, format="PNG", optimize=True)
    dt = time.perf_counter() - t0
    print(f"  [已渲染] {out_path.name} ({width}x{height}, 标注 {labeled} 州, {out_path.stat().st_size:,} bytes, {dt:.2f}s)")
    return labeled


def main() -> int:
    for p in (COMPUTED_JSON, CATALOG_JSON, MAP_DATA_JS, FLATMAP_PNG, FONT_PATH):
        if not p.exists():
            raise FileNotFoundError(f"缺少必要输入文件: {p}")

    computed = json.loads(COMPUTED_JSON.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))["states"]
    land_state_keys = set(catalog.keys())

    width, height, state_keys, is_land, row_runs, border_img, anchors = load_map_geometry(
        MAP_DATA_JS, land_state_keys
    )

    with Image.open(FLATMAP_PNG) as raw_paper:
        base_paper = raw_paper.convert("RGBA")
    if base_paper.size != (width, height):
        raise RuntimeError(f"底图尺寸与 map-data.js 不匹配: {base_paper.size} != {(width, height)}")

    font_lg = ImageFont.truetype(str(FONT_PATH), 18)
    font_sm = ImageFont.truetype(str(FONT_PATH), 14)

    OUT_PNG_DIR.mkdir(parents=True, exist_ok=True)
    for old_png in OUT_PNG_DIR.glob("*.png"):
        old_png.unlink()

    rendered_files: list[Path] = []
    for spec in RESOURCE_SPECS:
        key = spec["key"]
        if spec["source"] == "minerals":
            raw_map = computed["minerals"][key]["state_values"]
            values_by_state = {st: int(v["total"]) for st, v in raw_map.items()}
        else:
            raw_map = computed["freshwater"]["state_values"]
            values_by_state = {st: int(v) for st, v in raw_map.items()}

        out_fp = OUT_PNG_DIR / spec["filename"]
        render_single_map(
            spec,
            values_by_state,
            width,
            height,
            state_keys,
            is_land,
            row_runs,
            base_paper,
            border_img,
            anchors,
            font_lg,
            font_sm,
            out_fp,
        )
        rendered_files.append(out_fp)

    with zipfile.ZipFile(OUT_ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for png_fp in rendered_files:
            zf.write(png_fp, arcname=f"PNG文件/{png_fp.name}")

    print(f"\n共生成 {len(rendered_files)} 张 8K 高清图至: {OUT_PNG_DIR}")
    print(f"已打包压缩包: {OUT_ZIP_PATH} ({OUT_ZIP_PATH.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
