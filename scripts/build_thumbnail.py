#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成《Tech&Res - 真实资源兼容包》双原封面拼合版封面（assets/thumbnail.png）。
布局（1024×1024 超采样绘制，最终输出 768×768 PNG）：
- 左上：完整保留《Tech & Res》原封面
- 右下：完整保留《Explorable Real-World Resources》原封面
- 中心：暗墨金边圆徽章 + 超大号金属象牙金 ×
- 右上 / 左下：超大号高对比 `1.15 COMPAT PATCH` 与 `兼容补丁`
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from _paths import (  # noqa: E402
    PROJECT_ROOT,
    resolve_game_dir,
    resolve_preview_site_dir,
    resolve_real_res_dir,
    resolve_system_font,
    resolve_tech_res_dir,
)

FLATMAP_DDS = resolve_game_dir() / "gfx" / "map" / "textures" / "flatmap.dds"
MAP_DATA_JS = resolve_preview_site_dir() / "map-data.js"
CATALOG_JSON = PROJECT_ROOT / "analysis" / "states_catalog.json"
TR_THUMB = resolve_tech_res_dir() / "thumbnail.png"
RR_THUMB = resolve_real_res_dir() / "thumbnail.png"
FONT_PALAB = resolve_system_font(["palab.ttf", "DejaVuSerif-Bold.ttf"])
FONT_PALA = resolve_system_font(["pala.ttf", "DejaVuSerif.ttf"])
FONT_MSYHBD = resolve_system_font(["msyhbd.ttc", "msyh.ttc", "NotoSansCJK-Bold.ttc"])
OUT_THUMB = PROJECT_ROOT / "assets" / "thumbnail.png"


def build_world_map_background(canvas_size: int = 1024) -> Image.Image:
    """合成深墨绿复古世界地图纹理底图。"""
    md_text = MAP_DATA_JS.read_text(encoding="utf-8")
    md = json.loads(md_text[md_text.index("{") : md_text.rindex("}") + 1])
    w, h = int(md["width"]), int(md["height"])
    state_keys = md["stateKeys"]
    runs = md["runs"]

    land_keys = set(json.loads(CATALOG_JSON.read_text(encoding="utf-8"))["states"].keys())
    is_land = [sk in land_keys for sk in state_keys]

    mask_buf = bytearray(w * h)
    pos = 0
    for i in range(len(runs) // 2):
        idx = runs[2 * i]
        rlen = runs[2 * i + 1]
        if is_land[idx]:
            mask_buf[pos : pos + rlen] = b"\xff" * rlen
        pos += rlen
    land_mask_full = Image.frombytes("L", (w, h), bytes(mask_buf))

    crop_box = (int(w * 0.14), int(h * 0.08), int(w * 0.88), int(h * 0.90))
    mask_crop = land_mask_full.crop(crop_box).resize(
        (canvas_size, canvas_size), Image.Resampling.BILINEAR
    )
    edge_hi = mask_crop.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(0.8))

    with Image.open(FLATMAP_DDS) as raw_paper:
        pw, ph = raw_paper.size
        p_crop = (int(pw * 0.14), int(ph * 0.08), int(pw * 0.88), int(ph * 0.90))
        paper_crop = (
            raw_paper.convert("L")
            .crop(p_crop)
            .resize((canvas_size, canvas_size), Image.Resampling.BILINEAR)
        )
    paper_contrast = ImageEnhance.Contrast(paper_crop).enhance(1.30)

    sea_layer = Image.new("RGBA", (canvas_size, canvas_size), (17, 30, 26, 255))
    land_layer = Image.new("RGBA", (canvas_size, canvas_size), (34, 56, 47, 255))
    bg = Image.composite(land_layer, sea_layer, mask_crop)

    tex_rgba = Image.merge(
        "RGBA",
        (
            paper_contrast.point(lambda p: int(p * 0.15)),
            paper_contrast.point(lambda p: int(p * 0.22)),
            paper_contrast.point(lambda p: int(p * 0.19)),
            Image.new("L", (canvas_size, canvas_size), 90),
        ),
    )
    bg = Image.alpha_composite(bg, tex_rgba)

    coast_tint = Image.new("RGBA", (canvas_size, canvas_size), (108, 134, 118, 255))
    coast_tint.putalpha(edge_hi.point(lambda p: min(85, int(p * 0.4))))
    bg = Image.alpha_composite(bg, coast_tint)

    vignette_mask = Image.new("L", (canvas_size, canvas_size), 0)
    cx = cy = canvas_size / 2.0
    max_d = math.hypot(cx, cy)
    v_bytes = bytearray(canvas_size * canvas_size)
    for y in range(canvas_size):
        dy2 = (y - cy) ** 2
        row_off = y * canvas_size
        for x in range(canvas_size):
            r_norm = math.sqrt((x - cx) ** 2 + dy2) / max_d
            v_bytes[row_off + x] = int(max(0.0, min(160.0, (r_norm ** 1.9) * 205.0)))
    vignette_mask.frombytes(bytes(v_bytes))
    vignette_layer = Image.new("RGBA", (canvas_size, canvas_size), (7, 12, 10, 255))
    vignette_layer.putalpha(vignette_mask)
    return Image.alpha_composite(bg, vignette_layer)


