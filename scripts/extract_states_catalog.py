#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从《真实资源储量&耕地》数据集 Excel、map_data/state_regions 及 Tech & Res 水文脚本中，
提取全部 676 个陆地州的基础属性（国家归属、中文名、面积、M系数、耕地、人口、河流特质、气候水文分组），
输出至 analysis/states_catalog.json。
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from _paths import (  # noqa: E402
    PROJECT_ROOT,
    resolve_erwr_datasets_dir,
    resolve_real_res_dir,
    resolve_tech_res_dir,
)
import analyze_mods as am  # noqa: E402

ARABLE_XLSX = resolve_erwr_datasets_dir() / "simp_Chinese" / "Excel文件" / "耕地资源数据.xlsx"
REAL_RES_DIR = resolve_real_res_dir()
TECH_RES_DIR = resolve_tech_res_dir()
OUT_CATALOG = PROJECT_ROOT / "analysis" / "states_catalog.json"


def read_arable_states_xlsx(xlsx_path: Path) -> dict[str, dict[str, Any]]:
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append(
                    "".join(
                        t.text or ""
                        for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                    )
                )
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        target = None
        for sh in wb.findall(".//m:sheet", ns):
            if sh.attrib["name"] == "States":
                rid = sh.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
                target = rel_map[rid].lstrip("/")
                if not target.startswith("xl/"):
                    target = "xl/" + target
                break
        if not target:
            raise RuntimeError("耕地资源数据.xlsx 中未找到 States 工作表")

        sroot = ET.fromstring(zf.read(target))
        out: dict[str, dict[str, Any]] = {}
        for row in sroot.findall(".//m:sheetData/m:row", ns):
            row_map: dict[str, str] = {}
            for c in row.findall("m:c", ns):
                ref = c.attrib.get("r", "")
                col = "".join(ch for ch in ref if ch.isalpha())
                t = c.attrib.get("t")
                v_el = c.find("m:v", ns)
                is_el = c.find("m:is", ns)
                val = ""
                if t == "s" and v_el is not None and v_el.text:
                    idx = int(v_el.text)
                    val = shared[idx] if idx < len(shared) else v_el.text
                elif t == "inlineStr" and is_el is not None:
                    val = "".join(
                        x.text or ""
                        for x in is_el.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")
                    )
                elif v_el is not None and v_el.text is not None:
                    val = v_el.text
                row_map[col] = val.strip()

            sk = row_map.get("A", "")
            if not sk.startswith("STATE_"):
                continue

            def _flt(key: str, default: float = 0.0) -> float:
                raw = row_map.get(key, "")
                try:
                    return float(raw)
                except ValueError:
                    return default

            out[sk] = {
                "state_key": sk,
                "name_zh": row_map.get("B", ""),
                "country": row_map.get("C", ""),
                "area_km2": round(_flt("D"), 2),
                "arable_q_km2": round(_flt("E"), 2),
                "m_arable": round(_flt("G", 1.0), 4),
                "arable_land": int(round(_flt("K", 0.0))),
                "pop_1836": int(round(_flt("L", 0.0))),
            }
    return out


def extract_tr_water_climate(tr_dir: Path) -> dict[str, str]:
    fp = tr_dir / "common" / "scripted_effects" / "ztr_resource_creation_scripts.txt"
    blk, _ = am.parse_pdx_file(fp)
    mapping = {
        "add_arid_water_deposits": "arid",
        "add_normal_water_deposits": "normal",
        "add_humid_water_deposits": "humid",
        "add_very_humid_water_deposits": "very_humid",
        "add_hydroelectric_water_deposits": "hydroelectric",
    }
    out: dict[str, str] = {}
    for eff_name, climate_tag in mapping.items():
        eb = blk.get_first(eff_name)
        if not isinstance(eb, am.PdxBlock):
            continue
        for every_b in eb.get_all("every_state_region"):
            lim = every_b.get_first("limit")
            if isinstance(lim, am.PdxBlock):
                for st in am.extract_all_state_refs_from_block(lim):
                    out[st] = climate_tag
    return out


def main() -> int:
    arable_states = read_arable_states_xlsx(ARABLE_XLSX)
    water_climate = extract_tr_water_climate(TECH_RES_DIR)

    # 读取真实资源 state_regions 中的 traits、石油、煤炭、铁矿等辅助参考
    sr_dir = REAL_RES_DIR / "map_data" / "state_regions"
    rr_traits_by_state: dict[str, list[str]] = {}
    rr_oil_by_state: dict[str, int] = {}
    rr_file_by_state: dict[str, str] = {}

    for fp in sorted(sr_dir.glob("*.txt")):
        if fp.name == "99_seas.txt":
            continue
        blk, _ = am.parse_pdx_file(fp)
        for st_name, _, st_blk in blk.pairs:
            if not isinstance(st_blk, am.PdxBlock):
                continue
            rr_file_by_state[st_name] = fp.name
            tb = st_blk.get_first("traits")
            rr_traits_by_state[st_name] = [str(x) for x in tb.items] if isinstance(tb, am.PdxBlock) else []
            oil_tot = 0
            for rb in st_blk.get_all("resource"):
                if isinstance(rb, am.PdxBlock) and rb.get_first("type") == "building_oil_rig":
                    d = am.to_number(rb.get_first("discovered_amount")) or 0
                    u = am.to_number(rb.get_first("undiscovered_amount")) or 0
                    oil_tot += int(d) + int(u)
            if oil_tot > 0:
                rr_oil_by_state[st_name] = oil_tot

    if set(arable_states.keys()) != set(rr_file_by_state.keys()):
        diff = set(arable_states.keys()) ^ set(rr_file_by_state.keys())
        raise RuntimeError(f"耕地 Excel 与 state_regions 州集合不一致: {diff}")

    catalog: dict[str, dict[str, Any]] = {}
    countries_map: dict[str, list[str]] = defaultdict(list)

    for sk in sorted(rr_file_by_state.keys()):
        info = dict(arable_states[sk])
        traits = rr_traits_by_state.get(sk, [])
        rivers = [t for t in traits if t.endswith("_river")]
        info["file"] = rr_file_by_state[sk]
        info["traits"] = traits
        info["rivers"] = rivers
        info["river_count"] = len(rivers)
        info["water_climate"] = water_climate.get(sk, "normal")
        info["rr_oil_total"] = rr_oil_by_state.get(sk, 0)
        catalog[sk] = info
        countries_map[info["country"]].append(sk)

    out_obj = {
        "total_states": len(catalog),
        "total_countries": len(countries_map),
        "countries": {c: sorted(sts) for c, sts in sorted(countries_map.items())},
        "states": catalog,
    }

    OUT_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    OUT_CATALOG.write_text(json.dumps(out_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已导出 {len(catalog)} 个陆地州，{len(countries_map)} 个国家/地区 -> {OUT_CATALOG}")
    for c, sts in sorted(countries_map.items()):
        print(f"  {c} ({len(sts)}): {', '.join(sts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
