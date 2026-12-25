#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将 7 套定量地质与水文资源数据导出为与《Explorable Real-World Resources datasets》
完全同款排版、配色方案、4 工作表结构与 Excel 实时联动公式的中文 `.xlsx` 工作簿（严格对齐《牛奶汉化》译名）：
1. 铝土矿资源数据.xlsx
2. 铀矿资源数据.xlsx
3. 稀土矿资源数据.xlsx
4. 天然气井资源数据.xlsx
5. 普通矿石矿资源数据.xlsx
6. 高级矿石矿资源数据.xlsx
7. 水厂资源数据.xlsx

每份工作簿均包含：
- 总览
- 省份数据
- 国家资源池
- 计算方式
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import compute_real_resources as crr  # noqa: E402

PROJECT_ROOT = SCRIPT_DIR.parent
COMPUTED_JSON_PATH = PROJECT_ROOT / "analysis" / "computed_resources.json"
CSV_DIR = PROJECT_ROOT / "datasets"
OUT_XLSX_DIR = CSV_DIR / "Excel文件"

# ---------------------------------------------------------------------------
# 原作者《铁矿资源数据.xlsx》同款样式定义
# ---------------------------------------------------------------------------
COLOR_TEXT = "FF172B3B"
COLOR_HEADER_BG = "FF234561"
COLOR_HIGHLIGHT_BG = "FFEAF2FA"
COLOR_ZEBRA_BG = "FFF1F4F7"
COLOR_WHITE = "FFFFFFFF"
COLOR_BORDER = "FFD0D7DE"

FONT_TITLE = Font(name="Arial", size=16, bold=True, color=COLOR_TEXT)
FONT_SECTION = Font(name="Arial", size=11, bold=True, color=COLOR_TEXT)
FONT_HEADER = Font(name="Arial", size=11, bold=True, color=COLOR_WHITE)
FONT_BODY = Font(name="Arial", size=11, bold=False, color=COLOR_TEXT)
FONT_BODY_BOLD = Font(name="Arial", size=11, bold=True, color=COLOR_TEXT)

FILL_HEADER = PatternFill(fill_type="solid", fgColor=COLOR_HEADER_BG)
FILL_HIGHLIGHT = PatternFill(fill_type="solid", fgColor=COLOR_HIGHLIGHT_BG)
FILL_ZEBRA = PatternFill(fill_type="solid", fgColor=COLOR_ZEBRA_BG)
FILL_WHITE = PatternFill(fill_type="solid", fgColor=COLOR_WHITE)

THIN_SIDE = Side(style="thin", color=COLOR_BORDER)
BORDER_CELL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=False)
ALIGN_LEFT_WRAP = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")

MINERAL_BOOK_META: dict[str, dict[str, Any]] = {
    "building_bauxite_mine": {
        "filename": "铝土矿资源数据.xlsx",
        "title_cn": "铝土矿",
        "unit": "Mt 干矿",
        "grade_label": "Al2O3品位(%)",
        "source_scope": "USGS MCS 2025 + 历史采掘回补；区分红土三水铝石与喀斯特一水硬铝石。",
    },
    "building_uranium_mine": {
        "filename": "铀矿资源数据.xlsx",
        "title_cn": "铀矿",
        "unit": "kt U",
        "grade_label": "U3O8品位(%)",
        "source_scope": "OECD-NEA / IAEA《红皮书》+ WNA 已识别可采资源及冷战/早期历史矿区回补。",
    },
    "building_rare_earths_mine": {
        "filename": "稀土矿资源数据.xlsx",
        "title_cn": "稀土矿",
        "unit": "Mt REO",
        "grade_label": "TREO品位(%)",
        "source_scope": "USGS MCS 2025 + 矿床地质志；南方与南美离子吸附型重稀土按价值与浸出效率单独赋权。",
    },
    "building_natural_gas_rig": {
        "filename": "天然气井资源数据.xlsx",
        "title_cn": "天然气井",
        "unit": "Tcm",
        "grade_label": "净热值/气田品质系数",
        "source_scope": "EI Statistical Review 2024/2025 + EIA / USGS；区分常规陆上、浅海、含硫及非常规气。",
    },
    "building_commonores_mine": {
        "filename": "普通矿石矿资源数据.xlsx",
        "title_cn": "普通矿石矿",
        "unit": "标准化当量(Ni/Zn/Sn/Mn/Cr/Co/Hg)",
        "grade_label": "主导金属品位(%)",
        "source_scope": "USGS MCS 2025 分金属储量占比加权合成（Zn 0.24, Ni 0.22, Mn 0.18, Cr 0.14, Sn 0.10, Co 0.09, Hg 0.03）+ 1836 历史矿区回补。",
    },
    "building_advancedores_mine": {
        "filename": "高级矿石矿资源数据.xlsx",
        "title_cn": "高级矿石矿",
        "unit": "标准化当量(Li/Ti/C/W/Mo/V/Nb/Sb/Zr)",
        "grade_label": "主导矿种品位(%)",
        "source_scope": "USGS MCS 2025 关键矿产储量占比加权合成（Li 0.24, Ti 0.15, 石墨 0.14, W 0.13, Mo 0.10, V 0.08, Nb 0.06, Sb 0.05, Zr 0.05）。",
    },
}


# ---------------------------------------------------------------------------
# 通用排版辅助工具
# ---------------------------------------------------------------------------
def estimate_display_width(val: Any) -> int:
    if val is None:
        return 8
    s = str(val)
    if s.startswith("="):
        return 12
    w = 0
    for ch in s:
        w += 2 if ord(ch) > 127 else 1
    return w


def apply_table_widths(ws: Any, min_w: int = 10, max_w: int = 44, col_overrides: dict[int, int] | None = None) -> None:
    col_overrides = col_overrides or {}
    for col_idx in range(1, ws.max_column + 1):
        if col_idx in col_overrides:
            ws.column_dimensions[get_column_letter(col_idx)].width = col_overrides[col_idx]
            continue
        max_seen = min_w
        for row_idx in range(4, min(ws.max_row + 1, 120)):
            v = ws.cell(row_idx, col_idx).value
            if v is not None:
                max_seen = max(max_seen, estimate_display_width(v) + 3)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_w, max(min_w, max_seen))