def draw_victorian_frame(canvas: Image.Image) -> Image.Image:
    """绘制古典双线象牙金外框。"""
    w, h = canvas.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    gold_bright = (224, 206, 162, 235)
    gold_mid = (168, 144, 96, 200)

    draw.rectangle((0, 0, w - 1, h - 1), outline=(44, 20, 16, 255), width=22)
    draw.rectangle((22, 22, w - 23, h - 23), outline=(22, 12, 10, 190), width=4)
    draw.rectangle((28, 28, w - 29, h - 29), outline=gold_bright, width=3)
    draw.rectangle((38, 38, w - 39, h - 39), outline=gold_mid, width=2)
    return Image.alpha_composite(canvas, layer)


def paste_framed_cover(
    canvas: Image.Image,
    cover_path: Path,
    dest_xy: tuple[int, int],
    box_size: int = 524,
) -> None:
    """将源 Mod 封面按等比裁切或自适应铺满到正方形金框卡片中并带柔和投影贴上。"""
    x0, y0 = dest_xy

    # 1) 立体投影
    sh_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh_d = ImageDraw.Draw(sh_layer)
    sh_d.rectangle((x0 + 6, y0 + 10, x0 + box_size + 12, y0 + box_size + 16), fill=(4, 8, 7, 210))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(10.0))
    canvas.alpha_composite(sh_layer)

    # 2) 等比裁切铺满正方形（源图 512x512 与 870x858 几乎全正方，居中裁切仅去掉极窄 6px 边）
    with Image.open(cover_path) as raw:
        im = raw.convert("RGBA")
    iw, ih = im.size
    side = min(iw, ih)
    left = (iw - side) // 2
    top = (ih - side) // 2
    card = im.crop((left, top, left + side, top + side)).resize(
        (box_size, box_size), Image.Resampling.LANCZOS
    )
    canvas.alpha_composite(card, (x0, y0))

    # 3) 金框描边
    border_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(border_layer)
    bd.rectangle((x0, y0, x0 + box_size - 1, y0 + box_size - 1), outline=(228, 204, 148, 240), width=4)
    bd.rectangle((x0 + 5, y0 + 5, x0 + box_size - 6, y0 + box_size - 6), outline=(42, 32, 22, 160), width=1)
    canvas.alpha_composite(border_layer)


