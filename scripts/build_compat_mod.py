#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Victoria 3 (1.15) 独立兼容补丁自动生成脚本（定量地质水文模型版）：
《Tech & Res × 真实资源储量&耕地》

功能说明：
1. 严格只读读取两个源模组目录及定量计算产物 `analysis/computed_resources.json`。
2. 保留《真实资源储量&耕地》对原版矿产、耕地、林渔鲸、石油、橡胶的全部真实储量（零漂移）。
3. 保留《真实资源》的铜矿分布，仅对 Tech & Res 开局历史预建铜矿不足的 5 个州做最小保底。
4. 将 compute_real_resources.py 按原作者公式 + 全球权威资料重算的 6 种 Tech & Res 新矿产
   写入 `map_data/state_regions/*.txt` 的 `resource = { ... }`，绑定原版勘探与科技前置。
5. 将按 FAO AQUASTAT 全球水资源重算的 676 州 `building_water_plant` 上限写入 `capped_resources`，
   并将 `bg_water_farms` 显式锁定为 `discoverable_resource = no`。
6. 覆写 Tech & Res 全部 34 个 `*_add_deposits` effect：彻底清除 `change_resource_potential`，
   并将 12 个后期富矿特质的州清单同步更新为真实世界级产区州。
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
from _paths import (  # noqa: E402
    rel_to_project,
    resolve_real_res_dir,
    resolve_tech_res_dir,
)
import analyze_mods as am  # noqa: E402

CONFIG: dict[str, Any] = {
    "tech_res_dir": resolve_tech_res_dir(),
    "real_res_dir": resolve_real_res_dir(),
    "computed_json_path": PROJECT_ROOT / "analysis" / "computed_resources.json",
    "output_mod_dir": PROJECT_ROOT / "mod",
    "summary_json_path": PROJECT_ROOT / "analysis" / "build_summary.json",
    "thumbnail_src": PROJECT_ROOT / "assets" / "thumbnail.png",
    # Steam 创意工坊 ID: 3850637387 (https://steamcommunity.com/sharedfiles/filedetails/?id=3850637387)
    "metadata": {
        "name": "[1.15] Tech&Res-真实资源兼容包",
        "id": "ztr.real.resources.compat",
        "version": "2.4.1",
        "supported_game_version": "1.15.*",
        "short_description": (
            "Compatibility patch integrating Tech & Res new minerals, natural gas, and freshwater "
            "into Explorable Real-World Resources using USGS/IAEA/EI/FAO quantitative datasets, "
            "the original nonlinear geological formula, and customizable game rules."
        ),
        "tags": ["Economy And Buildings", "Map", "Technologies", "Gameplay", "1.15"],
    },
}

# v2.2 起彻底移除 6 种矿产的富矿特质（品质/开采条件已折算入储量与游戏规模经济）
EFFECT_TO_LATE_TRAIT: dict[str, tuple[str, str]] = {}

# 1.15.3 静态体检修复：补回 ERWR 中误删且影响原版触发器/风味的州特质
UPSTREAM_TRAIT_RESTORATIONS: dict[str, list[str]] = {
    # P1-2: 补回原版黄河特质，修复 1.15.3 on_river 触发器在直隶/山东失效
    "STATE_ZHILI": ["state_trait_yellow_river"],
    "STATE_SHANDONG": ["state_trait_yellow_river"],
    # P1-3: 补回南美 10 州被无替代清空的 16 条原版地形与农业风味特质
    "STATE_JUJUY": ["state_trait_gran_chaco"],
    "STATE_ALTO_PARAGUAY": ["state_trait_gran_chaco"],
    "STATE_SANTA_CATARINA": ["state_trait_terra_roxa"],
    "STATE_SAO_PAULO": ["state_trait_mata_atlantica", "state_trait_terra_roxa"],
    "STATE_BAHIA": ["state_trait_mata_atlantica", "state_trait_reconcavo", "state_trait_sertao"],
    "STATE_RIO_GRANDE_DO_NORTE": ["state_trait_mata_atlantica", "state_trait_sertao"],
    "STATE_CEARA": ["state_trait_sertao"],
    "STATE_PIAUI": ["state_trait_sertao"],
    "STATE_PARAIBA": ["state_trait_mata_atlantica", "state_trait_sertao"],
    "STATE_PERNAMBUCO": ["state_trait_mata_atlantica", "state_trait_sertao"],
}