def style_header_row(ws: Any, row_idx: int, start_col: int, end_col: int) -> None:
    ws.row_dimensions[row_idx].height = 24
    for c in range(start_col, end_col + 1):
        cell = ws.cell(row_idx, c)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_CELL


def style_data_cell(cell: Any, row_idx: int, align: Alignment = ALIGN_LEFT, num_fmt: str | None = None, bold: bool = False) -> None:
    cell.font = FONT_BODY_BOLD if bold else FONT_BODY
    cell.fill = FILL_ZEBRA if (row_idx % 2 == 0) else FILL_WHITE
    cell.alignment = align
    cell.border = BORDER_CELL
    if num_fmt:
        cell.number_format = num_fmt


def read_csv_rows(csv_fp: Path) -> list[dict[str, str]]:
    if not csv_fp.is_absolute():
        csv_fp = PROJECT_ROOT / csv_fp
    with csv_fp.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------------------
# 矿产工作簿生成器（4 工作表：总览 / 省份数据 / 国家资源池 / 计算方式）
# ---------------------------------------------------------------------------
def build_mineral_workbook(
    rtype: str,
    cfg: dict[str, Any],
    res: dict[str, Any],
    meta: dict[str, Any],
    out_path: Path,
) -> None:
    csv_rows = read_csv_rows(Path(res["csv_file"]))
    n_states = len(csv_rows)
    end_row = 5 + n_states

    # 聚合国家列表（按最终总等级降序）
    country_agg: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"levels": 0, "discovered": 0, "undiscovered": 0, "sources": set()}
    )
    for r in csv_rows:
        c = r["国家/地区"]
        country_agg[c]["levels"] += int(r["最终总等级"])
        country_agg[c]["discovered"] += int(r["开局已发现"])
        country_agg[c]["undiscovered"] += int(r["未发现"])
        country_agg[c]["sources"].add(r["权威数据来源"])
    countries_sorted = sorted(country_agg.keys(), key=lambda c: (-country_agg[c]["levels"], c))
    n_countries = len(countries_sorted)

    wb = Workbook()
    ws_ov = wb.active
    ws_ov.title = "总览"
    ws_st = wb.create_sheet("省份数据")
    ws_ct = wb.create_sheet("国家资源池")
    ws_md = wb.create_sheet("计算方式")

    for ws in (ws_ov, ws_st, ws_ct, ws_md):
        ws.views.sheetView[0].showGridLines = True

    # =========================================================================
    # Sheet 2: 省份数据（先行写入，供其他表精确引用）
    # =========================================================================
    ws_st["A2"] = f"全球{meta['title_cn']}省份数据"
    ws_st["A2"].font = FONT_TITLE
    ws_st.row_dimensions[2].height = 28

    st_headers = [
        "省份Key",          # A
        "省份名称",          # B
        "国家／地区",        # C
        "最终总量",          # D
        "开局已发现",        # E
        "未发现",            # F
        f"原始储量({meta['unit']})",  # G
        "矿床权重E",         # H
        "有效Q_eff",         # I
        meta["grade_label"], # J
        "品位因子G",         # K
        "开采条件D",         # L
        "经济交通M",         # M
        "时代因子T",         # N
        "综合系数A",         # O
        "州独立分值",        # P
        "国家总预算",        # Q
        "模型分配值(未取整)", # R
        "开局发现比例",      # S
        "开局历史建筑",      # T
        "矿床类型",          # U
        "权威数据来源",      # V
    ]
    for col_i, h in enumerate(st_headers, start=1):
        ws_st.cell(5, col_i, h)
    style_header_row(ws_st, 5, 1, len(st_headers))
    ws_st.freeze_panes = "A6"
    ws_st.auto_filter.ref = f"A5:{get_column_letter(len(st_headers))}{end_row}"

    q_col_key = f"原始储量({cfg['unit']})"
    for idx, row in enumerate(csv_rows):
        r_idx = 6 + idx
        ws_st.row_dimensions[r_idx].height = 20
        dep_type = row["矿床类型"]
        is_ion_clay = bool(cfg.get("ion_clay_override", False)) and ("离子吸附" in dep_type)

        ws_st.cell(r_idx, 1, row["州Key"])
        ws_st.cell(r_idx, 2, row["州中文名"])
        ws_st.cell(r_idx, 3, row["国家/地区"])
        ws_st.cell(r_idx, 4, int(row["最终总等级"]))
        ws_st.cell(r_idx, 5, int(row["开局已发现"]))
        ws_st.cell(r_idx, 6, f"=D{r_idx}-E{r_idx}")
        ws_st.cell(r_idx, 7, float(row[q_col_key]))
        ws_st.cell(r_idx, 8, float(row["矿床可采权重E"]))
        ws_st.cell(r_idx, 9, f"=G{r_idx}*H{r_idx}")
        ws_st.cell(r_idx, 10, float(row["品位/成色(%)"]))

        if is_ion_clay:
            ws_st.cell(r_idx, 11, float(row["品位因子G"]))
        else:
            ws_st.cell(
                r_idx,
                11,
                f"=MIN(计算方式!$B$10,MAX(计算方式!$B$9,(J{r_idx}/计算方式!$B$8)^计算方式!$B$11))",
            )

        ws_st.cell(r_idx, 12, float(row["开采条件D"]))
        ws_st.cell(r_idx, 13, float(row["经济交通M"]))
        ws_st.cell(r_idx, 14, float(row["时代因子T"]))
        ws_st.cell(
            r_idx,
            15,
            f"=MIN(1.3,MAX(0.25,计算方式!$B$7*(K{r_idx}*L{r_idx}*M{r_idx}*N{r_idx})^0.25))",
        )
        ws_st.cell(r_idx, 16, f"=(I{r_idx}^计算方式!$B$6)*O{r_idx}")
        ws_st.cell(r_idx, 17, float(row["国家总预算"]))
        ws_st.cell(r_idx, 18, float(row["州未取整结果"]))
        ws_st.cell(r_idx, 19, f"=IF(D{r_idx}>0,E{r_idx}/D{r_idx},0)")
        ws_st.cell(r_idx, 20, int(row["开局历史建筑"]))
        ws_st.cell(r_idx, 21, dep_type)
        ws_st.cell(r_idx, 22, row["权威数据来源"])

        # 应用统一样式与数字格式
        fmt_map = {
            1: (ALIGN_LEFT, None),
            2: (ALIGN_LEFT, None),
            3: (ALIGN_LEFT, None),
            4: (ALIGN_RIGHT, "#,##0"),
            5: (ALIGN_RIGHT, "#,##0"),
            6: (ALIGN_RIGHT, "#,##0"),
            7: (ALIGN_RIGHT, "#,##0.00"),
            8: (ALIGN_RIGHT, "0.00"),
            9: (ALIGN_RIGHT, "#,##0.00"),
            10: (ALIGN_RIGHT, "0.000"),
            11: (ALIGN_RIGHT, "0.000"),
            12: (ALIGN_RIGHT, "0.00"),
            13: (ALIGN_RIGHT, "0.00"),
            14: (ALIGN_RIGHT, "0.00"),
            15: (ALIGN_RIGHT, "0.000"),
            16: (ALIGN_RIGHT, "#,##0.00"),
            17: (ALIGN_RIGHT, "#,##0.00"),
            18: (ALIGN_RIGHT, "#,##0.00"),
            19: (ALIGN_RIGHT, "0.0%"),
            20: (ALIGN_RIGHT, "#,##0"),
            21: (ALIGN_LEFT, None),
            22: (ALIGN_LEFT, None),
        }
        for c_i in range(1, len(st_headers) + 1):
            al, nf = fmt_map[c_i]
            style_data_cell(ws_st.cell(r_idx, c_i), r_idx, align=al, num_fmt=nf, bold=(c_i == 4))

    apply_table_widths(
        ws_st,
        min_w=10,
        max_w=38,
        col_overrides={1: 28, 2: 14, 3: 16, 21: 42, 22: 32},
    )

    # =========================================================================
    # Sheet 3: 国家资源池
    # =========================================================================
    ws_ct["A2"] = f"{meta['title_cn']}国家资源池与地质汇总"
    ws_ct["A2"].font = FONT_TITLE
    ws_ct.row_dimensions[2].height = 28

    ct_headers = [
        "国家／地区",           # A
        "有效省份数",           # B
        f"原始储量合计({meta['unit']})",  # C
        "有效Q_eff合计",        # D
        "加权综合系数Ā",        # E
        "国家池指数得分",       # F
        "最终MOD总容量",        # G
        "开局已发现",           # H
        "未发现",               # I
        "数据口径",             # J
        "权威来源摘要",         # K
    ]
    for col_i, h in enumerate(ct_headers, start=1):
        ws_ct.cell(5, col_i, h)
    style_header_row(ws_ct, 5, 1, len(ct_headers))
    ws_ct.freeze_panes = "A6"
    ct_end = 5 + n_countries
    ws_ct.auto_filter.ref = f"A5:{get_column_letter(len(ct_headers))}{ct_end}"

    for idx, c_name in enumerate(countries_sorted):
        r_idx = 6 + idx
        ws_ct.row_dimensions[r_idx].height = 20
        ws_ct.cell(r_idx, 1, c_name)
        ws_ct.cell(r_idx, 2, f"=COUNTIF(省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(r_idx, 3, f"=SUMIFS(省份数据!$G$6:$G${end_row},省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(r_idx, 4, f"=SUMIFS(省份数据!$I$6:$I${end_row},省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(
            r_idx,
            5,
            f"=IF(D{r_idx}>0,SUMPRODUCT((省份数据!$C$6:$C${end_row}=A{r_idx})*省份数据!$I$6:$I${end_row}*省份数据!$O$6:$O${end_row})/D{r_idx},0)",
        )
        ws_ct.cell(r_idx, 6, f"=(D{r_idx}^计算方式!$B$6)*E{r_idx}")
        ws_ct.cell(r_idx, 7, f"=SUMIFS(省份数据!$D$6:$D${end_row},省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(r_idx, 8, f"=SUMIFS(省份数据!$E$6:$E${end_row},省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(r_idx, 9, f"=SUMIFS(省份数据!$F$6:$F${end_row},省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(r_idx, 10, f"逐州地质核定后按双轨模型汇总（α={cfg['alpha']}）")
        ws_ct.cell(r_idx, 11, " ; ".join(sorted(country_agg[c_name]["sources"])))

        c_fmt = {
            1: (ALIGN_LEFT, None),
            2: (ALIGN_RIGHT, "#,##0"),
            3: (ALIGN_RIGHT, "#,##0.00"),
            4: (ALIGN_RIGHT, "#,##0.00"),
            5: (ALIGN_RIGHT, "0.000"),
            6: (ALIGN_RIGHT, "#,##0.00"),
            7: (ALIGN_RIGHT, "#,##0"),
            8: (ALIGN_RIGHT, "#,##0"),
            9: (ALIGN_RIGHT, "#,##0"),
            10: (ALIGN_LEFT, None),
            11: (ALIGN_LEFT, None),
        }
        for c_i in range(1, len(ct_headers) + 1):
            al, nf = c_fmt[c_i]
            style_data_cell(ws_ct.cell(r_idx, c_i), r_idx, align=al, num_fmt=nf, bold=(c_i == 7))

    apply_table_widths(ws_ct, min_w=12, max_w=42, col_overrides={1: 20, 10: 36, 11: 42})

    # =========================================================================
    # Sheet 4: 计算方式
    # =========================================================================
    ws_md["A2"] = f"{meta['title_cn']}计算方式与参数口径"
    ws_md["A2"].font = FONT_TITLE
    ws_md.row_dimensions[2].height = 28

    ws_md["A4"] = "参数"
    ws_md["B4"] = "数值"
    ws_md["C4"] = "核心公式"
    ws_md["D4"] = "公式说明"
    style_header_row(ws_md, 4, 1, 4)

    params_rows = [
        ("标定常数 K", res["K"], "R_state = K × (0.70 × Pool_share + 0.30 × State_share)", "由全球目标容量反解的统一比例常数"),
        ("资源指数 α", cfg["alpha"], "Pool_raw = (ΣQ_eff)^α × Ā", "国家与州规模的非线性压缩指数"),
        ("统一校准项 F", cfg["F"], "A = clamp(F × (G × D × M × T)^0.25, 0.25, 1.30)", "四维修正系数统一折减因子"),
        ("参照品位 (%)", cfg["grade_ref"], "G = clamp((grade / grade_ref)^β, G_min, G_max)", "品位归一化基准值"),
        ("G 下限", cfg["g_min"], "G >= G_min", "低品位矿床品位折减下限"),
        ("G 上限", cfg["g_max"], "G <= G_max", "超高品位矿床增益上限"),
        ("品位指数 β", cfg["beta"], "品位弹性系数", "抑制极高/极低品位间数量级悬殊"),
        ("全球目标容量", int(cfg["global_target"]), "目标全图总等级", "用于与《真实资源》原版矿产保持经济平衡"),
        ("有效省份数", f"=COUNTIF(省份数据!D6:D{end_row},\">0\")", "正库存州计数", "覆盖世界主要已知矿区"),
        ("正库存最低等级", int(cfg["min_level"]), "R_state >= min_level", "保底最低开发等级（开局历史建筑州另保护）"),
        ("勘探前置科技", cfg["unlocking_tech"], "Vic3 1.15 原生勘探", "随该时代科技解锁；v2.2 起取消矿产富矿特质，品质与开采条件已折算入储量及规模经济"),
    ]
    for i, (pname, pval, pform, pdesc) in enumerate(params_rows):
        r_idx = 5 + i
        ws_md.row_dimensions[r_idx].height = 20
        ws_md.cell(r_idx, 1, pname)
        ws_md.cell(r_idx, 2, pval)
        ws_md.cell(r_idx, 3, pform)
        ws_md.cell(r_idx, 4, pdesc)
        style_data_cell(ws_md.cell(r_idx, 1), r_idx, align=ALIGN_LEFT, bold=True)
        nf = "#,##0" if isinstance(pval, int) or pname == "有效省份数" else ("0.0000" if isinstance(pval, float) else None)
        style_data_cell(ws_md.cell(r_idx, 2), r_idx, align=ALIGN_RIGHT if nf else ALIGN_LEFT, num_fmt=nf)
        style_data_cell(ws_md.cell(r_idx, 3), r_idx, align=ALIGN_LEFT)
        style_data_cell(ws_md.cell(r_idx, 4), r_idx, align=ALIGN_LEFT)

    # 参数定义说明块
    ws_md["A18"] = "指标/符号"
    ws_md["B18"] = "口径说明"
    ws_md["C18"] = "数据范围与备注"
    ws_md["D18"] = "来源口径"
    style_header_row(ws_md, 18, 1, 4)
    defs_rows = [
        ("Q (原始储量)", f"单位：{meta['unit']}", meta["source_scope"], "权威地质调查机构 / 历史矿志"),
        ("E (矿床权重)", "0.65 – 1.25", "反映矿物学选冶难度、可采性或高价值重稀土元素构成", "矿床地质类型分类"),
        ("G (品位因子)", "G_min – G_max", "根据矿石成色/品位与参照品位比值按 β 次方缩放", "典型矿区品位资料"),
        ("D (开采条件)", "0.68 – 1.18", "露天/ISL地浸/浅埋赋高值，深井/极地/复杂地层赋低值", "采矿工程条件评估"),
        ("M (经济交通)", "0.70 – 1.40", "直接继承《耕地资源数据.xlsx》各州长期交通与矿业组织 M 值", "Explorable Real-World Resources"),
        ("T (时代系数)", "0.85 – 1.10", "体现 1836–2036 长周期开发历时与历史矿脉成熟度", "历史矿业开发资料"),
    ]
    for i, (k1, k2, k3, k4) in enumerate(defs_rows):
        r_idx = 19 + i
        ws_md.row_dimensions[r_idx].height = 20
        for c_i, val in enumerate((k1, k2, k3, k4), start=1):
            ws_md.cell(r_idx, c_i, val)
            style_data_cell(ws_md.cell(r_idx, c_i), r_idx, align=ALIGN_LEFT, bold=(c_i == 1))

    # 代表性省份公式验证案例（取前 5 省）
    ws_md["A27"] = "代表性计算案例（前 5 大省份，实时引用《省份数据》）"
    ws_md["A27"].font = FONT_SECTION
    case_headers = ["省份名称", "国家／地区", "有效Q_eff", "综合系数A", "州独立分值", "未取整分配", "最终总量"]
    for c_i, h in enumerate(case_headers, start=1):
        ws_md.cell(28, c_i, h)
    style_header_row(ws_md, 28, 1, len(case_headers))
    for i in range(min(5, n_states)):
        r_idx = 29 + i
        src_r = 6 + i
        ws_md.row_dimensions[r_idx].height = 20
        ws_md.cell(r_idx, 1, f"=省份数据!B{src_r}")
        ws_md.cell(r_idx, 2, f"=省份数据!C{src_r}")
        ws_md.cell(r_idx, 3, f"=省份数据!I{src_r}")
        ws_md.cell(r_idx, 4, f"=省份数据!O{src_r}")
        ws_md.cell(r_idx, 5, f"=省份数据!P{src_r}")
        ws_md.cell(r_idx, 6, f"=省份数据!R{src_r}")
        ws_md.cell(r_idx, 7, f"=省份数据!D{src_r}")
        fmts = [None, None, "#,##0.00", "0.000", "#,##0.00", "#,##0.00", "#,##0"]
        for c_i, nf in enumerate(fmts, start=1):
            al = ALIGN_RIGHT if nf else ALIGN_LEFT
            style_data_cell(ws_md.cell(r_idx, c_i), r_idx, align=al, num_fmt=nf, bold=(c_i == 7))

    apply_table_widths(ws_md, min_w=12, max_w=48, col_overrides={1: 22, 2: 20, 3: 48, 4: 44})

    # =========================================================================
    # Sheet 1: 总览（模仿铁矿总览布局）
    # =========================================================================
    ws_ov["A2"] = f"全球{meta['title_cn']}容量总览"
    ws_ov["A2"].font = FONT_TITLE
    ws_ov.row_dimensions[2].height = 28

    summary_cards = [
        ("当前MOD总量", f"=SUM(省份数据!D6:D{end_row})", "标定常数 K", "=计算方式!B5"),
        ("开局已发现", f"=SUM(省份数据!E6:E{end_row})", "资源指数 α", "=计算方式!B6"),
        ("未发现储量", f"=SUM(省份数据!F6:F{end_row})", "全球目标容量", "=计算方式!B12"),
        ("覆盖省份数", f"=COUNTIF(省份数据!D6:D{end_row},\">0\")", "勘探前置科技", "=计算方式!B15"),
    ]
    for i, (l1, f1, l2, f2) in enumerate(summary_cards):
        r_idx = 5 + i
        ws_ov.row_dimensions[r_idx].height = 22
        ws_ov.cell(r_idx, 1, l1)
        ws_ov.cell(r_idx, 2, f1)
        ws_ov.cell(r_idx, 4, l2)
        ws_ov.cell(r_idx, 5, f2)

        for col_lbl in (1, 4):
            c = ws_ov.cell(r_idx, col_lbl)
            c.font = FONT_BODY_BOLD
            c.fill = FILL_HIGHLIGHT
            c.alignment = ALIGN_LEFT
            c.border = BORDER_CELL
        c_v1 = ws_ov.cell(r_idx, 2)
        c_v1.font = FONT_BODY_BOLD
        c_v1.fill = FILL_WHITE
        c_v1.alignment = ALIGN_RIGHT
        c_v1.border = BORDER_CELL
        c_v1.number_format = "#,##0"

        c_v2 = ws_ov.cell(r_idx, 5)
        c_v2.font = FONT_BODY
        c_v2.fill = FILL_WHITE
        c_v2.alignment = ALIGN_RIGHT if i < 3 else ALIGN_LEFT
        c_v2.border = BORDER_CELL
        if i in (0, 1):
            c_v2.number_format = "0.0000"
        elif i == 2:
            c_v2.number_format = "#,##0"

    ws_ov["A10"] = "发布版前 30 省份"
    ws_ov["A10"].font = FONT_SECTION
    ws_ov["F10"] = "国家／地区容量排名"
    ws_ov["F10"].font = FONT_SECTION
    ws_ov.row_dimensions[10].height = 22

    ov_left_headers = ["省份", "总容量", "已发现", "未发现"]
    ov_right_headers = ["国家／地区", "总容量", "已发现", "未发现"]
    for i, h in enumerate(ov_left_headers):
        ws_ov.cell(12, 1 + i, h)
    for i, h in enumerate(ov_right_headers):
        ws_ov.cell(12, 6 + i, h)
    style_header_row(ws_ov, 12, 1, 4)
    style_header_row(ws_ov, 12, 6, 9)

    top_n_prov = min(30, n_states)
    for i in range(top_n_prov):
        r_idx = 13 + i
        src_r = 6 + i
        ws_ov.row_dimensions[r_idx].height = 20
        ws_ov.cell(r_idx, 1, f"=省份数据!B{src_r}")
        ws_ov.cell(r_idx, 2, f"=省份数据!D{src_r}")
        ws_ov.cell(r_idx, 3, f"=省份数据!E{src_r}")
        ws_ov.cell(r_idx, 4, f"=省份数据!F{src_r}")
        style_data_cell(ws_ov.cell(r_idx, 1), r_idx, align=ALIGN_LEFT)
        for c_i in (2, 3, 4):
            style_data_cell(ws_ov.cell(r_idx, c_i), r_idx, align=ALIGN_RIGHT, num_fmt="#,##0", bold=(c_i == 2))

    for i, c_name in enumerate(countries_sorted):
        r_idx = 13 + i
        ws_ov.row_dimensions[r_idx].height = 20
        ws_ov.cell(r_idx, 6, c_name)
        ws_ov.cell(r_idx, 7, f"=SUMIFS(省份数据!$D$6:$D${end_row},省份数据!$C$6:$C${end_row},F{r_idx})")
        ws_ov.cell(r_idx, 8, f"=SUMIFS(省份数据!$E$6:$E${end_row},省份数据!$C$6:$C${end_row},F{r_idx})")
        ws_ov.cell(r_idx, 9, f"=SUMIFS(省份数据!$F$6:$F${end_row},省份数据!$C$6:$C${end_row},F{r_idx})")
        style_data_cell(ws_ov.cell(r_idx, 6), r_idx, align=ALIGN_LEFT)
        for c_i in (7, 8, 9):
            style_data_cell(ws_ov.cell(r_idx, c_i), r_idx, align=ALIGN_RIGHT, num_fmt="#,##0", bold=(c_i == 7))

    apply_table_widths(
        ws_ov,
        min_w=12,
        max_w=28,
        col_overrides={1: 18, 2: 14, 3: 12, 4: 16, 5: 26, 6: 22, 7: 14, 8: 12, 9: 12},
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)


# ---------------------------------------------------------------------------
# 淡水资源工作簿生成器（4 工作表：总览 / 省份数据 / 国家资源池 / 计算方式）
# ---------------------------------------------------------------------------
def build_freshwater_workbook(fw_res: dict[str, Any], out_path: Path) -> None:
    csv_rows = read_csv_rows(Path(fw_res["csv_file"]))
    n_states = len(csv_rows)
    end_row = 5 + n_states

    country_agg: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"levels": 0, "tarwr": 0.0, "sources": set()}
    )
    for r in csv_rows:
        c = r["国家/地区"]
        country_agg[c]["levels"] += int(r["最终水厂上限"])
        country_agg[c]["tarwr"] = float(r["国家TARWR(km3/yr)"])
        country_agg[c]["sources"].add(r["数据来源"])
    countries_sorted = sorted(country_agg.keys(), key=lambda c: (-country_agg[c]["levels"], c))

    wb = Workbook()
    ws_ov = wb.active
    ws_ov.title = "总览"
    ws_st = wb.create_sheet("省份数据")
    ws_ct = wb.create_sheet("国家资源池")
    ws_md = wb.create_sheet("计算方式")

    for ws in (ws_ov, ws_st, ws_ct, ws_md):
        ws.views.sheetView[0].showGridLines = True

    # =========================================================================
    # Sheet 2: 省份数据 (676 州)
    # =========================================================================
    ws_st["A2"] = "全球水厂与淡水资源上限省份数据（v2.3.0 物理水文 + 大湖大河模型，676 州全覆盖）"
    ws_st["A2"].font = FONT_TITLE
    ws_st.row_dimensions[2].height = 28

    st_headers = [
        "省份Key",                  # A (1)
        "省份名称",                  # B (2)
        "国家／地区",                # C (3)
        "最终水厂上限",              # D (4)
        "开局可用",                  # E (5)
        "未发现",                    # F (6)
        "国家TARWR(km3/yr)",         # G (7)
        "国家校准系数λ",             # H (8)
        "州面积(km2)",               # I (9)
        "物理气候带",                # J (10)
        "有效径流深(mm/yr)",         # K (11)
        "本地产水W_local(km3/yr)",   # L (12)
        "大湖共享W_lake(km3/yr)",    # M (13)
        "大河客水W_river(km3/yr)",   # N (14)
        "冰川液态系数E_ice",         # O (15)
        "有效总淡水W_eff(km3/yr)",   # P (16)
        "利用因子A_util",            # Q (17)
        "模型未取整结果",            # R (18)
        "主要湖河标注",              # S (19)
        "水电特质",                  # T (20)
        "数据来源",                  # U (21)
    ]
    for col_i, h in enumerate(st_headers, start=1):
        ws_st.cell(5, col_i, h)
    style_header_row(ws_st, 5, 1, len(st_headers))
    ws_st.freeze_panes = "A6"
    ws_st.auto_filter.ref = f"A5:{get_column_letter(len(st_headers))}{end_row}"

    for idx, row in enumerate(csv_rows):
        r_idx = 6 + idx
        ws_st.row_dimensions[r_idx].height = 20
        ws_st.cell(r_idx, 1, row["州Key"])
        ws_st.cell(r_idx, 2, row["州中文名"])
        ws_st.cell(r_idx, 3, row["国家/地区"])
        ws_st.cell(r_idx, 4, f"=MAX(计算方式!$B$8,ROUND(R{r_idx},0))")
        ws_st.cell(r_idx, 5, f"=D{r_idx}")
        ws_st.cell(r_idx, 6, 0)
        ws_st.cell(r_idx, 7, float(row["国家TARWR(km3/yr)"]))
        ws_st.cell(r_idx, 8, float(row["国家校准系数λ"]))
        ws_st.cell(r_idx, 9, float(row["州面积(km2)"]))
        ws_st.cell(r_idx, 10, row["物理气候带"])
        ws_st.cell(r_idx, 11, float(row["有效径流深(mm/yr)"]))
        ws_st.cell(r_idx, 12, float(row["本地产水W_local(km3/yr)"]))
        ws_st.cell(r_idx, 13, float(row["大湖共享W_lake(km3/yr)"]))
        ws_st.cell(r_idx, 14, float(row["大河客水W_river(km3/yr)"]))
        ws_st.cell(r_idx, 15, float(row["冰川液态系数E_ice"]))
        ws_st.cell(r_idx, 16, f"=MAX(0.05,(L{r_idx}+M{r_idx}+N{r_idx})*O{r_idx})")
        ws_st.cell(r_idx, 17, float(row["利用因子A_util"]))
        ws_st.cell(r_idx, 18, f"=计算方式!$B$5*(P{r_idx}^计算方式!$B$6)*Q{r_idx}")
        ws_st.cell(r_idx, 19, row["主要湖河标注"])
        ws_st.cell(r_idx, 20, row["水电特质"])
        ws_st.cell(r_idx, 21, row["数据来源"])

        fmt_map = {
            1: (ALIGN_LEFT, None),
            2: (ALIGN_LEFT, None),
            3: (ALIGN_LEFT, None),
            4: (ALIGN_RIGHT, "#,##0"),
            5: (ALIGN_RIGHT, "#,##0"),
            6: (ALIGN_RIGHT, "#,##0"),
            7: (ALIGN_RIGHT, "#,##0.0"),
            8: (ALIGN_RIGHT, "0.000"),
            9: (ALIGN_RIGHT, "#,##0.0"),
            10: (ALIGN_LEFT, None),
            11: (ALIGN_RIGHT, "#,##0.0"),
            12: (ALIGN_RIGHT, "#,##0.000"),
            13: (ALIGN_RIGHT, "#,##0.0"),
            14: (ALIGN_RIGHT, "#,##0.0"),
            15: (ALIGN_RIGHT, "0.00"),
            16: (ALIGN_RIGHT, "#,##0.000"),
            17: (ALIGN_RIGHT, "0.000"),
            18: (ALIGN_RIGHT, "#,##0.00"),
            19: (ALIGN_LEFT, None),
            20: (ALIGN_LEFT, None),
            21: (ALIGN_LEFT, None),
        }
        for c_i in range(1, len(st_headers) + 1):
            al, nf = fmt_map[c_i]
            style_data_cell(ws_st.cell(r_idx, c_i), r_idx, align=al, num_fmt=nf, bold=(c_i == 4))

    apply_table_widths(
        ws_st,
        min_w=10,
        max_w=40,
        col_overrides={1: 28, 2: 14, 3: 18, 10: 16, 19: 30, 20: 36, 21: 24},
    )

    # =========================================================================
    # Sheet 3: 国家资源池
    # =========================================================================
    ws_ct["A2"] = "全球淡水资源国家汇总（FAO AQUASTAT + 物理水文口径）"
    ws_ct["A2"].font = FONT_TITLE
    ws_ct.row_dimensions[2].height = 28

    ct_headers = [
        "国家／地区",              # A
        "下辖省份数",              # B
        "国家TARWR(km3/yr)",       # C
        "有效总淡水W_eff合计",     # D
        "最终水厂总上限",          # E
        "水电省份数",              # F
        "数据来源",                # G
    ]
    for col_i, h in enumerate(ct_headers, start=1):
        ws_ct.cell(5, col_i, h)
    style_header_row(ws_ct, 5, 1, len(ct_headers))
    ws_ct.freeze_panes = "A6"
    ws_ct.auto_filter.ref = f"A5:{get_column_letter(len(ct_headers))}{5 + len(countries_sorted)}"

    for idx, c_name in enumerate(countries_sorted):
        r_idx = 6 + idx
        ws_ct.row_dimensions[r_idx].height = 20
        ws_ct.cell(r_idx, 1, c_name)
        ws_ct.cell(r_idx, 2, f"=COUNTIF(省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(r_idx, 3, country_agg[c_name]["tarwr"])
        ws_ct.cell(r_idx, 4, f"=SUMIFS(省份数据!$P$6:$P${end_row},省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(r_idx, 5, f"=SUMIFS(省份数据!$D$6:$D${end_row},省份数据!$C$6:$C${end_row},A{r_idx})")
        ws_ct.cell(
            r_idx,
            6,
            f"=COUNTIFS(省份数据!$C$6:$C${end_row},A{r_idx},省份数据!$T$6:$T${end_row},\"<>\")",
        )
        ws_ct.cell(r_idx, 7, " ; ".join(sorted(country_agg[c_name]["sources"])))

        c_fmt = {
            1: (ALIGN_LEFT, None),
            2: (ALIGN_RIGHT, "#,##0"),
            3: (ALIGN_RIGHT, "#,##0.0"),
            4: (ALIGN_RIGHT, "#,##0.00"),
            5: (ALIGN_RIGHT, "#,##0"),
            6: (ALIGN_RIGHT, "#,##0"),
            7: (ALIGN_LEFT, None),
        }
        for c_i in range(1, len(ct_headers) + 1):
            al, nf = c_fmt[c_i]
            style_data_cell(ws_ct.cell(r_idx, c_i), r_idx, align=al, num_fmt=nf, bold=(c_i == 5))

    apply_table_widths(ws_ct, min_w=12, max_w=34, col_overrides={1: 22, 7: 26})

    # =========================================================================
    # Sheet 4: 计算方式
    # =========================================================================
    ws_md["A2"] = "全球淡水资源计算方式与物理水文参数（v2.3.0）"
    ws_md["A2"].font = FONT_TITLE
    ws_md.row_dimensions[2].height = 28

    ws_md["A4"] = "参数"
    ws_md["B4"] = "数值"
    ws_md["C4"] = "核心公式"
    ws_md["D4"] = "公式说明"
    style_header_row(ws_md, 4, 1, 4)

    fw_params = [
        ("标定常数 K_w", fw_res["K"], "R_water = MAX(2, ROUND(K_w × W_eff^α × A_util, 0))", "全球 676 州水厂上限统一比例常数"),
        ("总淡水指数 α", fw_res["alpha"], "W_eff = MAX(0.05, (W_local + W_lake + W_river) × E_ice)", "综合本地产水、共享大湖与大河客水的幂律压缩指数"),
        ("覆盖省份数", f"=COUNTIF(省份数据!D6:D{end_row},\">0\")", "全图陆地州", "676 州均拥有基础供水上限（fixed capped_resources）"),
        ("单州最低上限", 2, "MAX(2, ...)", "极干旱荒漠州最低保留 2 级水厂建设配额"),
        ("全球目标容量", int(fw_res.get("global_target", 32000)), "全图水厂总上限基准", "匹配 Tech & Res 1.15 经济供水需求尺度"),
        ("解锁前置科技", "enclosure", "building_water_plant", "由 bg_water_farms { discoverable_resource = no } 显式隔离勘探"),
    ]
    for i, (pname, pval, pform, pdesc) in enumerate(fw_params):
        r_idx = 5 + i
        ws_md.row_dimensions[r_idx].height = 20
        ws_md.cell(r_idx, 1, pname)
        ws_md.cell(r_idx, 2, pval)
        ws_md.cell(r_idx, 3, pform)
        ws_md.cell(r_idx, 4, pdesc)
        style_data_cell(ws_md.cell(r_idx, 1), r_idx, align=ALIGN_LEFT, bold=True)
        nf = "#,##0" if isinstance(pval, int) or pname == "覆盖省份数" else ("0.0000" if isinstance(pval, float) else None)
        style_data_cell(ws_md.cell(r_idx, 2), r_idx, align=ALIGN_RIGHT if nf else ALIGN_LEFT, num_fmt=nf)
        style_data_cell(ws_md.cell(r_idx, 3), r_idx, align=ALIGN_LEFT)
        style_data_cell(ws_md.cell(r_idx, 4), r_idx, align=ALIGN_LEFT)

    ws_md["A13"] = "水文参数口径"
    ws_md["B13"] = "权重/范围"
    ws_md["C13"] = "说明"
    ws_md["D13"] = "依据"
    style_header_row(ws_md, 13, 1, 4)
    hyd_rows = [
        ("本地径流深 + 邻域平滑", "18 – 1200 mm/yr", "脱离水电地形标签；极旱(18)/干旱(70)/半湿(210)/湿润(520)/极湿(1200)+相邻温和过渡", "物理水文气候区划"),
        ("FAO TARWR 软校准", "λ ∈ [0.65, 1.45]", "先按 (area^0.78×150000^0.22×径流深) 算本地产水，再软对齐 FAO 国家口径防国界悬崖", "FAO AQUASTAT"),
        ("共享大淡水湖池", "贝加尔湖/五大湖/东非大湖等", "两岸共享同一淡水湖泊（如贝加尔湖东西岸对称+125 km3），严格排除里海等咸水湖", "世界主要淡水湖水文"),
        ("过境大河客水", "降序衰减 r1+0.5r2+0.25r3", "计入尼罗河/两河/长江/亚马逊/色楞格河/阿姆河等干流客水，防止干旱大河州水资源失真", "世界大河水文 + river_traits"),
        ("冰川液态系数 E_ice", "0.15 – 1.00", "格陵兰(0.15)、努纳武特(0.25)等高纬冰盖固态径流折减；水电特质仍精确保留原 116 州", "高纬冰盖水文特征"),
    ]
    for i, (a1, a2, a3, a4) in enumerate(hyd_rows):
        r_idx = 14 + i
        ws_md.row_dimensions[r_idx].height = 20
        for c_i, val in enumerate((a1, a2, a3, a4), start=1):
            ws_md.cell(r_idx, c_i, val)
            style_data_cell(ws_md.cell(r_idx, c_i), r_idx, align=ALIGN_LEFT, bold=(c_i == 1))

    apply_table_widths(ws_md, min_w=12, max_w=54, col_overrides={1: 24, 2: 26, 3: 56, 4: 34})

    # =========================================================================
    # Sheet 1: 总览
    # =========================================================================
    ws_ov["A2"] = "全球水厂与淡水资源上限总览（v2.3.0）"
    ws_ov["A2"].font = FONT_TITLE
    ws_ov.row_dimensions[2].height = 28

    fw_cards = [
        ("全图水厂总上限", f"=SUM(省份数据!D6:D{end_row})", "标定常数 K_w", "=计算方式!B5"),
        ("开局可用总量", f"=SUM(省份数据!E6:E{end_row})", "总淡水指数 α", "=计算方式!B6"),
        ("覆盖陆地州数", f"=COUNTIF(省份数据!D6:D{end_row},\">0\")", "全球目标容量", "=计算方式!B9"),
        ("水电特质州数", f"=COUNTIF(省份数据!T6:T{end_row},\"<>\")", "解锁前置科技", "=计算方式!B10"),
    ]
    for i, (l1, f1, l2, f2) in enumerate(fw_cards):
        r_idx = 5 + i
        ws_ov.row_dimensions[r_idx].height = 22
        ws_ov.cell(r_idx, 1, l1)
        ws_ov.cell(r_idx, 2, f1)
        ws_ov.cell(r_idx, 4, l2)
        ws_ov.cell(r_idx, 5, f2)
        for col_lbl in (1, 4):
            c = ws_ov.cell(r_idx, col_lbl)
            c.font = FONT_BODY_BOLD
            c.fill = FILL_HIGHLIGHT
            c.alignment = ALIGN_LEFT
            c.border = BORDER_CELL
        c1 = ws_ov.cell(r_idx, 2)
        c1.font = FONT_BODY_BOLD
        c1.fill = FILL_WHITE
        c1.alignment = ALIGN_RIGHT
        c1.border = BORDER_CELL
        c1.number_format = "#,##0"
        c2 = ws_ov.cell(r_idx, 5)
        c2.font = FONT_BODY
        c2.fill = FILL_WHITE
        c2.alignment = ALIGN_RIGHT if i < 3 else ALIGN_LEFT
        c2.border = BORDER_CELL
        if i in (0, 1):
            c2.number_format = "0.0000"
        elif i == 2:
            c2.number_format = "#,##0"

    ws_ov["A10"] = "全图前 30 淡水大省"
    ws_ov["A10"].font = FONT_SECTION
    ws_ov["F10"] = "国家／地区水厂上限排名（前 40）"
    ws_ov["F10"].font = FONT_SECTION
    ws_ov.row_dimensions[10].height = 22

    for i, h in enumerate(["省份", "水厂上限", "有效淡水(km3)", "物理气候带"]):
        ws_ov.cell(12, 1 + i, h)
    for i, h in enumerate(["国家／地区", "水厂上限", "国家TARWR", "省份数"]):
        ws_ov.cell(12, 6 + i, h)
    style_header_row(ws_ov, 12, 1, 4)
    style_header_row(ws_ov, 12, 6, 9)

    for i in range(30):
        r_idx = 13 + i
        src_r = 6 + i
        ws_ov.row_dimensions[r_idx].height = 20
        ws_ov.cell(r_idx, 1, f"=省份数据!B{src_r}")
        ws_ov.cell(r_idx, 2, f"=省份数据!D{src_r}")
        ws_ov.cell(r_idx, 3, f"=省份数据!P{src_r}")
        ws_ov.cell(r_idx, 4, f"=省份数据!J{src_r}")
        style_data_cell(ws_ov.cell(r_idx, 1), r_idx, align=ALIGN_LEFT)
        style_data_cell(ws_ov.cell(r_idx, 2), r_idx, align=ALIGN_RIGHT, num_fmt="#,##0", bold=True)
        style_data_cell(ws_ov.cell(r_idx, 3), r_idx, align=ALIGN_RIGHT, num_fmt="#,##0.0")
        style_data_cell(ws_ov.cell(r_idx, 4), r_idx, align=ALIGN_LEFT)

    for i, c_name in enumerate(countries_sorted[:40]):
        r_idx = 13 + i
        ws_ov.row_dimensions[r_idx].height = 20
        ws_ov.cell(r_idx, 6, c_name)
        ws_ov.cell(r_idx, 7, f"=SUMIFS(省份数据!$D$6:$D${end_row},省份数据!$C$6:$C${end_row},F{r_idx})")
        ws_ov.cell(r_idx, 8, country_agg[c_name]["tarwr"])
        ws_ov.cell(r_idx, 9, f"=COUNTIF(省份数据!$C$6:$C${end_row},F{r_idx})")
        style_data_cell(ws_ov.cell(r_idx, 6), r_idx, align=ALIGN_LEFT)
        style_data_cell(ws_ov.cell(r_idx, 7), r_idx, align=ALIGN_RIGHT, num_fmt="#,##0", bold=True)
        style_data_cell(ws_ov.cell(r_idx, 8), r_idx, align=ALIGN_RIGHT, num_fmt="#,##0.0")
        style_data_cell(ws_ov.cell(r_idx, 9), r_idx, align=ALIGN_RIGHT, num_fmt="#,##0")

    apply_table_widths(
        ws_ov,
        min_w=12,
        max_w=28,
        col_overrides={1: 18, 2: 14, 3: 15, 4: 16, 5: 18, 6: 22, 7: 14, 8: 15, 9: 12},
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)


def main() -> int:
    if not COMPUTED_JSON_PATH.exists():
        print(f"[ERROR] 缺少 {COMPUTED_JSON_PATH}，请先运行 compute_real_resources.py", file=sys.stderr)
        return 1

    computed_data = json.loads(COMPUTED_JSON_PATH.read_text(encoding="utf-8"))
    OUT_XLSX_DIR.mkdir(parents=True, exist_ok=True)
    for old_fp in OUT_XLSX_DIR.glob("*.xlsx"):
        old_fp.unlink()

    exported: list[Path] = []
    for rtype, cfg in crr.MINERAL_CONFIGS.items():
        meta = MINERAL_BOOK_META[rtype]
        res = computed_data["minerals"][rtype]
        out_fp = OUT_XLSX_DIR / meta["filename"]
        build_mineral_workbook(rtype, cfg, res, meta, out_fp)
        exported.append(out_fp)
        print(f"已导出: {out_fp}")

    fw_out = OUT_XLSX_DIR / "水厂资源数据.xlsx"
    build_freshwater_workbook(computed_data["freshwater"], fw_out)
    exported.append(fw_out)
    print(f"已导出: {fw_out}")
    print(f"\n共成功生成 {len(exported)} 份原作者同款多工作表公式 Excel 工作簿！")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
