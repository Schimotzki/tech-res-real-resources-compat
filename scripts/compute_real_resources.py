#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
《Tech & Res × 真实资源储量&耕地》定量地质与水文模型计算引擎。

数学模型严格对齐《真实资源》原作者 Excel（铁矿/铜矿/铅矿/石油/耕地）：
1. 有效物理量：Q_eff = Q_raw * E
2. 品位/成色修正：G = clamp((grade / grade_ref) ** beta, g_min, g_max)
3. 综合地质经济因子：A = clamp(F * (G * D * M * T) ** 0.25, 0.25, 1.25)
4. 矿产双轨压缩（防多州大国过度稀释 & 防单州小国畸高）：
   - 国家资源池：R_country_raw = (sum Q_eff) ** alpha * A_bar
   - 州级独立分值：R_state_raw = (Q_eff ** alpha) * A
   - 混合权重（70% 国家池分配 + 30% 州独立规模），并统一由全球目标总量反解标定常数 K
5. 淡水模型（对齐《耕地资源数据.xlsx》州级连续面状资源模型）：
   - 先将 FAO AQUASTAT 各国总实际可再生水资源 (TARWR, km3/yr) 按州面积/气候径流深/河流特质拆分至各州，
     扣除高纬冰盖不可利用折减后，直接按州级幂律 R_water = K_w * (W_state_eff ** 0.42) * A_util 计算全图 676 州。

输出：
- datasets/01_*.csv ~ 07_*.csv（UTF-8 BOM，Excel 直接可读）
- analysis/computed_resources.json（供 build_compat_mod.py 消费）
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from _paths import rel_to_project  # noqa: E402
import build_compat_mod as bcm  # noqa: E402
import geological_data as gd  # noqa: E402
import hydrology_data as hd  # noqa: E402

PROJECT_ROOT = SCRIPT_DIR.parent
CATALOG_PATH = PROJECT_ROOT / "analysis" / "states_catalog.json"
ADJACENCY_PATH = PROJECT_ROOT / "analysis" / "state_adjacency.json"
DATASETS_OUT_DIR = PROJECT_ROOT / "datasets"
COMPUTED_JSON_PATH = PROJECT_ROOT / "analysis" / "computed_resources.json"

MINERAL_CONFIGS: dict[str, dict[str, Any]] = {
    "building_bauxite_mine": {
        "csv_name": "01_bauxite_real_data.csv",
        "unit": "Mt 干矿",
        "data": gd.BAUXITE_DEPOSITS,
        "alpha": 0.61,
        "F": 0.95,
        "grade_ref": 48.0,
        "beta": 0.25,
        "g_min": 0.75,
        "g_max": 1.20,
        "global_target": 16500.0,
        "min_level": 4,
        "mode": "late_undiscovered",
        "unlocking_tech": "bauxite_processing",
        "traits": [],
    },
    "building_uranium_mine": {
        "csv_name": "02_uranium_real_data.csv",
        "unit": "kt U",
        "data": gd.URANIUM_DEPOSITS,
        "alpha": 0.64,
        "F": 0.95,
        "grade_ref": 0.15,
        "beta": 0.20,
        "g_min": 0.72,
        "g_max": 1.50,
        "global_target": 6000.0,
        "min_level": 3,
        "mode": "late_undiscovered",
        "unlocking_tech": "verrier_modern_physics_tech",
        "traits": [],
    },
    "building_rare_earths_mine": {
        "csv_name": "03_rare_earths_real_data.csv",
        "unit": "Mt REO",
        "data": gd.RARE_EARTHS_DEPOSITS,
        "alpha": 0.57,
        "F": 0.95,
        "grade_ref": 3.0,
        "beta": 0.15,
        "g_min": 0.78,
        "g_max": 1.22,
        "global_target": 20000.0,
        "min_level": 4,
        "mode": "late_undiscovered",
        "unlocking_tech": "rare_earths",
        "ion_clay_override": True,
        "traits": [],
    },
    "building_natural_gas_rig": {
        "csv_name": "04_natural_gas_real_data.csv",
        "unit": "Tcm",
        "data": gd.NATURAL_GAS_DEPOSITS,
        "alpha": 0.61,
        "F": 0.95,
        "grade_ref": 1.0,
        "beta": 0.50,
        "g_min": 0.80,
        "g_max": 1.15,
        "global_target": 30000.0,
        "min_level": 4,
        "mode": "late_undiscovered",
        "unlocking_tech": "natural_gas_extraction",
        "traits": [],
    },
    "building_commonores_mine": {
        "csv_name": "05_commonores_real_data.csv",
        "unit": "加权标准化当量(Ni/Zn/Sn/Mn/Cr/Co/Hg)",
        "data": gd.COMMONORES_DEPOSITS,
        "alpha": 0.66,
        "F": 0.95,
        "grade_ref": 4.0,
        "beta": 0.10,
        "g_min": 0.82,
        "g_max": 1.18,
        "global_target": 30000.0,
        "min_level": 4,
        "mode": "early_commonores",
        "unlocking_tech": "shaft_mining",
        "traits": [],
    },
    "building_advancedores_mine": {
        "csv_name": "06_advancedores_real_data.csv",
        "unit": "加权标准化当量(Li/Ti/C/W/Mo/V/Nb/Sb/Zr)",
        "data": gd.ADVANCEDORES_DEPOSITS,
        "alpha": 0.60,
        "F": 0.95,
        "grade_ref": 1.5,
        "beta": 0.10,
        "g_min": 0.82,
        "g_max": 1.18,
        "global_target": 38000.0,
        "min_level": 4,
        "mode": "late_undiscovered",
        "unlocking_tech": "quartz_glass",
        "traits": [],
    },
}