# ===========================================================================
# 文本级无损定位工具
# ===========================================================================
def find_matching_brace(text: str, open_idx: int) -> int:
    n = len(text)
    depth = 0
    i = open_idx
    in_quote = False
    while i < n:
        ch = text[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_quote = True
            i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError(f"Unclosed brace starting at index {open_idx}")


def find_top_level_blocks(text: str) -> list[tuple[str, int, int, int]]:
    blocks: list[tuple[str, int, int, int]] = []
    n = len(text)
    i = 0
    depth = 0
    in_quote = False

    while i < n:
        ch = text[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_quote = True
            i += 1
            continue
        if ch == "{":
            depth += 1
            i += 1
            continue
        if ch == "}":
            depth = max(0, depth - 1)
            i += 1
            continue

        if depth == 0 and (ch.isalpha() or ch in ("_", "@")):
            m = re.match(r"([A-Za-z0-9_:@.\-]+)\s*=\s*\{", text[i:])
            if m:
                raw_key = m.group(1)
                open_idx = i + m.end() - 1
                close_idx = find_matching_brace(text, open_idx)
                blocks.append((raw_key, i, open_idx, close_idx))
                i = close_idx + 1
                continue
            m_simple = re.match(r"[A-Za-z0-9_:@.\-]+\s*(?:\?=|>=|<=|!=|=|>|<)\s*", text[i:])
            if m_simple:
                i += m_simple.end()
                continue
        i += 1
    return blocks


def find_direct_child_block(inner_text: str, target_key: str) -> tuple[int, int, int] | None:
    n = len(inner_text)
    i = 0
    depth = 0
    in_quote = False

    while i < n:
        ch = inner_text[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == "#":
            while i < n and inner_text[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_quote = True
            i += 1
            continue
        if ch == "{":
            depth += 1
            i += 1
            continue
        if ch == "}":
            depth = max(0, depth - 1)
            i += 1
            continue

        if depth == 0 and (ch.isalpha() or ch == "_"):
            m = re.match(r"([A-Za-z0-9_:]+)\s*=\s*\{", inner_text[i:])
            if m:
                key = m.group(1)
                open_idx = i + m.end() - 1
                close_idx = find_matching_brace(inner_text, open_idx)
                if key == target_key:
                    return (i, open_idx, close_idx)
                i = close_idx + 1
                continue
            m_word = re.match(r"[A-Za-z0-9_:]+", inner_text[i:])
            if m_word:
                i += m_word.end()
                continue
        i += 1
    return None


def find_direct_child_scalar_line_end(inner_text: str, target_key: str) -> int | None:
    n = len(inner_text)
    i = 0
    depth = 0
    in_quote = False

    while i < n:
        ch = inner_text[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == "#":
            while i < n and inner_text[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_quote = True
            i += 1
            continue
        if ch == "{":
            depth += 1
            i += 1
            continue
        if ch == "}":
            depth = max(0, depth - 1)
            i += 1
            continue

        if depth == 0 and (ch.isalpha() or ch == "_"):
            m = re.match(r"([A-Za-z0-9_:]+)\s*=\s*([^\{\n]+)", inner_text[i:])
            if m and m.group(1) == target_key:
                nl = inner_text.find("\n", i + m.end())
                return (nl + 1) if nl != -1 else (i + m.end())
            m_word = re.match(r"[A-Za-z0-9_:]+", inner_text[i:])
            if m_word:
                i += m_word.end()
                continue
        i += 1
    return None


# ===========================================================================
# 数据读取辅助函数（被 compute_real_resources.py 共同引用）
# ===========================================================================
def load_tr_history_buildings(tr_dir: Path) -> dict[str, dict[str, int]]:
    hist_levels: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    bld_hist_dir = tr_dir / "common" / "history" / "buildings"
    if not bld_hist_dir.exists():
        return {}
    for fp in sorted(bld_hist_dir.glob("*.txt")):
        blk, w = am.parse_pdx_file(fp)
        if w:
            raise RuntimeError(f"解析历史建筑文件警告 ({fp}): {w}")
        b_root = blk.get_first("BUILDINGS")
        if not isinstance(b_root, am.PdxBlock):
            continue
        for st_k, _, st_b in b_root.pairs:
            if not isinstance(st_b, am.PdxBlock):
                continue
            st_name = st_k[2:] if st_k.startswith("s:") else st_k
            for _, _, reg_b in st_b.pairs:
                if not isinstance(reg_b, am.PdxBlock):
                    continue
                for cb in reg_b.get_all("create_building"):
                    if not isinstance(cb, am.PdxBlock):
                        continue
                    btype = cb.get_first("building")
                    if not isinstance(btype, str):
                        continue
                    lvl = 0
                    ao = cb.get_first("add_ownership")
                    if isinstance(ao, am.PdxBlock):
                        for _, _, ov in ao.pairs:
                            if isinstance(ov, am.PdxBlock):
                                lnum = am.to_number(ov.get_first("levels"))
                                if lnum is not None:
                                    lvl += int(lnum)
                    if lvl > 0:
                        hist_levels[btype][st_name] += lvl
    return {bt: dict(smap) for bt, smap in hist_levels.items()}


def load_tr_deposit_effect_names(tr_dir: Path) -> list[str]:
    fp = tr_dir / "common" / "scripted_effects" / "ztr_resource_creation_scripts.txt"
    blk, w = am.parse_pdx_file(fp)
    if w:
        raise RuntimeError(f"解析 {fp} 失败: {w} 个括号警告")
    names: list[str] = []
    for eff_name, _, eff_blk in blk.pairs:
        if not isinstance(eff_blk, am.PdxBlock):
            continue
        if eff_name in ("create_tech_and_res_resource_deposits", "ztr_great_terroir_add"):
            continue
        if eff_blk.get_all("every_state_region"):
            names.append(eff_name)
    return names


# ===========================================================================
# Mod 文件生成器
# ===========================================================================
def build_metadata(out_dir: Path) -> None:
    meta_path = out_dir / ".metadata" / "metadata.json"
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_obj = {
        "name": CONFIG["metadata"]["name"],
        "id": CONFIG["metadata"]["id"],
        "version": CONFIG["metadata"]["version"],
        "picture": "thumbnail.png",
        "supported_game_version": CONFIG["metadata"]["supported_game_version"],
        "short_description": CONFIG["metadata"]["short_description"],
        "tags": CONFIG["metadata"]["tags"],
        "relationships": [
            {
                "rel_type": "dependency",
                "id": "tech.res",
                "display_name": "[1.15] Tech & Res",
                "resource_type": "mod",
                "version": "*",
            }
        ],
        "game_custom_data": {"multiplayer_synchronized": True},
    }
    meta_path.write_text(json.dumps(meta_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    thumb_src: Path = CONFIG["thumbnail_src"]
    if not thumb_src.exists():
        raise FileNotFoundError(f"缺少模组封面图: {thumb_src}")
    shutil.copy2(thumb_src, out_dir / "thumbnail.png")


def build_building_groups(rr_dir: Path, tr_dir: Path, out_dir: Path) -> None:
    rr_bg_text = (rr_dir / "common" / "building_groups" / "joi_building_groups.txt").read_text(
        encoding="utf-8-sig"
    ).strip()

    tr_bg_blk, _ = am.parse_pdx_file(tr_dir / "common" / "building_groups" / "ztr_building_groups.txt")
    if not isinstance(tr_bg_blk.get_first("bg_water_farms"), am.PdxBlock):
        raise RuntimeError("未在 Tech & Res 中找到 bg_water_farms")

    lines = [
        "# Tech & Res x 真实资源储量&耕地 兼容补丁：建筑组修复",
        "# 1. 确保 bg_mining 保持全矿可探索（与加载顺序无关）",
        rr_bg_text,
        "",
        "# 2. 淡水厂 (bg_water_farms) 继承 bg_mining，必须显式关闭可探索属性，改为固定上限",
        "REPLACE_OR_CREATE:bg_water_farms = {",
        "\tparent_group = bg_mining",
        "\tcategory = rural",
        "\tdefault_building = building_water_plant",
        "\tcapped_by_resources = yes",
        "\tdiscoverable_resource = no",
        "}",
        "",
        "# 3. 铀矿 (bg_uranium_mining) 移除 always_possible = yes，纳入按州储量勘探机制",
        "REPLACE_OR_CREATE:bg_uranium_mining = {",
        "\tcategory = rural",
        "\tparent_group = bg_mining",
        "\tcapped_by_resources = yes",
        "\tdiscoverable_resource = yes",
        "\teconomy_of_scale = yes",
        "\tdefault_building = building_uranium_mine",
        "\tlens = mine",
        "\tcash_reserves_max = 25000",
        "\turbanization = 10",
        "\tinfrastructure_usage_per_level = 2",
        "\tshould_auto_expand = {",
        "\t\tdefault_auto_expand_rule = yes",
        "\t}",
        "\teconomy_of_scale_ai_factor = 2.0",
        "\tcan_use_slaves = yes",
        "}",
        "",
    ]
    out_fp = out_dir / "common" / "building_groups" / "ztr_rr_building_groups.txt"
    out_fp.parent.mkdir(parents=True, exist_ok=True)
    out_fp.write_text("\n".join(lines), encoding="utf-8-sig", newline="\n")


def build_resource_creation_overrides(
    effect_names: list[str],
    computed_data: dict[str, Any],
    out_dir: Path,
) -> dict[str, int]:
    """
    覆写 Tech & Res 全部 34 个 *_add_deposits：
    - 彻底移除所有 change_resource_potential 与冗余矿产富矿特质（储量全权交给 map_data/state_regions）。
    """
    if len(effect_names) != 34:
        raise RuntimeError(f"预期 Tech & Res 应有 34 个 deposit effect，实际解析到 {len(effect_names)} 个")

    lines = [
        "# Tech & Res x 真实资源储量&耕地 兼容补丁：覆写动态储量注入脚本",
        "# 说明：所有矿产与水厂上限已按《真实资源》非线性地质/水文模型重算并写入 map_data/state_regions/*.txt，",
        "# 品质、开采条件与规模差异已完整折算入储量上限及 Vic3 规模经济，v2.2 起彻底移除冗余矿产富矿特质。",
        "",
    ]

    emptied_count = 0
    trait_only_count = 0

    for ename in effect_names:
        if ename in EFFECT_TO_LATE_TRAIT:
            rtype, trait_name = EFFECT_TO_LATE_TRAIT[ename]
            states = computed_data["minerals"][rtype]["trait_states"].get(trait_name, [])
            if states:
                trait_only_count += 1
                lines.append(f"REPLACE_OR_CREATE:{ename} = {{")
                lines.append("\tevery_state_region = {")
                lines.append("\t\tlimit = {")
                lines.append("\t\t\tOR = {")
                for st in sorted(states):
                    lines.append(f"\t\t\t\tthis = s:{st}")
                lines.append("\t\t\t}")
                lines.append("\t\t}")
                lines.append(f"\t\tadd_state_trait = {trait_name}")
                lines.append("\t}")
                lines.append("}")
                lines.append("")
                continue
        emptied_count += 1
        lines.append(f"REPLACE_OR_CREATE:{ename} = {{ }}")

    lines.append("")
    out_fp = out_dir / "common" / "scripted_effects" / "ztr_rr_resource_creation.txt"
    out_fp.parent.mkdir(parents=True, exist_ok=True)
    out_fp.write_text("\n".join(lines), encoding="utf-8-sig", newline="\n")
    return {
        "total_overridden_effects": len(effect_names),
        "emptied_effects": emptied_count,
        "trait_only_effects": trait_only_count,
    }


def build_merged_defines(tr_dir: Path, rr_dir: Path, out_dir: Path) -> dict[str, Any]:
    tr_text = (tr_dir / "common" / "defines" / "ztr_defines.txt").read_text(encoding="utf-8-sig")
    rr_text = (rr_dir / "common" / "defines" / "joi_defines.txt").read_text(encoding="utf-8-sig")

    tr_blk, _ = am.parse_pdx_file(tr_dir / "common" / "defines" / "ztr_defines.txt")

    tr_keys_by_sec: dict[str, set[str]] = defaultdict(set)
    for sec_k, _, sec_v in tr_blk.pairs:
        if sec_k.startswith("@") or not isinstance(sec_v, am.PdxBlock):
            continue
        for item_k, _, _ in sec_v.pairs:
            tr_keys_by_sec[sec_k].add(item_k)

    rr_blocks = find_top_level_blocks(rr_text)
    extra_lines_by_sec: dict[str, list[str]] = defaultdict(list)
    merged_keys_summary: dict[str, list[str]] = defaultdict(list)

    for sec_name, _, open_idx, close_idx in rr_blocks:
        sec_inner = rr_text[open_idx + 1 : close_idx]
        for raw_line in sec_inner.splitlines():
            code = raw_line.split("#", 1)[0].strip()
            if not code:
                continue
            m = re.match(r"^([A-Za-z0-9_]+)\s*=", code)
            if not m:
                continue
            item_key = m.group(1)
            if item_key not in tr_keys_by_sec.get(sec_name, set()):
                extra_lines_by_sec[sec_name].append("\t" + raw_line.strip())
                merged_keys_summary[sec_name].append(item_key)

    out_text = tr_text.replace("\r\n", "\n").rstrip() + "\n"
    for sec_name in ("NEconomy", "NPops"):
        extras = extra_lines_by_sec.get(sec_name, [])
        if not extras:
            continue
        tr_blocks = find_top_level_blocks(out_text)
        matched = [b for b in tr_blocks if b[0] == sec_name]
        if not matched:
            raise RuntimeError(f"在 ztr_defines.txt 中未找到 {sec_name} 块")
        _, _, _, close_idx = matched[0]
        inject_str = "\n\t# --- Merged from Explorable Real-World Resources ---\n" + "\n".join(extras) + "\n"
        out_text = out_text[:close_idx] + inject_str + out_text[close_idx:]

    if extra_lines_by_sec.get("NMilitary"):
        mil_lines = [
            "",
            "# --- Merged from Explorable Real-World Resources ---",
            "NMilitary = {",
            *extra_lines_by_sec["NMilitary"],
            "}",
            "",
        ]
        out_text += "\n".join(mil_lines)

    out_fp = out_dir / "common" / "defines" / "ztr_rr_defines.txt"
    out_fp.parent.mkdir(parents=True, exist_ok=True)
    out_fp.write_text(out_text, encoding="utf-8-sig", newline="\n")
    return {sec: keys for sec, keys in merged_keys_summary.items()}


# 真实资源使用自定义键 state_trait_anatolia_plateau 取代原版 state_trait_anatolian_plateau
RENEWABLE_TRAIT_KEY_ALIASES: dict[str, str] = {
    "state_trait_anatolian_plateau": "state_trait_anatolia_plateau",
}


def build_renewable_state_traits_fix(tr_dir: Path, rr_dir: Path, out_dir: Path) -> list[str]:
    rr_replaced: set[str] = set()
    for fp in sorted((rr_dir / "common" / "state_traits").glob("*.txt")):
        blk, _ = am.parse_pdx_file(fp)
        for raw_k, _, _ in blk.pairs:
            prefix, clean_k = am.split_prefix_key(raw_k)
            if prefix == "REPLACE_OR_CREATE":
                rr_replaced.add(clean_k)

    tr_ren_fp = tr_dir / "common" / "state_traits" / "ztr_renewable_state_traits.txt"
    tr_ren_text = tr_ren_fp.read_text(encoding="utf-8-sig")
    tr_blocks = find_top_level_blocks(tr_ren_text)

    fixed_names: list[str] = []
    out_chunks = [
        "# Tech & Res x 真实资源储量&耕地 兼容补丁：可再生能源州特质修复",
        "# 保证以下在《真实资源》中使用 REPLACE_OR_CREATE 重建的特质仍保留 Tech & Res 的可再生能源加成。",
        "",
    ]

    for raw_k, start_idx, _, close_idx in tr_blocks:
        prefix, clean_k = am.split_prefix_key(raw_k)
        if prefix != "INJECT":
            continue
        snippet = tr_ren_text[start_idx : close_idx + 1].replace("\r\n", "\n")
        if clean_k in rr_replaced and clean_k not in fixed_names:
            fixed_names.append(clean_k)
            out_chunks.append(snippet)
            out_chunks.append("")
        elif clean_k in RENEWABLE_TRAIT_KEY_ALIASES:
            alias_k = RENEWABLE_TRAIT_KEY_ALIASES[clean_k]
            if alias_k in rr_replaced and alias_k not in fixed_names:
                fixed_names.append(alias_k)
                out_chunks.append(snippet.replace(f"INJECT:{clean_k}", f"INJECT:{alias_k}", 1))
                out_chunks.append("")

    out_fp = out_dir / "common" / "state_traits" / "ztr_rr_renewable_traits_fix.txt"
    out_fp.parent.mkdir(parents=True, exist_ok=True)
    out_fp.write_text("\n".join(out_chunks), encoding="utf-8-sig", newline="\n")
    return fixed_names


def build_game_rules_and_mechanics(out_dir: Path) -> list[str]:
    """
    生成 v2.4.1 三条游戏规则及配套动态脚本：
    1. common/game_rules/ztr_rr_game_rules.txt
    2. common/static_modifiers/ztr_rr_modifiers.txt
    3. common/scripted_effects/ztr_rr_game_rule_effects.txt
    4. common/on_actions/ztr_rr_on_actions.txt
    """
    written: list[str] = []

    # 1) 游戏规则定义
    game_rules_text = """# Tech & Res x 真实资源储量&耕地 兼容补丁（v2.4.1）：游戏规则

# 规则 1：新矿产勘探与 AI 供应链模式
ztr_rr_discovery_mode = {
\tdefault = ztr_rr_discovery_global_diffusion

\tztr_rr_discovery_global_diffusion = {
\t}

\tztr_rr_discovery_instant_global = {
\t}

\tztr_rr_discovery_strict_vanilla = {
\t}
}

# 规则 2：矿产分布与游戏性保底
ztr_rr_resource_balance = {
\tdefault = ztr_rr_balance_realistic

\tztr_rr_balance_realistic = {
\t}

\tztr_rr_balance_industrial_floor = {
\t}
}

# 规则 3：矿产飞地移民倾斜
ztr_rr_enclave_migration = {
\tdefault = ztr_rr_enclave_migration_on

\tztr_rr_enclave_migration_on = {
\t}

\tztr_rr_enclave_migration_off = {
\t}
}
"""
    gr_fp = out_dir / "common" / "game_rules" / "ztr_rr_game_rules.txt"
    gr_fp.parent.mkdir(parents=True, exist_ok=True)
    gr_fp.write_text(game_rules_text, encoding="utf-8-sig", newline="\n")
    written.append("common/game_rules/ztr_rr_game_rules.txt")

    # 2) 静态修正：低人口矿产飞地移民倾斜
    modifiers_text = """# Tech & Res x 真实资源储量&耕地 兼容补丁（v2.4.1）：矿产飞地移民倾斜修正

ztr_rr_mineral_enclave_migration_mod = {
\ticon = gfx/interface/icons/timed_modifier_icons/modifier_gear_positive.dds
\tstate_migration_pull_add = 25
\tstate_migration_pull_mult = 0.50
\tstate_migration_pull_unincorporated_mult = 0.50
}
"""
    mod_fp = out_dir / "common" / "static_modifiers" / "ztr_rr_modifiers.txt"
    mod_fp.parent.mkdir(parents=True, exist_ok=True)
    mod_fp.write_text(modifiers_text, encoding="utf-8-sig", newline="\n")
    written.append("common/static_modifiers/ztr_rr_modifiers.txt")

    # 3) Scripted Effects：工业区保底矿床 + 全球技术扩散勘探 + 飞地移民倾斜维护
    effects_text = """# Tech & Res x 真实资源储量&耕地 兼容补丁（v2.4.1）：游戏规则动态效果脚本

# ===========================================================================
# 规则 2 选项 B：欧美及主要工业核心区保底矿床（state_region 作用域）
# ===========================================================================
ztr_rr_apply_industrial_floor_commonores = {
\ts:STATE_PENNSYLVANIA = { change_resource_potential = { type = building_commonores_mine amount = 50 } }
\ts:STATE_MICHIGAN = { change_resource_potential = { type = building_commonores_mine amount = 50 } }
\ts:STATE_MINNESOTA = { change_resource_potential = { type = building_commonores_mine amount = 50 } }
\ts:STATE_MISSOURI = { change_resource_potential = { type = building_commonores_mine amount = 45 } }
\ts:STATE_TENNESSEE = { change_resource_potential = { type = building_commonores_mine amount = 45 } }
\ts:STATE_YORKSHIRE = { change_resource_potential = { type = building_commonores_mine amount = 45 } }
\ts:STATE_RUHR = { change_resource_potential = { type = building_commonores_mine amount = 45 } }
\ts:STATE_SAXONY = { change_resource_potential = { type = building_commonores_mine amount = 45 } }
\ts:STATE_ALSACE_LORRAINE = { change_resource_potential = { type = building_commonores_mine amount = 45 } }
\ts:STATE_TOHOKU = { change_resource_potential = { type = building_commonores_mine amount = 45 } }
}

ztr_rr_apply_industrial_floor_bauxite = {
\ts:STATE_ARKANSAS = { change_resource_potential = { type = building_bauxite_mine amount = 60 } }
\ts:STATE_ALABAMA = { change_resource_potential = { type = building_bauxite_mine amount = 45 } }
\ts:STATE_GEORGIA = { change_resource_potential = { type = building_bauxite_mine amount = 45 } }
\ts:STATE_TEXAS = { change_resource_potential = { type = building_bauxite_mine amount = 30 } }
\ts:STATE_PROVENCE = { change_resource_potential = { type = building_bauxite_mine amount = 50 } }
\ts:STATE_LANGUEDOC = { change_resource_potential = { type = building_bauxite_mine amount = 40 } }
\ts:STATE_RHINELAND = { change_resource_potential = { type = building_bauxite_mine amount = 40 } }
\ts:STATE_RUHR = { change_resource_potential = { type = building_bauxite_mine amount = 40 } }
\ts:STATE_LANCASHIRE = { change_resource_potential = { type = building_bauxite_mine amount = 40 } }
\ts:STATE_KYUSHU = { change_resource_potential = { type = building_bauxite_mine amount = 40 } }
}

ztr_rr_apply_industrial_floor_rare_earths = {
\ts:STATE_CALIFORNIA = { change_resource_potential = { type = building_rare_earths_mine amount = 120 } }
\ts:STATE_WYOMING = { change_resource_potential = { type = building_rare_earths_mine amount = 60 } }
\ts:STATE_TEXAS = { change_resource_potential = { type = building_rare_earths_mine amount = 60 } }
\ts:STATE_SVEALAND = { change_resource_potential = { type = building_rare_earths_mine amount = 60 } }
\ts:STATE_SAXONY = { change_resource_potential = { type = building_rare_earths_mine amount = 50 } }
}

# ===========================================================================
# 规则 1：单矿种即时全图发现 / 扩散推进辅助效果（全局作用域）
# ===========================================================================
ztr_rr_instant_discover_bauxite = {
\tevery_state = {
\t\tlimit = { has_potential_resource = building_bauxite_mine }
\t\twhile = {
\t\t\tcount = 8
\t\t\tforce_resource_discovery = building_bauxite_mine
\t\t}
\t}
}

ztr_rr_instant_discover_commonores = {
\tevery_state = {
\t\tlimit = { has_potential_resource = building_commonores_mine }
\t\twhile = {
\t\t\tcount = 8
\t\t\tforce_resource_discovery = building_commonores_mine
\t\t}
\t}
}

ztr_rr_instant_discover_advancedores = {
\tevery_state = {
\t\tlimit = { has_potential_resource = building_advancedores_mine }
\t\twhile = {
\t\t\tcount = 8
\t\t\tforce_resource_discovery = building_advancedores_mine
\t\t}
\t}
}

ztr_rr_instant_discover_uranium = {
\tevery_state = {
\t\tlimit = { has_potential_resource = building_uranium_mine }
\t\twhile = {
\t\t\tcount = 8
\t\t\tforce_resource_discovery = building_uranium_mine
\t\t}
\t}
}

ztr_rr_instant_discover_rare_earths = {
\tevery_state = {
\t\tlimit = { has_potential_resource = building_rare_earths_mine }
\t\twhile = {
\t\t\tcount = 8
\t\t\tforce_resource_discovery = building_rare_earths_mine
\t\t}
\t}
}

ztr_rr_instant_discover_natural_gas = {
\tevery_state = {
\t\tlimit = { has_potential_resource = building_natural_gas_rig }
\t\twhile = {
\t\t\tcount = 8
\t\t\tforce_resource_discovery = building_natural_gas_rig
\t\t}
\t}
}

# 年度脉冲：全球技术扩散勘探（解决落后 AI 长期不开矿导致的国际市场断供）
ztr_rr_yearly_discovery_diffusion = {
\tif = {
\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_bauxite_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_bauxite_mine }
\t\t\t\trandom = {
\t\t\t\t\tchance = 35
\t\t\t\t\tforce_resource_discovery = building_bauxite_mine
\t\t\t\t}
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_commonores_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_commonores_mine }
\t\t\t\trandom = {
\t\t\t\t\tchance = 35
\t\t\t\t\tforce_resource_discovery = building_commonores_mine
\t\t\t\t}
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_advancedores_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_advancedores_mine }
\t\t\t\trandom = {
\t\t\t\t\tchance = 35
\t\t\t\t\tforce_resource_discovery = building_advancedores_mine
\t\t\t\t}
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_uranium_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_uranium_mine }
\t\t\t\trandom = {
\t\t\t\t\tchance = 35
\t\t\t\t\tforce_resource_discovery = building_uranium_mine
\t\t\t\t}
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_rare_earths_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_rare_earths_mine }
\t\t\t\trandom = {
\t\t\t\t\tchance = 35
\t\t\t\t\tforce_resource_discovery = building_rare_earths_mine
\t\t\t\t}
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_natural_gas_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_natural_gas_rig }
\t\t\t\trandom = {
\t\t\t\t\tchance = 35
\t\t\t\t\tforce_resource_discovery = building_natural_gas_rig
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\telse_if = {
\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_bauxite_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_bauxite_mine }
\t\t\t\tforce_resource_discovery = building_bauxite_mine
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_commonores_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_commonores_mine }
\t\t\t\tforce_resource_discovery = building_commonores_mine
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_advancedores_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_advancedores_mine }
\t\t\t\tforce_resource_discovery = building_advancedores_mine
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_uranium_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_uranium_mine }
\t\t\t\tforce_resource_discovery = building_uranium_mine
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_rare_earths_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_rare_earths_mine }
\t\t\t\tforce_resource_discovery = building_rare_earths_mine
\t\t\t}
\t\t}
\t\tif = {
\t\t\tlimit = { has_global_variable = ztr_rr_natural_gas_unlocked }
\t\t\tevery_state = {
\t\t\t\tlimit = { has_potential_resource = building_natural_gas_rig }
\t\t\t\tforce_resource_discovery = building_natural_gas_rig
\t\t\t}
\t\t}
\t}
}

# ===========================================================================
# 规则 3：矿产飞地移民倾斜（低人口矿区州自动获得移民吸引，人口 >= 150 万时自动移除）
# ===========================================================================
ztr_rr_yearly_enclave_migration_refresh = {
\tif = {
\t\tlimit = { has_game_rule = ztr_rr_enclave_migration_on }
\t\tevery_state = {
\t\t\t# 人口已达 150 万的州移除飞地移民补助，防止大州无限虹吸
\t\t\tif = {
\t\t\t\tlimit = {
\t\t\t\t\thas_modifier = ztr_rr_mineral_enclave_migration_mod
\t\t\t\t\tstate_population >= 1500000
\t\t\t\t}
\t\t\t\tremove_modifier = ztr_rr_mineral_enclave_migration_mod
\t\t\t}
\t\t\t# 人口低于 100 万且蕴含已解锁时代新矿产的州获得移民倾斜
\t\t\telse_if = {
\t\t\t\tlimit = {
\t\t\t\t\tNOT = { has_modifier = ztr_rr_mineral_enclave_migration_mod }
\t\t\t\t\tstate_population < 1000000
\t\t\t\t\tOR = {
\t\t\t\t\t\tAND = {
\t\t\t\t\t\t\thas_global_variable = ztr_rr_bauxite_unlocked
\t\t\t\t\t\t\thas_potential_resource = building_bauxite_mine
\t\t\t\t\t\t}
\t\t\t\t\t\tAND = {
\t\t\t\t\t\t\thas_global_variable = ztr_rr_commonores_unlocked
\t\t\t\t\t\t\thas_potential_resource = building_commonores_mine
\t\t\t\t\t\t}
\t\t\t\t\t\tAND = {
\t\t\t\t\t\t\thas_global_variable = ztr_rr_advancedores_unlocked
\t\t\t\t\t\t\thas_potential_resource = building_advancedores_mine
\t\t\t\t\t\t}
\t\t\t\t\t\tAND = {
\t\t\t\t\t\t\thas_global_variable = ztr_rr_uranium_unlocked
\t\t\t\t\t\t\thas_potential_resource = building_uranium_mine
\t\t\t\t\t\t}
\t\t\t\t\t\tAND = {
\t\t\t\t\t\t\thas_global_variable = ztr_rr_rare_earths_unlocked
\t\t\t\t\t\t\thas_potential_resource = building_rare_earths_mine
\t\t\t\t\t\t}
\t\t\t\t\t\tAND = {
\t\t\t\t\t\t\thas_global_variable = ztr_rr_natural_gas_unlocked
\t\t\t\t\t\t\thas_potential_resource = building_natural_gas_rig
\t\t\t\t\t\t}
\t\t\t\t\t\thas_building = building_bauxite_mine
\t\t\t\t\t\thas_building = building_commonores_mine
\t\t\t\t\t\thas_building = building_advancedores_mine
\t\t\t\t\t\thas_building = building_uranium_mine
\t\t\t\t\t\thas_building = building_rare_earths_mine
\t\t\t\t\t\thas_building = building_natural_gas_rig
\t\t\t\t\t}
\t\t\t\t}
\t\t\t\tadd_modifier = {
\t\t\t\t\tname = ztr_rr_mineral_enclave_migration_mod
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\telse = {
\t\t# 若玩家关闭飞地移民倾斜规则，兜底清理任何残留修正
\t\tevery_state = {
\t\t\tlimit = { has_modifier = ztr_rr_mineral_enclave_migration_mod }
\t\t\tremove_modifier = ztr_rr_mineral_enclave_migration_mod
\t\t}
\t}
}
"""
    eff_fp = out_dir / "common" / "scripted_effects" / "ztr_rr_game_rule_effects.txt"
    eff_fp.parent.mkdir(parents=True, exist_ok=True)
    eff_fp.write_text(effects_text, encoding="utf-8-sig", newline="\n")
    written.append("common/scripted_effects/ztr_rr_game_rule_effects.txt")

    # 4) on_actions 挂载（自动合并追加，不覆盖原版或 Tech & Res 的 on_actions）
    on_actions_text = """# Tech & Res x 真实资源储量&耕地 兼容补丁（v2.4.1）：游戏规则触发钩子

on_game_started_after_lobby = {
\ton_actions = {
\t\tztr_rr_on_game_started
\t}
}

on_acquired_technology = {
\ton_actions = {
\t\tztr_rr_on_acquired_technology
\t}
}

on_yearly_pulse = {
\ton_actions = {
\t\tztr_rr_on_yearly_pulse
\t}
}

# 开局初始化（玩家离开选国大厅并锁定最终 Game Rules 后执行，全局无作用域）
ztr_rr_on_game_started = {
\teffect = {
\t\t# 规则 2 选项 B：开局为欧美/工业核心区补充普通矿石保底
\t\tif = {
\t\t\tlimit = { has_game_rule = ztr_rr_balance_industrial_floor }
\t\t\tztr_rr_apply_industrial_floor_commonores = yes
\t\t}
\t\t# 若 1836 开局已有国家拥有竖井采矿，立刻记录普通矿石全局解锁标志并同步触发对应勘探规则
\t\tif = {
\t\t\tlimit = {
\t\t\t\tany_country = {
\t\t\t\t\thas_technology_researched = shaft_mining
\t\t\t\t}
\t\t\t}
\t\t\tset_global_variable = ztr_rr_commonores_unlocked
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\t\t\tztr_rr_instant_discover_commonores = yes
\t\t\t}
\t\t\telse_if = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\t\t\tevery_state = {
\t\t\t\t\tlimit = { has_potential_resource = building_commonores_mine }
\t\t\t\t\trandom = {
\t\t\t\t\t\tchance = 30
\t\t\t\t\t\tforce_resource_discovery = building_commonores_mine
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t\tztr_rr_yearly_enclave_migration_refresh = yes
\t}
}

# 任意国家解锁对应采矿科技时触发（country 作用域）
ztr_rr_on_acquired_technology = {
\teffect = {
\t\t# 1. 铝土矿 (bauxite_processing)
\t\tif = {
\t\t\tlimit = {
\t\t\t\tNOT = { has_global_variable = ztr_rr_bauxite_unlocked }
\t\t\t\thas_technology_researched = bauxite_processing
\t\t\t}
\t\t\tset_global_variable = ztr_rr_bauxite_unlocked
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_balance_industrial_floor }
\t\t\t\tztr_rr_apply_industrial_floor_bauxite = yes
\t\t\t}
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\t\t\tztr_rr_instant_discover_bauxite = yes
\t\t\t}
\t\t\telse_if = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\t\t\tevery_state = {
\t\t\t\t\tlimit = { has_potential_resource = building_bauxite_mine }
\t\t\t\t\trandom = {
\t\t\t\t\t\tchance = 30
\t\t\t\t\t\tforce_resource_discovery = building_bauxite_mine
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t\t# 2. 普通矿石 (shaft_mining)
\t\tif = {
\t\t\tlimit = {
\t\t\t\tNOT = { has_global_variable = ztr_rr_commonores_unlocked }
\t\t\t\thas_technology_researched = shaft_mining
\t\t\t}
\t\t\tset_global_variable = ztr_rr_commonores_unlocked
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\t\t\tztr_rr_instant_discover_commonores = yes
\t\t\t}
\t\t\telse_if = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\t\t\tevery_state = {
\t\t\t\t\tlimit = { has_potential_resource = building_commonores_mine }
\t\t\t\t\trandom = {
\t\t\t\t\t\tchance = 30
\t\t\t\t\t\tforce_resource_discovery = building_commonores_mine
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t\t# 3. 高级矿石 (quartz_glass)
\t\tif = {
\t\t\tlimit = {
\t\t\t\tNOT = { has_global_variable = ztr_rr_advancedores_unlocked }
\t\t\t\thas_technology_researched = quartz_glass
\t\t\t}
\t\t\tset_global_variable = ztr_rr_advancedores_unlocked
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\t\t\tztr_rr_instant_discover_advancedores = yes
\t\t\t}
\t\t\telse_if = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\t\t\tevery_state = {
\t\t\t\t\tlimit = { has_potential_resource = building_advancedores_mine }
\t\t\t\t\trandom = {
\t\t\t\t\t\tchance = 30
\t\t\t\t\t\tforce_resource_discovery = building_advancedores_mine
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t\t# 4. 铀矿 (verrier_modern_physics_tech)
\t\tif = {
\t\t\tlimit = {
\t\t\t\tNOT = { has_global_variable = ztr_rr_uranium_unlocked }
\t\t\t\thas_technology_researched = verrier_modern_physics_tech
\t\t\t}
\t\t\tset_global_variable = ztr_rr_uranium_unlocked
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\t\t\tztr_rr_instant_discover_uranium = yes
\t\t\t}
\t\t\telse_if = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\t\t\tevery_state = {
\t\t\t\t\tlimit = { has_potential_resource = building_uranium_mine }
\t\t\t\t\trandom = {
\t\t\t\t\t\tchance = 30
\t\t\t\t\t\tforce_resource_discovery = building_uranium_mine
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t\t# 5. 稀土矿 (rare_earths)
\t\tif = {
\t\t\tlimit = {
\t\t\t\tNOT = { has_global_variable = ztr_rr_rare_earths_unlocked }
\t\t\t\thas_technology_researched = rare_earths
\t\t\t}
\t\t\tset_global_variable = ztr_rr_rare_earths_unlocked
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_balance_industrial_floor }
\t\t\t\tztr_rr_apply_industrial_floor_rare_earths = yes
\t\t\t}
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\t\t\tztr_rr_instant_discover_rare_earths = yes
\t\t\t}
\t\t\telse_if = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\t\t\tevery_state = {
\t\t\t\t\tlimit = { has_potential_resource = building_rare_earths_mine }
\t\t\t\t\trandom = {
\t\t\t\t\t\tchance = 30
\t\t\t\t\t\tforce_resource_discovery = building_rare_earths_mine
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t\t# 6. 天然气井 (natural_gas_extraction)
\t\tif = {
\t\t\tlimit = {
\t\t\t\tNOT = { has_global_variable = ztr_rr_natural_gas_unlocked }
\t\t\t\thas_technology_researched = natural_gas_extraction
\t\t\t}
\t\t\tset_global_variable = ztr_rr_natural_gas_unlocked
\t\t\tif = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_instant_global }
\t\t\t\tztr_rr_instant_discover_natural_gas = yes
\t\t\t}
\t\t\telse_if = {
\t\t\t\tlimit = { has_game_rule = ztr_rr_discovery_global_diffusion }
\t\t\t\tevery_state = {
\t\t\t\t\tlimit = { has_potential_resource = building_natural_gas_rig }
\t\t\t\t\trandom = {
\t\t\t\t\t\tchance = 30
\t\t\t\t\t\tforce_resource_discovery = building_natural_gas_rig
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t}
}

# 年度脉冲（全局无作用域）
ztr_rr_on_yearly_pulse = {
\teffect = {
\t\tztr_rr_yearly_discovery_diffusion = yes
\t\tztr_rr_yearly_enclave_migration_refresh = yes
\t}
}
"""
    oa_fp = out_dir / "common" / "on_actions" / "ztr_rr_on_actions.txt"
    oa_fp.parent.mkdir(parents=True, exist_ok=True)
    oa_fp.write_text(on_actions_text, encoding="utf-8-sig", newline="\n")
    written.append("common/on_actions/ztr_rr_on_actions.txt")

    return written


def build_localization(out_dir: Path) -> list[str]:
    """生成 6 种可勘探新矿产 + 3 条游戏规则 + 飞地移民修正的全部 11 种官方语言本地化条目（UTF-8 BOM）。"""
    loc_keys = (
        "building_bauxite_mine_discovered_resource",
        "building_commonores_mine_discovered_resource",
        "building_advancedores_mine_discovered_resource",
        "building_uranium_mine_discovered_resource",
        "building_rare_earths_mine_discovered_resource",
        "building_natural_gas_rig_discovered_resource",
    )
    loc_translations: dict[str, tuple[str, str, str, str, str, str]] = {
        "simp_chinese": ("铝土矿", "普通矿石", "高级矿石", "铀矿", "稀土", "天然气"),
        "english": ("Bauxite", "Common Ores", "Advanced Ores", "Uranium", "Rare Earths", "Natural Gas"),
        "braz_por": ("Bauxita", "Minérios Comuns", "Minérios Avançados", "Urânio", "Terras Raras", "Gás Natural"),
        "french": ("Bauxite", "Minerais communs", "Minerais avancés", "Uranium", "Terres rares", "Gaz naturel"),
        "german": ("Bauxit", "Gewöhnliche Erze", "Fortgeschrittene Erze", "Uran", "Seltene Erden", "Erdgas"),
        "japanese": ("ボーキサイト", "一般鉱石", "先端鉱石", "ウラン", "希土類", "天然ガス"),
        "korean": ("보크사이트", "일반 광물", "고급 광물", "우라늄", "희토류", "천연 가스"),
        "polish": ("Boksyt", "Pospolite rudy", "Zaawansowane rudy", "Uran", "Metale ziem rzadkich", "Gaz ziemny"),
        "russian": ("Бокситы", "Обычные руды", "Редкие руды", "Уран", "Редкоземельные элементы", "Природный газ"),
        "spanish": ("Bauxita", "Minerales comunes", "Minerales avanzados", "Uranio", "Tierras raras", "Gas natural"),
        "turkish": ("Boksit", "Yaygın Cevherler", "İleri Cevherler", "Uranyum", "Nadir Toprak Elementleri", "Doğal Gaz"),
    }

    rule_loc_zh: list[tuple[str, str]] = [
        ("rule_ztr_rr_discovery_mode", "[Tech&Res真实资源] 新矿产勘探与AI供应"),
        ("setting_ztr_rr_discovery_global_diffusion", "全球技术扩散勘探（推荐）"),
        ("setting_ztr_rr_discovery_global_diffusion_desc", "1836年保持零剧透；一旦世界上任意国家解锁对应采矿科技，全球蕴含该矿的州（含科技落后的AI地区）将在数年内逐步勘探发现，保障国际市场与外资采矿畅通。"),
        ("setting_ztr_rr_discovery_instant_global", "科技解锁即全图发现"),
        ("setting_ztr_rr_discovery_instant_global_desc", "任意国家解锁对应采矿科技后，全地图蕴含该矿的州将立即全部发现（接近 Tech & Res 原版手感），无需等待勘探周期。"),
        ("setting_ztr_rr_discovery_strict_vanilla", "严格原生逐国勘探（硬核）"),
        ("setting_ztr_rr_discovery_strict_vanilla_desc", "仅当该州拥有国自行解锁对应科技后，才按 Vic3 原版概率逐步勘探，适合硬核地理模拟玩家。"),
        ("rule_ztr_rr_resource_balance", "[Tech&Res真实资源] 矿产分布与游戏性保底"),
        ("setting_ztr_rr_balance_realistic", "真实地质·均衡微调（推荐）"),
        ("setting_ztr_rr_balance_realistic_desc", "严格遵循 USGS / IAEA / EI 真实地质排名与微调后的非线性公式，无额外人造矿床，强调全球贸易与殖民博弈。"),
        ("setting_ztr_rr_balance_industrial_floor", "工业区保底 / 充裕种田"),
        ("setting_ztr_rr_balance_industrial_floor_desc", "在真实地质基础上，为美国及西欧/中欧/日本等现实贫矿工业区额外补充铝土矿、普通矿石与稀土保底矿床，提升单国种田体验。"),
        ("rule_ztr_rr_enclave_migration", "[Tech&Res真实资源] 矿产飞地移民倾斜"),
        ("setting_ztr_rr_enclave_migration_on", "开启（推荐）"),
        ("setting_ztr_rr_enclave_migration_on_desc", "人口低于 100 万且蕴含已解锁新矿产的州（如圭亚那、西澳、北领地等）获得移民吸引力加成，缓解海外矿产飞地无人上班问题；人口达到 150 万后自动移除。"),
        ("setting_ztr_rr_enclave_migration_off", "关闭"),
        ("setting_ztr_rr_enclave_migration_off_desc", "不向低人口矿产飞地提供额外移民吸引力加成，完全按原版移民逻辑运转。"),
        ("ztr_rr_mineral_enclave_migration_mod", "矿业前沿移民潮"),
        ("bg_water_farms", "水资源盆地"),
        ("bg_uranium_mining", "铀矿"),
    ]

    rule_loc_en: list[tuple[str, str]] = [
        ("rule_ztr_rr_discovery_mode", "[Tech&Res Real Resources] Mineral Discovery & AI Supply"),
        ("setting_ztr_rr_discovery_global_diffusion", "Global Tech Diffusion (Recommended)"),
        ("setting_ztr_rr_discovery_global_diffusion_desc", "Zero 1836 spoilers. Once any country researches the unlocking tech, mineral states worldwide—including technologically lagging AI—gradually discover deposits over several years, keeping world markets and foreign mining investment flowing."),
        ("setting_ztr_rr_discovery_instant_global", "Instant Global Discovery"),
        ("setting_ztr_rr_discovery_instant_global_desc", "As soon as any country unlocks the relevant mining tech, all deposits of that mineral worldwide are discovered immediately (similar to base Tech & Res)."),
        ("setting_ztr_rr_discovery_strict_vanilla", "Strict Per-Country Discovery (Hardcore)"),
        ("setting_ztr_rr_discovery_strict_vanilla_desc", "Only states whose owner has personally researched the unlocking tech can roll for discovery under vanilla Victoria 3 rules."),
        ("rule_ztr_rr_resource_balance", "[Tech&Res Real Resources] Mineral Balance & Floor"),
        ("setting_ztr_rr_balance_realistic", "Realistic Geology - Tuned (Recommended)"),
        ("setting_ztr_rr_balance_realistic_desc", "Follows USGS / IAEA / EI real-world geological rankings with tuned power-law smoothing and no artificial floors, emphasizing global trade and resource geopolitics."),
        ("setting_ztr_rr_balance_industrial_floor", "Industrial Core Floor / Generous"),
        ("setting_ztr_rr_balance_industrial_floor_desc", "Adds gameplay floor deposits of bauxite, common ores, and rare earths to historically ore-poor industrial cores (USA, Western/Central Europe, Japan) on top of real-world geology."),
        ("rule_ztr_rr_enclave_migration", "[Tech&Res Real Resources] Mining Enclave Migration"),
        ("setting_ztr_rr_enclave_migration_on", "Enabled (Recommended)"),
        ("setting_ztr_rr_enclave_migration_on_desc", "States with population under 1M holding unlocked new minerals receive a migration pull boost to help staff remote mining enclaves (e.g. Guyana, Western Australia). Automatically removed at 1.5M population."),
        ("setting_ztr_rr_enclave_migration_off", "Disabled"),
        ("setting_ztr_rr_enclave_migration_off_desc", "No extra migration pull bonus for low-population mineral enclaves."),
        ("ztr_rr_mineral_enclave_migration_mod", "Mining Frontier Boom"),
        ("bg_water_farms", "Water Basins"),
        ("bg_uranium_mining", "Uranium Mines"),
    ]

    written_files: list[str] = []
    for lang_code, vals in loc_translations.items():
        fname = f"ztr_rr_discovered_resources_l_{lang_code}.yml"
        lines = [f"l_{lang_code}:"]
        for key, val in zip(loc_keys, vals):
            lines.append(f' {key}:0 "{val}"')
        rule_pairs = rule_loc_zh if lang_code == "simp_chinese" else rule_loc_en
        for r_key, r_val in rule_pairs:
            lines.append(f' {r_key}:0 "{r_val}"')
        lines.append("")
        out_fp = out_dir / "localization" / lang_code / fname
        out_fp.parent.mkdir(parents=True, exist_ok=True)
        out_fp.write_text("\n".join(lines), encoding="utf-8-sig", newline="\n")
        written_files.append(f"localization/{lang_code}/{fname}")
    return written_files


# ===========================================================================
# state_regions 注入装配（消费 computed_resources.json）
# ===========================================================================
def assemble_state_injections(
    rr_data: dict[str, Any],
    computed_data: dict[str, Any],
    hist_levels: dict[str, dict[str, int]],
) -> dict[str, Any]:
    land_states = rr_data["land_states"]
    state_new_resources: dict[str, list[dict[str, Any]]] = defaultdict(list)
    state_new_capped: dict[str, dict[str, int]] = defaultdict(dict)
    state_new_traits: dict[str, list[str]] = defaultdict(list)

    # 1. 注入 6 种定量矿产 resource 块（v2.2 不再注入矿产富矿特质）
    for rtype, m_res in computed_data["minerals"].items():
        for st_name, val in sorted(m_res["state_values"].items()):
            state_new_resources[st_name].append(
                {
                    "type": rtype,
                    "discovered_amount": int(val["discovered"]),
                    "undiscovered_amount": int(val["undiscovered"]),
                }
            )

    # 2. 注入 676 州 FAO 定量淡水厂上限 + 116 州水电特质
    fw = computed_data["freshwater"]
    for st_name, lvl in sorted(fw["state_values"].items()):
        state_new_capped[st_name]["building_water_plant"] = int(lvl)
    for st_name in fw["hydroelectric_states"]:
        if "state_trait_hydroelectric_water_deposits" not in state_new_traits[st_name]:
            state_new_traits[st_name].append("state_trait_hydroelectric_water_deposits")

    # 2b. 补回 ERWR 中被误删的黄河与南美原版风味特质（P1-2 / P1-3）
    for st_name, restore_traits in UPSTREAM_TRAIT_RESTORATIONS.items():
        for tr in restore_traits:
            if tr not in state_new_traits[st_name]:
                state_new_traits[st_name].append(tr)

    # 3. 铜矿历史开局保底（仅对真实资源可用探明+capped铜矿 < Tech & Res开局历史等级的 5 州补足差额）
    rr_copper_disc = rr_data["resource_discovered_by_state"].get("building_copper_mine", {})
    rr_copper_undisc = rr_data["resource_undiscovered_by_state"].get("building_copper_mine", {})
    copper_hist = hist_levels.get("building_copper_mine", {})
    copper_floor_patches: dict[str, int] = {}

    for st_name, hist_amt in sorted(copper_hist.items()):
        st_info = land_states[st_name]
        rr_cap = int(st_info["capped_resources"].get("building_copper_mine", 0))
        rr_disc = int(rr_copper_disc.get(st_name, 0))
        rr_undisc = int(rr_copper_undisc.get(st_name, 0))
        avail = rr_disc + rr_cap
        if avail < hist_amt:
            if rr_disc > 0 or rr_undisc > 0:
                raise RuntimeError(
                    f"{st_name} 已有铜矿 resource 块但 discovered+cap ({avail}) < hist ({hist_amt})"
                )
            need = hist_amt - avail
            state_new_resources[st_name].append(
                {
                    "type": "building_copper_mine",
                    "discovered_amount": need,
                    "undiscovered_amount": 0,
                }
            )
            copper_floor_patches[st_name] = need

    return {
        "state_new_resources": dict(state_new_resources),
        "state_new_capped": dict(state_new_capped),
        "state_new_traits": dict(state_new_traits),
        "copper_floor_patches": copper_floor_patches,
    }


def _strip_empty_resource_blocks(text: str) -> str:
    """无损移除 discovered_amount=0 且 undiscovered_amount=0 的无效空 resource 块（如 STATE_JUJUY 空金矿田）。"""
    spans_to_remove: list[tuple[int, int]] = []
    n = len(text)
    i = 0
    depth = 0
    in_quote = False
    while i < n:
        ch = text[i]
        if in_quote:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_quote = False
            i += 1
            continue
        if ch == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == '"':
            in_quote = True
            i += 1
            continue
        if ch == "{":
            depth += 1
            i += 1
            continue
        if ch == "}":
            depth = max(0, depth - 1)
            i += 1
            continue
        if depth == 0 and text.startswith("resource", i):
            m = re.match(r"resource\s*=\s*\{", text[i:])
            if m:
                open_i = i + m.end() - 1
                close_i = find_matching_brace(text, open_i)
                body = text[open_i + 1 : close_i]
                dm = re.search(r"\bdiscovered_amount\s*=\s*(-?\d+)", body)
                um = re.search(r"\bundiscovered_amount\s*=\s*(-?\d+)", body)
                if dm and um and int(dm.group(1)) <= 0 and int(um.group(1)) <= 0:
                    line_start = text.rfind("\n", 0, i)
                    rm_start = (line_start + 1) if line_start != -1 else i
                    rm_end = close_i + 1
                    while rm_end < n and text[rm_end] in (" ", "\t"):
                        rm_end += 1
                    if rm_end < n and text[rm_end] == "\n":
                        rm_end += 1
                    spans_to_remove.append((rm_start, rm_end))
                i = close_i + 1
                continue
        i += 1
    if not spans_to_remove:
        return text
    out_parts: list[str] = []
    cur = 0
    for s_idx, e_idx in spans_to_remove:
        out_parts.append(text[cur:s_idx])
        cur = e_idx
    out_parts.append(text[cur:])
    return "".join(out_parts)


def patch_single_state_body(
    state_inner: str,
    new_traits: list[str],
    new_capped: dict[str, int],
    new_resources: list[dict[str, Any]],
) -> str:
    text = _strip_empty_resource_blocks(state_inner)

    if new_traits:
        t_span = find_direct_child_block(text, "traits")
        if t_span is not None:
            _, open_i, close_i = t_span
            existing_body = text[open_i + 1 : close_i]
            existing_traits = set(re.findall(r'"([^"]+)"|([A-Za-z0-9_]+)', existing_body))
            existing_flat = {a or b for a, b in existing_traits}
            to_add = [t for t in new_traits if t not in existing_flat]
            if to_add:
                add_str = " ".join(f'"{t}"' for t in to_add)
                before_close = existing_body.rstrip()
                if not before_close.strip():
                    new_body = f" {add_str} "
                else:
                    trailing_ws = existing_body[len(before_close) :]
                    new_body = before_close + " " + add_str + (trailing_ws if trailing_ws else " ")
                text = text[: open_i + 1] + new_body + text[close_i:]
        else:
            p_span = find_direct_child_block(text, "provinces")
            if p_span is not None:
                nl = text.find("\n", p_span[2])
                insert_pos = (nl + 1) if nl != -1 else (p_span[2] + 1)
            else:
                insert_pos = find_direct_child_scalar_line_end(text, "id") or 0
            traits_line = "    traits = { " + " ".join(f'"{t}"' for t in new_traits) + " }\n"
            text = text[:insert_pos] + traits_line + text[insert_pos:]

    # 清理 capped_resources 中的非法/冗余 `= 0` 条目（P2-5），并注入新上限（如淡水厂）
    c_span = find_direct_child_block(text, "capped_resources")
    if c_span is not None:
        _, open_i, close_i = c_span
        existing_body = text[open_i + 1 : close_i]
        cleaned_body = re.sub(
            r"(?m)^[ \t]*building_[A-Za-z0-9_]+[ \t]*=[ \t]*0[ \t]*(?:#[^\n]*)?\n?",
            "",
            existing_body,
        )
        add_lines = "".join(f"        {k} = {v}\n" for k, v in sorted(new_capped.items())) if new_capped else ""
        if add_lines:
            if "\n" in cleaned_body:
                last_nl = cleaned_body.rfind("\n")
                new_body = cleaned_body[: last_nl + 1] + add_lines + cleaned_body[last_nl + 1 :]
            else:
                stripped = cleaned_body.strip()
                new_body = f"\n        {stripped}\n{add_lines}    " if stripped else f"\n{add_lines}    "
        else:
            new_body = cleaned_body
        text = text[: open_i + 1] + new_body + text[close_i:]
    elif new_capped:
        ar_span = find_direct_child_block(text, "arable_resources")
        if ar_span is not None:
            nl = text.find("\n", ar_span[2])
            insert_pos = (nl + 1) if nl != -1 else (ar_span[2] + 1)
        else:
            insert_pos = find_direct_child_scalar_line_end(text, "arable_land")
            if insert_pos is None:
                insert_pos = len(text)
        block_str = (
            "    capped_resources = {\n"
            + "".join(f"        {k} = {v}\n" for k, v in sorted(new_capped.items()))
            + "    }\n"
        )
        text = text[:insert_pos] + block_str + text[insert_pos:]

    if new_resources:
        res_chunks: list[str] = []
        for rc in new_resources:
            res_chunks.append(
                "    resource = {\n"
                f'        type = "{rc["type"]}"\n'
                f'        discovered_amount = {rc["discovered_amount"]}\n'
                f'        undiscovered_amount = {rc["undiscovered_amount"]}\n'
                "    }\n"
            )
        text = text.rstrip("\n") + "\n" + "".join(res_chunks)

    return text


def build_state_regions(
    rr_dir: Path,
    out_dir: Path,
    injections: dict[str, Any],
) -> dict[str, int]:
    sr_in_dir = rr_dir / "map_data" / "state_regions"
    sr_out_dir = out_dir / "map_data" / "state_regions"
    sr_out_dir.mkdir(parents=True, exist_ok=True)

    state_new_res = injections["state_new_resources"]
    state_new_cap = injections["state_new_capped"]
    state_new_traits = injections["state_new_traits"]

    file_state_counts: dict[str, int] = {}

    for fp in sorted(sr_in_dir.glob("*.txt")):
        if fp.name == "99_seas.txt":
            continue

        orig_text = fp.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        top_blocks = find_top_level_blocks(orig_text)

        parts: list[str] = []
        cursor = 0
        patched_in_file = 0

        for st_name, _, open_idx, close_idx in top_blocks:
            parts.append(orig_text[cursor : open_idx + 1])
            inner = orig_text[open_idx + 1 : close_idx]
            new_inner = patch_single_state_body(
                inner,
                new_traits=state_new_traits.get(st_name, []),
                new_capped=state_new_cap.get(st_name, {}),
                new_resources=state_new_res.get(st_name, []),
            )
            parts.append(new_inner)
            parts.append("}")
            cursor = close_idx + 1
            patched_in_file += 1

        parts.append(orig_text[cursor:])
        out_fp = sr_out_dir / fp.name
        out_fp.write_text("".join(parts), encoding="utf-8-sig", newline="\n")
        file_state_counts[fp.name] = patched_in_file

    return file_state_counts


def main() -> int:
    tr_dir: Path = CONFIG["tech_res_dir"]
    rr_dir: Path = CONFIG["real_res_dir"]
    comp_path: Path = CONFIG["computed_json_path"]
    out_dir: Path = CONFIG["output_mod_dir"]

    for p in (tr_dir, rr_dir):
        if not p.exists():
            print(f"[ERROR] 源模组目录不存在: {p}", file=sys.stderr)
            return 1
    if not comp_path.exists():
        print(f"[ERROR] 未找到定量计算产物: {comp_path}，请先运行 compute_real_resources.py", file=sys.stderr)
        return 1

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[1/6] 读取真实资源与定量计算产物...")
    rr_data = am.scan_real_resources(rr_dir)
    computed_data = json.loads(comp_path.read_text(encoding="utf-8"))
    hist_levels = load_tr_history_buildings(tr_dir)
    effect_names = load_tr_deposit_effect_names(tr_dir)

    print("[2/6] 装配州级注入表与铜矿历史保底...")
    injections = assemble_state_injections(rr_data, computed_data, hist_levels)

    print("[3/6] 生成 .metadata/metadata.json 与 building_groups...")
    build_metadata(out_dir)
    build_building_groups(rr_dir, tr_dir, out_dir)

    print("[4/7] 生成 scripted_effects 覆写、defines 合并与 v2.4.1 游戏规则系统...")
    rc_summary = build_resource_creation_overrides(effect_names, computed_data, out_dir)
    defines_merged = build_merged_defines(tr_dir, rr_dir, out_dir)
    game_rule_files = build_game_rules_and_mechanics(out_dir)

    print("[5/7] 生成可再生能源州特质修复文件...")
    fixed_traits = build_renewable_state_traits_fix(tr_dir, rr_dir, out_dir)

    print("[6/7] 无损生成 16 个 map_data/state_regions/*.txt 与 11 语种本地化...")
    file_counts = build_state_regions(rr_dir, out_dir, injections)
    loc_files = build_localization(out_dir)

    print("[7/7] 写入构建摘要 build_summary.json...")
    summary = {
        "version": CONFIG["metadata"]["version"],
        "output_mod_dir": rel_to_project(out_dir),
        "state_regions_files": file_counts,
        "total_land_states_written": sum(file_counts.values()),
        "copper_history_floor_patches": injections["copper_floor_patches"],
        "minerals_summary": {
            k: {sk: sv for sk, sv in v.items() if sk != "state_values"}
            for k, v in computed_data["minerals"].items()
        },
        "freshwater_summary": {
            sk: sv for sk, sv in computed_data["freshwater"].items() if sk != "state_values"
        },
        "resource_creation_overrides": rc_summary,
        "defines_merged_from_real_resources": defines_merged,
        "game_rule_files": game_rule_files,
        "renewable_traits_fixed_count": len(fixed_traits),
        "renewable_traits_fixed": fixed_traits,
        "localization_files": loc_files,
    }

    summary_path: Path = CONFIG["summary_json_path"]
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("\n构建完成（定量地质与水文模型版）！摘要如下：")
    print(f"  输出目录: {out_dir}")
    print(f"  写入陆地州文件: {len(file_counts)} 个，共 {sum(file_counts.values())} 州")
    print(f"  铜矿历史保底州: {injections['copper_floor_patches']}")
    print(f"  覆写 deposit effects: {rc_summary}")
    print(f"  修复重叠 state_traits: {len(fixed_traits)} 个")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