def draw_metallic_text(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    top_rgb: tuple[int, int, int] = (255, 246, 224),
    bot_rgb: tuple[int, int, int] = (218, 180, 102),
    shadow_offset: int = 6,
) -> None:
    """绘制超大号高对比垂直金属渐变标题文字。"""
    w, h = canvas.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text(pos, text, font=font, fill=255, anchor="mm")
    bbox = mask.getbbox()
    if not bbox:
        return
    x0, y0, x1, y1 = bbox

    # 厚实深阴影 + 1.5px 暗轮廓保证极佳可读性
    sh_mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(sh_mask).text(
        (pos[0] + shadow_offset // 2, pos[1] + shadow_offset),
        text,
        font=font,
        fill=245,
        anchor="mm",
        stroke_width=3,
        stroke_fill=245,
    )
    sh_mask = sh_mask.filter(ImageFilter.GaussianBlur(4.5))
    sh_layer = Image.new("RGBA", (w, h), (5, 10, 8, 255))
    sh_layer.putalpha(sh_mask)
    canvas.alpha_composite(sh_layer)

    # 细暗描边衬托边缘
    rim_mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(rim_mask).text(pos, text, font=font, fill=255, anchor="mm", stroke_width=2, stroke_fill=255)
    rim_layer = Image.new("RGBA", (w, h), (18, 26, 22, 235))
    rim_layer.putalpha(rim_mask)
    canvas.alpha_composite(rim_layer)

    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    g_pix = grad.load()
    span_y = max(1, y1 - y0)
    for y in range(y0, y1):
        t = (y - y0) / span_y
        r = int(round(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * t))
        g = int(round(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * t))
        b = int(round(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * t))
        for x in range(x0, x1):
            g_pix[x, y] = (r, g, b, 255)
    grad.putalpha(mask)
    canvas.alpha_composite(grad)


def main() -> int:
    for p in (TR_THUMB, RR_THUMB, FLATMAP_DDS, MAP_DATA_JS, CATALOG_JSON, FONT_PALAB, FONT_MSYHBD):
        if not p.exists():
            raise FileNotFoundError(f"缺少必要素材: {p}")

    S = 1024
    canvas = build_world_map_background(S)
    canvas = draw_victorian_frame(canvas)

    # 1. 双封面拼合（紧贴中心无遮挡）：左上 Tech & Res，右下 Explorable Real-World Resources
    paste_framed_cover(canvas, TR_THUMB, (42, 42), box_size=468)
    paste_framed_cover(canvas, RR_THUMB, (514, 514), box_size=468)

    # 2. 正中心精致小圆徽章 + 联动符 ×（仅点缀交叉角，零遮挡任一原图文字与雷达）
    cx = cy = 512
    r_badge = 46
    medallion = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    md_d = ImageDraw.Draw(medallion)
    md_d.ellipse((cx - r_badge - 5, cy - r_badge + 3, cx + r_badge + 5, cy + r_badge + 9), fill=(4, 8, 7, 200))
    medallion = medallion.filter(ImageFilter.GaussianBlur(6.0))
    md_d2 = ImageDraw.Draw(medallion)
    md_d2.ellipse(
        (cx - r_badge, cy - r_badge, cx + r_badge, cy + r_badge),
        fill=(18, 32, 27, 250),
        outline=(232, 208, 152, 245),
        width=4,
    )
    md_d2.ellipse(
        (cx - r_badge + 6, cy - r_badge + 6, cx + r_badge - 6, cy + r_badge - 6),
        outline=(180, 154, 102, 160),
        width=2,
    )
    canvas.alpha_composite(medallion)

    f_cross = ImageFont.truetype(str(FONT_PALAB), 68)
    draw_metallic_text(canvas, (cx, cy - 3), "×", f_cross, shadow_offset=3)

    # 3. 右上角超大英文标语 (x=748 居中, y=42..510)
    f_ver = ImageFont.truetype(str(FONT_PALAB), 104)
    f_en = ImageFont.truetype(str(FONT_PALAB), 80)
    line_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    ld.line([(566, 202), (930, 202)], fill=(214, 188, 128, 195), width=3)
    ld.line([(566, 446), (930, 446)], fill=(214, 188, 128, 195), width=3)
    canvas.alpha_composite(line_layer)

    draw_metallic_text(canvas, (748, 134), "1.15", f_ver, shadow_offset=6)
    draw_metallic_text(canvas, (748, 274), "COMPAT", f_en, shadow_offset=6)
    draw_metallic_text(canvas, (748, 376), "PATCH", f_en, shadow_offset=6)

    # 4. 左下角超大中文标语 (x=276 居中, y=514..982)
    f_zh = ImageFont.truetype(str(FONT_MSYHBD), 140)
    line_layer2 = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld2 = ImageDraw.Draw(line_layer2)
    ld2.line([(104, 578), (448, 578)], fill=(214, 188, 128, 195), width=3)
    ld2.line([(104, 924), (448, 924)], fill=(214, 188, 128, 195), width=3)
    canvas.alpha_composite(line_layer2)

    draw_metallic_text(canvas, (276, 672), "兼容", f_zh, shadow_offset=7)
    draw_metallic_text(canvas, (276, 834), "补丁", f_zh, shadow_offset=7)

    # 5. 输出 768x768 PNG 并确保体积严格 < 900 KB
    OUT_THUMB.parent.mkdir(parents=True, exist_ok=True)
    for dim in (768, 640, 512):
        out_img = canvas.convert("RGB").resize((dim, dim), Image.Resampling.LANCZOS)
        out_img.save(OUT_THUMB, format="PNG", optimize=True)
        sz = OUT_THUMB.stat().st_size
        if sz < 900_000:
            print(f"THUMBNAIL_OK: {OUT_THUMB} ({dim}x{dim}, {sz:,} bytes)")
            return 0

    out_q = (
        canvas.convert("RGB")
        .resize((640, 640), Image.Resampling.LANCZOS)
        .quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    )
    out_q.save(OUT_THUMB, format="PNG", optimize=True)
    print(f"THUMBNAIL_OK (quantized): {OUT_THUMB} (640x640, {OUT_THUMB.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