# 高纬度永久冰盖 / 极端冻土地区固态冰川径流折减系数（液态可利用比例）
ARCTIC_ICE_LIQUID_FACTOR: dict[str, float] = {
    "STATE_GREENLAND": 0.15,
    "STATE_NUNAVUT": 0.25,
    "STATE_NORTHWEST_TERRITORIES": 0.45,
    "STATE_YUKON_TERRITORY": 0.55,
    "STATE_KOLYMA": 0.45,
    "STATE_YAKUTSK": 0.55,
    "STATE_NENETSIA": 0.55,
    "STATE_ALASKA": 0.60,
}


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def compute_single_mineral(
    rtype: str,
    cfg: dict[str, Any],
    states_catalog: dict[str, dict[str, Any]],
    hist_levels: dict[str, int],
) -> dict[str, Any]:
    records = cfg["data"]
    alpha = float(cfg["alpha"])
    F = float(cfg["F"])
    grade_ref = float(cfg["grade_ref"])
    beta = float(cfg["beta"])
    g_min = float(cfg["g_min"])
    g_max = float(cfg["g_max"])
    global_target = float(cfg["global_target"])
    min_lvl = int(cfg["min_level"])
    ion_override = bool(cfg.get("ion_clay_override", False))

    seen_states: set[str] = set()
    rows: list[dict[str, Any]] = []
    by_country: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for rec in records:
        st_key = rec["state"]
        if st_key not in states_catalog:
            raise RuntimeError(f"[{rtype}] 未知州名: {st_key}")
        if st_key in seen_states:
            raise RuntimeError(f"[{rtype}] 重复州记录: {st_key}")
        seen_states.add(st_key)

        cat = states_catalog[st_key]
        country = rec["country"]
        if country != cat["country"]:
            raise RuntimeError(
                f"[{rtype}] 州 {st_key} 国家不一致: data={country}, catalog={cat['country']}"
            )

        q_raw = float(rec["q"])
        e_val = float(rec["E"])
        q_eff = q_raw * e_val
        grade = float(rec["grade"])
        d_val = float(rec["D"])
        m_val = clamp(float(cat["m_arable"]), 0.70, 1.40)
        t_val = float(rec["T"])

        if ion_override and "离子吸附" in rec["deposit_type"]:
            g_val = 1.08
        else:
            g_val = clamp((grade / grade_ref) ** beta, g_min, g_max)

        a_val = clamp(F * ((g_val * d_val * m_val * t_val) ** 0.25), 0.25, 1.30)

        row = {
            "state_key": st_key,
            "state_zh": cat["name_zh"],
            "country": country,
            "q_raw": q_raw,
            "E": e_val,
            "q_eff": q_eff,
            "grade": grade,
            "G": g_val,
            "D": d_val,
            "M": m_val,
            "T": t_val,
            "A": a_val,
            "hist_1836": bool(rec.get("hist_1836", False)),
            "hist_building": int(hist_levels.get(st_key, 0)),
            "deposit_type": rec["deposit_type"],
            "source": rec["source"],
        }
        rows.append(row)
        by_country[country].append(row)

    for h_st, h_lvl in hist_levels.items():
        if h_st not in seen_states:
            raise RuntimeError(f"[{rtype}] 开局历史建筑州 {h_st} (lvl={h_lvl}) 未纳入地质数据库！")

    # 1) 国家资源池未标定分值
    country_pool_raw: dict[str, float] = {}
    for c_name, c_rows in by_country.items():
        q_c = sum(r["q_eff"] for r in c_rows)
        a_bar = sum(r["q_eff"] * r["A"] for r in c_rows) / q_c
        country_pool_raw[c_name] = (q_c ** alpha) * a_bar

    # 2) 双轨混合权重：70% 国家池均分（防省多虚高） + 30% 州级独立分值（防多州大国核心矿区被过度稀释）
    pool_sum = sum(country_pool_raw.values())
    state_standalone_scores = {r["state_key"]: (r["q_eff"] ** alpha) * r["A"] for r in rows}
    standalone_sum = sum(state_standalone_scores.values())

    raw_blended_by_state: dict[str, float] = {}
    for c_name, c_rows in by_country.items():
        weights = [(r["q_eff"] ** alpha) * r["A"] for r in c_rows]
        w_sum = sum(weights)
        c_pool_share = country_pool_raw[c_name] / pool_sum
        for r, w in zip(c_rows, weights):
            s_pool = c_pool_share * (w / w_sum)
            s_alone = state_standalone_scores[r["state_key"]] / standalone_sum
            raw_blended_by_state[r["state_key"]] = 0.70 * s_pool + 0.30 * s_alone

    # 反解等价全局标定常数 K（使 sum(K * raw_blended) == global_target）
    K = global_target / sum(raw_blended_by_state.values())

    for c_name, c_rows in by_country.items():
        c_total_est = sum(K * raw_blended_by_state[r["state_key"]] for r in c_rows)
        for r in c_rows:
            unrounded = K * raw_blended_by_state[r["state_key"]]
            floor_lvl = max(min_lvl, r["hist_building"])
            final_lvl = max(int(round(unrounded)), floor_lvl)

            if cfg["mode"] == "early_commonores":
                if r["hist_1836"]:
                    disc = max(int(round(final_lvl * 0.45)), r["hist_building"], 1)
                else:
                    disc = max(int(round(final_lvl * 0.15)), r["hist_building"])
                disc = min(disc, final_lvl)
            else:
                disc = 0

            r["country_pool"] = round(c_total_est, 2)
            r["unrounded"] = round(unrounded, 2)
            r["final_total"] = final_lvl
            r["discovered"] = disc
            r["undiscovered"] = final_lvl - disc

    rows_sorted = sorted(rows, key=lambda x: (-x["final_total"], -x["q_eff"], x["state_key"]))
    trait_assignments: dict[str, list[str]] = defaultdict(list)

    csv_fp = DATASETS_OUT_DIR / cfg["csv_name"]
    csv_fp.parent.mkdir(parents=True, exist_ok=True)
    with csv_fp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "州Key", "州中文名", "国家/地区", f"原始储量({cfg['unit']})", "矿床可采权重E",
            "有效Q_eff", "品位/成色(%)", "品位因子G", "开采条件D", "经济交通M", "时代因子T",
            "综合系数A", "国家总预算", "州未取整结果", "最终总等级", "开局已发现", "未发现",
            "开局历史建筑", "矿床类型", "权威数据来源",
        ])
        for r in rows_sorted:
            writer.writerow([
                r["state_key"], r["state_zh"], r["country"],
                round(r["q_raw"], 4), round(r["E"], 3), round(r["q_eff"], 4),
                r["grade"], round(r["G"], 4), round(r["D"], 3), round(r["M"], 3), round(r["T"], 3),
                round(r["A"], 4), r["country_pool"], r["unrounded"],
                r["final_total"], r["discovered"], r["undiscovered"],
                r["hist_building"], r["deposit_type"], r["source"],
            ])

    country_totals: dict[str, int] = defaultdict(int)
    for r in rows_sorted:
        country_totals[r["country"]] += r["final_total"]
    top_countries = sorted(country_totals.items(), key=lambda x: (-x[1], x[0]))[:10]

    return {
        "building": rtype,
        "unlocking_tech": cfg["unlocking_tech"],
        "formula": f"R_state = K * (0.70 * Pool_country_share + 0.30 * State_standalone_share), alpha={alpha}",
        "K": round(K, 4),
        "alpha": alpha,
        "state_count": len(rows_sorted),
        "country_count": len(by_country),
        "total_levels": sum(r["final_total"] for r in rows_sorted),
        "total_discovered": sum(r["discovered"] for r in rows_sorted),
        "total_undiscovered": sum(r["undiscovered"] for r in rows_sorted),
        "top_10_countries": [{"country": c, "levels": v} for c, v in top_countries],
        "top_10_states": [
            {
                "state": r["state_key"],
                "name_zh": r["state_zh"],
                "country": r["country"],
                "levels": r["final_total"],
                "q_eff": round(r["q_eff"], 2),
            }
            for r in rows_sorted[:10]
        ],
        "trait_states": dict(trait_assignments),
        "state_values": {
            r["state_key"]: {
                "discovered": r["discovered"],
                "undiscovered": r["undiscovered"],
                "total": r["final_total"],
            }
            for r in rows_sorted
        },
        "csv_file": rel_to_project(csv_fp),
    }


def compute_freshwater(
    states_catalog: dict[str, dict[str, Any]],
    adjacency: dict[str, list[str]],
) -> dict[str, Any]:
    """
    物理水文水厂模型（v2.3.0）：
    1. 彻底剥离“水电地形特质”与“降水气候带”的错误绑定（水电特质仅保留原 116 州，不再充当降雨量）；
    2. 按 5 档物理径流深 (mm/yr) 结合陆地邻域克制平滑计算本地产水，并以 FAO TARWR 进行 [0.65, 1.45] 软校准（消除国界悬崖）；
    3. 叠加“世界大型淡水湖共享水池”与“主要大河干流客水”（含贝加尔湖东西岸对称、五大湖、东非大湖、尼罗河、色楞格河等）；
    4. 乘以高纬冰盖液态系数 E_ice 得 W_eff = max(0.05, (W_local + W_lake + W_river) * E_ice)；
    5. 以幂律 R_water = max(2, round(K_w * (W_eff ^ 0.40) * A_util)) 对齐全球目标 32,000。
    """
    hd.validate_hydrology_keys(set(states_catalog.keys()))

    # 第 1 步：确定 676 州物理气候带与基础径流深
    base_clim: dict[str, str] = {}
    base_runoff: dict[str, float] = {}
    for sk, cat in states_catalog.items():
        cl = hd.resolve_base_climate(sk, cat)
        base_clim[sk] = cl
        base_runoff[sk] = hd.RUNOFF_MM_BY_CLIMATE[cl]

    # 第 2 步：对相邻陆地州执行 1 轮克制空间平滑（比值 <= 3.5 的同域邻州温和过渡，保留高山雨影突变）
    eff_runoff: dict[str, float] = {}
    for sk in states_catalog:
        r0 = base_runoff[sk]
        nbr_vals = []
        for nb in adjacency.get(sk, []):
            rn = base_runoff.get(nb)
            if rn is None:
                continue
            ratio = max(r0, rn) / max(min(r0, rn), 1.0)
            if ratio <= 3.5:
                nbr_vals.append(rn)
        if nbr_vals:
            eff_runoff[sk] = 0.85 * r0 + 0.15 * (sum(nbr_vals) / len(nbr_vals))
        else:
            eff_runoff[sk] = r0

    by_country: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for sk, cat in sorted(states_catalog.items()):
        by_country[cat["country"]].append(cat)

    alpha_state = 0.40
    global_target = 32000.0
    state_rows: list[dict[str, Any]] = []

    # 第 3 步：按国家汇总物理本地产水并施加 FAO TARWR 软校准 [0.65, 1.45]
    for c_name, c_states in sorted(by_country.items()):
        phys_list: list[float] = []
        for st in c_states:
            sk = st["state_key"]
            area = max(float(st["area_km2"]), 100.0)
            # 轻度尺度收敛面积权 (area^0.78 * 150000^0.22)，避免微型城邦与超巨型行政区两极过度拉扯
            w_phys = (area ** 0.78) * (150000.0 ** 0.22) * eff_runoff[sk] * 1e-6
            phys_list.append(w_phys)

        phys_sum = max(sum(phys_list), 0.05)
        if c_name in gd.FAO_WATER_TRWR_KM3:
            tarwr = float(gd.FAO_WATER_TRWR_KM3[c_name])
            cal_factor = clamp(tarwr / phys_sum, 0.65, 1.45)
            src_tag = "FAO AQUASTAT + 物理水文"
        else:
            tarwr = round(phys_sum, 2)
            cal_factor = 1.0
            src_tag = "物理水文径流模型"

        for st, w_phys in zip(c_states, phys_list):
            sk = st["state_key"]
            w_local = w_phys * cal_factor
            w_lake, lake_names = hd.compute_state_lake_km3(sk)
            w_river, river_names = hd.compute_state_river_km3(sk, st)
            e_ice = ARCTIC_ICE_LIQUID_FACTOR.get(sk, 1.0)
            w_eff = max((w_local + w_lake + w_river) * e_ice, 0.05)
            a_util = clamp(float(st["m_arable"]) ** 0.25, 0.85, 1.15)
            raw_score = (w_eff ** alpha_state) * a_util

            water_tags = [f"湖:{n}" for n in lake_names] + [f"河:{n}" for n in river_names]
            state_rows.append(
                {
                    "state_key": sk,
                    "state_zh": st["name_zh"],
                    "country": c_name,
                    "country_tarwr_km3": round(tarwr, 2),
                    "country_cal": round(cal_factor, 4),
                    "area_km2": st["area_km2"],
                    "phys_climate": base_clim[sk],
                    "phys_climate_zh": hd.CLIMATE_LABEL_ZH[base_clim[sk]],
                    "runoff_mm": round(eff_runoff[sk], 1),
                    "w_local_km3": round(w_local, 3),
                    "w_lake_km3": round(w_lake, 3),
                    "w_river_km3": round(w_river, 3),
                    "e_ice": e_ice,
                    "w_eff_km3": round(w_eff, 3),
                    "a_util": round(a_util, 4),
                    "raw_score": raw_score,
                    "water_tags": " ; ".join(water_tags) if water_tags else "-",
                    "hydro_trait": (
                        "state_trait_hydroelectric_water_deposits"
                        if st["water_climate"] == "hydroelectric"
                        else ""
                    ),
                    "source": src_tag,
                }
            )

    K_w = global_target / sum(r["raw_score"] for r in state_rows)

    for r in state_rows:
        unrounded = K_w * r["raw_score"]
        final_lvl = max(2, int(round(unrounded)))
        r["unrounded"] = round(unrounded, 2)
        r["final_total"] = final_lvl

    rows_sorted = sorted(state_rows, key=lambda x: (-x["final_total"], -x["w_eff_km3"], x["state_key"]))

    csv_fp = DATASETS_OUT_DIR / "07_freshwater_real_data.csv"
    with csv_fp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "州Key", "州中文名", "国家/地区", "国家TARWR(km3/yr)", "国家校准系数λ",
            "州面积(km2)", "物理气候带", "有效径流深(mm/yr)", "本地产水W_local(km3/yr)",
            "大湖共享W_lake(km3/yr)", "大河客水W_river(km3/yr)", "冰川液态系数E_ice",
            "有效总淡水W_eff(km3/yr)", "利用因子A_util", "州未取整结果", "最终水厂上限",
            "主要湖河标注", "水电特质", "数据来源",
        ])
        for r in rows_sorted:
            writer.writerow([
                r["state_key"], r["state_zh"], r["country"], r["country_tarwr_km3"],
                r["country_cal"], r["area_km2"], r["phys_climate_zh"], r["runoff_mm"],
                r["w_local_km3"], r["w_lake_km3"], r["w_river_km3"], r["e_ice"],
                r["w_eff_km3"], r["a_util"], r["unrounded"], r["final_total"],
                r["water_tags"], r["hydro_trait"], r["source"],
            ])

    country_totals: dict[str, int] = defaultdict(int)
    for r in rows_sorted:
        country_totals[r["country"]] += r["final_total"]
    top_countries = sorted(country_totals.items(), key=lambda x: (-x[1], x[0]))[:10]

    hydro_states = sorted(r["state_key"] for r in rows_sorted if r["hydro_trait"])

    return {
        "building": "building_water_plant",
        "unlocking_tech": "enclosure",
        "formula": f"R_water_state = {K_w:.4f} * (((W_local + W_lake + W_river) * E_ice)^{alpha_state}) * A_util",
        "K": round(K_w, 6),
        "alpha": alpha_state,
        "global_target": int(global_target),
        "state_count": len(rows_sorted),
        "country_count": len(by_country),
        "total_levels": sum(r["final_total"] for r in rows_sorted),
        "top_10_countries": [{"country": c, "levels": v} for c, v in top_countries],
        "top_10_states": [
            {
                "state": r["state_key"],
                "name_zh": r["state_zh"],
                "country": r["country"],
                "levels": r["final_total"],
                "w_eff_km3": r["w_eff_km3"],
            }
            for r in rows_sorted[:10]
        ],
        "hydroelectric_states": hydro_states,
        "state_values": {r["state_key"]: r["final_total"] for r in rows_sorted},
        "csv_file": rel_to_project(csv_fp),
    }


def main() -> int:
    if not CATALOG_PATH.exists():
        print("[ERROR] 未找到 states_catalog.json，请先运行 extract_states_catalog.py", file=sys.stderr)
        return 1

    catalog_data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    states_catalog = catalog_data["states"]
    adjacency = json.loads(ADJACENCY_PATH.read_text(encoding="utf-8")) if ADJACENCY_PATH.exists() else {}
    hist_all = bcm.load_tr_history_buildings(bcm.CONFIG["tech_res_dir"])

    results: dict[str, Any] = {"minerals": {}, "freshwater": {}}

    for rtype, cfg in MINERAL_CONFIGS.items():
        results["minerals"][rtype] = compute_single_mineral(
            rtype, cfg, states_catalog, hist_all.get(rtype, {})
        )

    results["freshwater"] = compute_freshwater(states_catalog, adjacency)

    COMPUTED_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    COMPUTED_JSON_PATH.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("========================================================================")
    print("非线性地质与水文定量模型计算完成！各资源汇总：")
    for rtype, res in results["minerals"].items():
        top_c_str = ", ".join(f"{x['country']}({x['levels']})" for x in res["top_10_countries"][:5])
        top_s_str = ", ".join(f"{x['name_zh']}({x['levels']})" for x in res["top_10_states"][:5])
        print(
            f"  [{rtype}] 州数={res['state_count']}, 总等级={res['total_levels']} "
            f"(已发现={res['total_discovered']}, 未发现={res['total_undiscovered']})\n"
            f"    Top5国家: {top_c_str}\n"
            f"    Top5省份: {top_s_str}"
        )
    fw = results["freshwater"]
    top_fw_c = ", ".join(f"{x['country']}({x['levels']})" for x in fw["top_10_countries"][:5])
    top_fw_s = ", ".join(f"{x['name_zh']}({x['levels']})" for x in fw["top_10_states"][:5])
    print(
        f"  [building_water_plant] 州数={fw['state_count']}, 总等级={fw['total_levels']} | "
        f"K={fw['K']}, α={fw['alpha']}\n"
        f"    Top5国家: {top_fw_c}\n"
        f"    Top5省份: {top_fw_s}"
    )
    print(f"已输出 7 份 CSV 至 {DATASETS_OUT_DIR}")
    print(f"已输出 JSON 至 {COMPUTED_JSON_PATH}")
    print("========================================================================")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
