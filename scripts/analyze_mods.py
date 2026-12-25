#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Victoria 3 (1.15) 只读分析脚本：
扫描《Tech & Res》与《真实资源储量&耕地》两个模组及定量数据集目录，
解析建筑组、资源建筑、产出商品、州资源注入方式、储量分布、冲突点与推荐补丁结构。
严格只读：绝不修改参考目录中的任何文件，也不生成 Mod 补丁文件。
"""

from __future__ import annotations

import json
import os
import re
import statistics
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# 确保 Windows 终端输出 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# 路径配置（自动发现本机 Steam 库，支持环境变量覆盖，参考目录严格只读）
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from _paths import (  # noqa: E402
    PROJECT_ROOT,
    resolve_erwr_datasets_dir,
    resolve_real_res_dir,
    resolve_tech_res_dir,
)

TECH_RES_DIR = resolve_tech_res_dir()
REAL_RES_DIR = resolve_real_res_dir()
DATASETS_DIR = resolve_erwr_datasets_dir()

REPORT_JSON_PATH = PROJECT_ROOT / "analysis" / "mod_analysis_report.json"

INJECTION_PREFIXES = (
    "REPLACE_OR_CREATE:",
    "TRY_REPLACE:",
    "TRY_INJECT:",
    "INJECT:",
    "REPLACE:",
)

RESOURCE_PARENT_ROOTS = {
    "bg_mining",
    "bg_extraction",
    "bg_water_farms",
    "bg_uranium_mining",
    "bg_oil_extraction",
    "bg_rubber",
    "bg_logging",
    "bg_fishing",
    "bg_whaling",
    "bg_agriculture",
    "bg_ranching",
    "bg_plantations",
}

MINING_EXTRACTION_ROOTS = {
    "bg_mining",
    "bg_extraction",
    "bg_water_farms",
    "bg_uranium_mining",
    "bg_oil_extraction",
    "bg_rubber",
    "bg_logging",
    "bg_fishing",
    "bg_whaling",
}


# ---------------------------------------------------------------------------
# Paradox Script 词法分析器与递归下降解析器
# ---------------------------------------------------------------------------
@dataclass
class Token:
    kind: str  # 'LBRACE', 'RBRACE', 'OP', 'STR', 'WORD'
    value: str
    line: int


class PdxBlock:
    """表示 Paradox 脚本花括号块，同时保留有序键值对和纯列表元素。"""

    def __init__(self) -> None:
        self.pairs: list[tuple[str, str, Any]] = []
        self.items: list[Any] = []

    def get_all(self, key: str) -> list[Any]:
        return [v for k, _, v in self.pairs if k == key]

    def get_first(self, key: str, default: Any = None) -> Any:
        for k, _, v in self.pairs:
            if k == key:
                return v
        return default

    def keys(self) -> list[str]:
        return [k for k, _, _ in self.pairs]

    def to_simple_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for k, _, v in self.pairs:
            result[k] = v
        return result


OPERATORS = {"=", "?=", ">=", "<=", "!=", ">", "<"}


def tokenize_pdx(text: str) -> list[Token]:
    """将 Paradox 脚本文本切分为 Token 流，安全跳过注释与处理带引号字符串。"""
    tokens: list[Token] = []
    n = len(text)
    i = 0
    line = 1

    while i < n:
        ch = text[i]

        # 空白字符
        if ch in " \t\r\n":
            if ch == "\n":
                line += 1
            i += 1
            continue

        # 注释
        if ch == "#":
            while i < n and text[i] != "\n":
                i += 1
            continue

        # 花括号
        if ch == "{":
            tokens.append(Token("LBRACE", "{", line))
            i += 1
            continue
        if ch == "}":
            tokens.append(Token("RBRACE", "}", line))
            i += 1
            continue

        # 字符串字面量
        if ch == '"':
            j = i + 1
            buf: list[str] = []
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                    continue
                if c == '"':
                    j += 1
                    break
                if c == "\n":
                    line += 1
                buf.append(c)
                j += 1
            tokens.append(Token("STR", "".join(buf), line))
            i = j
            continue

        # @[ ... ] 内联算术表达式
        if ch == "@" and i + 1 < n and text[i + 1] == "[":
            j = i + 2
            depth = 1
            while j < n and depth > 0:
                if text[j] == "[":
                    depth += 1
                elif text[j] == "]":
                    depth -= 1
                elif text[j] == "\n":
                    line += 1
                j += 1
            tokens.append(Token("WORD", text[i:j], line))
            i = j
            continue

        # 双字符/单字符操作符
        if i + 1 < n and text[i : i + 2] in ("?=", ">=", "<=", "!="):
            tokens.append(Token("OP", text[i : i + 2], line))
            i += 2
            continue
        if ch in ("=", ">", "<"):
            tokens.append(Token("OP", ch, line))
            i += 1
            continue

        # 普通标识符（允许 :, ., -, _, @, /, 数字等）
        j = i
        while j < n:
            c = text[j]
            if c in " \t\r\n{}#\"=<>!":
                break
            if c == "?" and j + 1 < n and text[j + 1] == "=":
                break
            j += 1
        word = text[i:j]
        if word:
            tokens.append(Token("WORD", word, line))
        else:
            # 兜底单字符，避免死循环
            tokens.append(Token("WORD", ch, line))
            j += 1
        i = j

    return tokens


def parse_pdx_block(tokens: list[Token], pos: int = 0, top_level: bool = True) -> tuple[PdxBlock, int, int]:
    """递归解析 Token 流为 PdxBlock，返回 (block, next_pos, unclosed_warnings)。"""
    block = PdxBlock()
    n = len(tokens)
    warnings = 0

    while pos < n:
        tok = tokens[pos]
        if tok.kind == "RBRACE":
            if top_level:
                warnings += 1
                pos += 1
                continue
            return block, pos + 1, warnings

        if tok.kind == "LBRACE":
            sub, pos, w = parse_pdx_block(tokens, pos + 1, top_level=False)
            warnings += w
            block.items.append(sub)
            continue

        # 检查是否为 key OP value 结构
        if pos + 1 < n and tokens[pos + 1].kind == "OP":
            key = tok.value
            op = tokens[pos + 1].value
            pos += 2
            if pos >= n:
                warnings += 1
                break
            val_tok = tokens[pos]
            if val_tok.kind == "LBRACE":
                sub, pos, w = parse_pdx_block(tokens, pos + 1, top_level=False)
                warnings += w
                block.pairs.append((key, op, sub))
            else:
                block.pairs.append((key, op, val_tok.value))
                pos += 1
            continue

        # 否则是列表项
        block.items.append(tok.value)
        pos += 1

    if not top_level:
        warnings += 1
    return block, pos, warnings


def parse_pdx_file(path: Path) -> tuple[PdxBlock, int]:
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    tokens = tokenize_pdx(text)
    block, _, warnings = parse_pdx_block(tokens, 0, top_level=True)
    return block, warnings


def split_prefix_key(raw_key: str) -> tuple[str, str]:
    for prefix in INJECTION_PREFIXES:
        if raw_key.startswith(prefix):
            return prefix[:-1], raw_key[len(prefix) :]
    return "", raw_key


def to_number(val: Any) -> int | float | None:
    if isinstance(val, (int, float)):
        return val
    if not isinstance(val, str):
        return None
    try:
        if "." in val:
            return float(val)
        return int(val)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# 通用工具函数
# ---------------------------------------------------------------------------
def read_json_lenient(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"_raw": text}


def list_mod_files(mod_dir: Path) -> tuple[list[str], list[str]]:
    non_loc: list[str] = []
    loc: list[str] = []
    for p in sorted(mod_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(mod_dir).as_posix()
        if rel.startswith("localization/"):
            loc.append(rel)
        else:
            non_loc.append(rel)
    return non_loc, loc


def compute_series_stats(state_values: dict[str, int | float]) -> dict[str, Any]:
    if not state_values:
        return {
            "state_count": 0,
            "total": 0,
            "mean": 0.0,
            "median": 0.0,
            "min": 0,
            "max": 0,
            "max_state": None,
            "top_5_states": [],
        }
    vals = list(state_values.values())
    sorted_items = sorted(state_values.items(), key=lambda x: (-x[1], x[0]))
    max_state, max_val = sorted_items[0]
    total = sum(vals)
    return {
        "state_count": len(vals),
        "total": total,
        "mean": round(total / len(vals), 2),
        "median": round(float(statistics.median(vals)), 2),
        "min": min(vals),
        "max": max_val,
        "max_state": max_state,
        "top_5_states": [{"state": s, "amount": v} for s, v in sorted_items[:5]],
    }


def extract_all_state_refs_from_block(block: PdxBlock) -> list[str]:
    """递归提取 limit/OR/AND 块中的所有 s:STATE_* 引用。"""
    refs: list[str] = []
    for k, _, v in block.pairs:
        if k == "this" and isinstance(v, str) and v.startswith("s:STATE_"):
            refs.append(v[2:])
        elif isinstance(v, PdxBlock):
            refs.extend(extract_all_state_refs_from_block(v))
    for item in block.items:
        if isinstance(item, PdxBlock):
            refs.extend(extract_all_state_refs_from_block(item))
        elif isinstance(item, str) and item.startswith("s:STATE_"):
            refs.append(item[2:])
    return refs


def collect_resource_blocks_recursive(block: PdxBlock) -> list[PdxBlock]:
    """递归收集脚本块内的 change_resource_potential 块。"""
    out: list[PdxBlock] = []
    for k, _, v in block.pairs:
        if k == "change_resource_potential" and isinstance(v, PdxBlock):
            out.append(v)
        elif isinstance(v, PdxBlock):
            out.extend(collect_resource_blocks_recursive(v))
    for item in block.items:
        if isinstance(item, PdxBlock):
            out.extend(collect_resource_blocks_recursive(item))
    return out


def collect_state_traits_recursive(block: PdxBlock) -> list[str]:
    out: list[str] = []
    for k, _, v in block.pairs:
        if k == "add_state_trait" and isinstance(v, str):
            out.append(v)
        elif isinstance(v, PdxBlock):
            out.extend(collect_state_traits_recursive(v))
    for item in block.items:
        if isinstance(item, PdxBlock):
            out.extend(collect_state_traits_recursive(item))
    return out


def resolve_bg_ancestors(bg_name: str, bg_map: dict[str, dict[str, Any]]) -> list[str]:
    chain: list[str] = []
    cur = bg_name
    visited: set[str] = set()
    while cur and cur not in visited:
        visited.add(cur)
        chain.append(cur)
        info = bg_map.get(cur)
        if not info:
            break
        cur = info.get("parent_group") or ""
    return chain


# ---------------------------------------------------------------------------
# 模块一：扫描 Tech & Res (3472248460)
# ---------------------------------------------------------------------------
def scan_tech_and_res(mod_dir: Path) -> dict[str, Any]:
    parse_warnings: list[dict[str, Any]] = []
    metadata = read_json_lenient(mod_dir / ".metadata" / "metadata.json")
    non_loc_files, loc_files = list_mod_files(mod_dir)

    # 1. 解析 building_groups
    building_groups: dict[str, dict[str, Any]] = {}
    bg_dir = mod_dir / "common" / "building_groups"
    if bg_dir.exists():
        for fp in sorted(bg_dir.glob("*.txt")):
            blk, w = parse_pdx_file(fp)
            if w:
                parse_warnings.append({"file": fp.relative_to(mod_dir).as_posix(), "warnings": w})
            for raw_k, _, v in blk.pairs:
                if raw_k.startswith("@") or not isinstance(v, PdxBlock):
                    continue
                prefix, bg_name = split_prefix_key(raw_k)
                building_groups[bg_name] = {
                    "name": bg_name,
                    "prefix": prefix or "CREATE",
                    "file": fp.relative_to(mod_dir).as_posix(),
                    "parent_group": v.get_first("parent_group"),
                    "default_building": v.get_first("default_building"),
                    "category": v.get_first("category"),
                    "lens": v.get_first("lens"),
                    "always_possible": v.get_first("always_possible"),
                    "capped_by_resources": v.get_first("capped_by_resources"),
                    "discoverable_resource": v.get_first("discoverable_resource"),
                    "depletable_resource": v.get_first("depletable_resource"),
                    "economy_of_scale": v.get_first("economy_of_scale"),
                }

    # 2. 解析 production_methods 与 production_method_groups，以追踪建筑产出商品
    pm_outputs: dict[str, list[dict[str, Any]]] = {}
    pm_dir = mod_dir / "common" / "production_methods"
    if pm_dir.exists():
        for fp in sorted(pm_dir.glob("*.txt")):
            blk, w = parse_pdx_file(fp)
            if w:
                parse_warnings.append({"file": fp.relative_to(mod_dir).as_posix(), "warnings": w})
            for raw_k, _, v in blk.pairs:
                if raw_k.startswith("@") or not isinstance(v, PdxBlock):
                    continue
                _, pm_name = split_prefix_key(raw_k)
                outputs: list[dict[str, Any]] = []
                bm = v.get_first("building_modifiers")
                if isinstance(bm, PdxBlock):
                    ws = bm.get_first("workforce_scaled")
                    if isinstance(ws, PdxBlock):
                        for mk, _, mv in ws.pairs:
                            if mk.startswith("goods_output_") and mk.endswith("_add"):
                                good_name = mk[len("goods_output_") : -len("_add")]
                                outputs.append({"good": good_name, "amount": to_number(mv) or mv})
                if outputs:
                    pm_outputs[pm_name] = outputs

    pmg_map: dict[str, list[str]] = {}
    pmg_dir = mod_dir / "common" / "production_method_groups"
    if pmg_dir.exists():
        for fp in sorted(pmg_dir.glob("*.txt")):
            blk, w = parse_pdx_file(fp)
            if w:
                parse_warnings.append({"file": fp.relative_to(mod_dir).as_posix(), "warnings": w})
            for raw_k, _, v in blk.pairs:
                if raw_k.startswith("@") or not isinstance(v, PdxBlock):
                    continue
                _, pmg_name = split_prefix_key(raw_k)
                pm_list_blk = v.get_first("production_methods")
                if isinstance(pm_list_blk, PdxBlock):
                    pmg_map[pmg_name] = [str(x) for x in pm_list_blk.items]

    # 3. 解析 goods
    goods_defined: dict[str, dict[str, Any]] = {}
    goods_dir = mod_dir / "common" / "goods"
    if goods_dir.exists():
        for fp in sorted(goods_dir.glob("*.txt")):
            blk, w = parse_pdx_file(fp)
            if w:
                parse_warnings.append({"file": fp.relative_to(mod_dir).as_posix(), "warnings": w})
            for raw_k, _, v in blk.pairs:
                if raw_k.startswith("@") or not isinstance(v, PdxBlock):
                    continue
                prefix, gname = split_prefix_key(raw_k)
                goods_defined[gname] = {
                    "name": gname,
                    "prefix": prefix or "CREATE",
                    "file": fp.relative_to(mod_dir).as_posix(),
                    "cost": to_number(v.get_first("cost")),
                    "category": v.get_first("category"),
                }

    # 4. 解析 buildings
    all_buildings: dict[str, dict[str, Any]] = {}
    resource_buildings: dict[str, dict[str, Any]] = {}
    bld_dir = mod_dir / "common" / "buildings"
    if bld_dir.exists():
        for fp in sorted(bld_dir.glob("*.txt")):
            rel_fp = fp.relative_to(mod_dir).as_posix()
            blk, w = parse_pdx_file(fp)
            if w:
                parse_warnings.append({"file": rel_fp, "warnings": w})
            for raw_k, _, v in blk.pairs:
                if raw_k.startswith("@") or not isinstance(v, PdxBlock):
                    continue
                prefix, bname = split_prefix_key(raw_k)
                bg = v.get_first("building_group")
                tech_blk = v.get_first("unlocking_technologies")
                unlocking_techs = [str(x) for x in tech_blk.items] if isinstance(tech_blk, PdxBlock) else []
                pmg_blk = v.get_first("production_method_groups")
                pmgs = [str(x) for x in pmg_blk.items] if isinstance(pmg_blk, PdxBlock) else []

                # 追踪产出商品
                produced_goods: dict[str, list[dict[str, Any]]] = defaultdict(list)
                for pmg_name in pmgs:
                    for pm_name in pmg_map.get(pmg_name, []):
                        for out in pm_outputs.get(pm_name, []):
                            produced_goods[out["good"]].append(
                                {"pmg": pmg_name, "pm": pm_name, "amount": out["amount"]}
                            )

                ancestors = resolve_bg_ancestors(bg, building_groups) if bg else []
                info = {
                    "name": bname,
                    "prefix": prefix or "CREATE",
                    "file": rel_fp,
                    "building_group": bg,
                    "bg_ancestors": ancestors,
                    "city_type": v.get_first("city_type"),
                    "unlocking_technologies": unlocking_techs,
                    "production_method_groups": pmgs,
                    "produced_goods": sorted(produced_goods.keys()),
                    "produced_goods_detail": dict(produced_goods),
                }
                all_buildings[bname] = info

                is_res_file = fp.name in (
                    "ztr_resources_buildings.txt",
                    "ztr_mr_buildings.txt",
                )
                is_res_bg = bool(set(ancestors) & MINING_EXTRACTION_ROOTS) or (
                    bg in MINING_EXTRACTION_ROOTS
                )
                is_vanilla_res_inject = (
                    fp.name == "ztr_vanilla_modified_buildings.txt"
                    and bname in (
                        "building_coal_mine",
                        "building_iron_mine",
                        "building_copper_mine",
                        "building_lead_mine",
                        "building_sulfur_mine",
                        "building_gold_mine",
                        "building_gold_field",
                        "building_oil_rig",
                        "building_rubber_plantation",
                        "building_logging_camp",
                        "building_fishing_wharf",
                        "building_whaling_station",
                    )
                )
                if is_res_file or is_res_bg or is_vanilla_res_inject:
                    resource_buildings[bname] = info

    # 5. 全局扫描非本地化 txt 文件中涉及州资源注入/修改的关键字
    pattern = re.compile(
        r"\b(change_resource_potential|force_resource_discovery|force_resource_depletion|"
        r"add_arable_land|add_state_trait|discoverable_resources|capped_resources)\b"
    )
    resource_script_hits: list[dict[str, Any]] = []
    for rel in non_loc_files:
        if not rel.endswith(".txt"):
            continue
        fp = mod_dir / rel
        text = fp.read_text(encoding="utf-8-sig", errors="replace")
        counts: Counter[str] = Counter()
        for line in text.splitlines():
            code = line.split("#", 1)[0]
            for m in pattern.finditer(code):
                counts[m.group(1)] += 1
        if counts:
            resource_script_hits.append({"file": rel, "hits": dict(sorted(counts.items()))})

    # 6. 精确解析 ztr_resource_creation_scripts.txt
    creation_script_path = mod_dir / "common" / "scripted_effects" / "ztr_resource_creation_scripts.txt"
    creation_blk, cw = parse_pdx_file(creation_script_path)
    if cw:
        parse_warnings.append(
            {"file": "common/scripted_effects/ztr_resource_creation_scripts.txt", "warnings": cw}
        )

    effect_details: dict[str, dict[str, Any]] = {}
    resource_tiers: dict[str, list[dict[str, Any]]] = defaultdict(list)
    resource_state_totals: dict[str, Counter[str]] = defaultdict(Counter)
    resource_state_tier_hits: dict[str, dict[str, list[tuple[str, int]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    all_referenced_states: set[str] = set()

    for eff_name, _, eff_blk in creation_blk.pairs:
        if not isinstance(eff_blk, PdxBlock):
            continue
        if eff_name == "create_tech_and_res_resource_deposits":
            continue

        # 提取 every_state_region 块
        every_blks = eff_blk.get_all("every_state_region")
        if not every_blks:
            continue

        for eb in every_blks:
            if not isinstance(eb, PdxBlock):
                continue
            limit_blk = eb.get_first("limit")
            states = extract_all_state_refs_from_block(limit_blk) if isinstance(limit_blk, PdxBlock) else []
            traits = collect_state_traits_recursive(eb)
            res_changes = collect_resource_blocks_recursive(eb)

            parsed_changes: list[dict[str, Any]] = []
            for rc in res_changes:
                rtype = rc.get_first("type")
                amt = to_number(rc.get_first("amount"))
                if rtype and amt is not None:
                    parsed_changes.append({"type": rtype, "amount": amt})

            effect_details[eff_name] = {
                "effect": eff_name,
                "states": states,
                "state_count": len(states),
                "unique_state_count": len(set(states)),
                "added_traits": traits,
                "resource_changes": parsed_changes,
            }
            all_referenced_states.update(states)

            for rc in parsed_changes:
                rtype = rc["type"]
                amt = rc["amount"]
                resource_tiers[rtype].append(
                    {
                        "effect": eff_name,
                        "amount_per_state": amt,
                        "state_count": len(states),
                        "unique_state_count": len(set(states)),
                        "subtotal": amt * len(states),
                        "added_traits": traits,
                    }
                )
                for st in states:
                    resource_state_totals[rtype][st] += amt
                    resource_state_tier_hits[rtype][st].append((eff_name, amt))

    # 7. 解析触发时机：ztr_global.txt 与 ztr_on_actions.txt
    global_text = (mod_dir / "common" / "history" / "global" / "ztr_global.txt").read_text(
        encoding="utf-8-sig", errors="replace"
    )
    on_actions_blk, oaw = parse_pdx_file(mod_dir / "common" / "on_actions" / "ztr_on_actions.txt")
    if oaw:
        parse_warnings.append({"file": "common/on_actions/ztr_on_actions.txt", "warnings": oaw})

    # 提取 create_tech_and_res_resource_deposits 中直接调用的子 effect
    init_calls: list[str] = []
    init_blk = creation_blk.get_first("create_tech_and_res_resource_deposits")
    if isinstance(init_blk, PdxBlock):
        init_calls = [k for k, _, v in init_blk.pairs if v == "yes"]

    # 提取 on_acquired_technology_deposits 中的条件调用
    on_tech_triggers: list[dict[str, Any]] = []
    tech_dep_blk = on_actions_blk.get_first("on_acquired_technology_deposits")
    if isinstance(tech_dep_blk, PdxBlock):
        eff = tech_dep_blk.get_first("effect")
        if isinstance(eff, PdxBlock):
            for k, _, v in eff.pairs:
                if k == "if" and isinstance(v, PdxBlock):
                    lim = v.get_first("limit")
                    techs = lim.get_all("has_technology_researched") if isinstance(lim, PdxBlock) else []
                    gvar = None
                    if isinstance(lim, PdxBlock):
                        not_blk = lim.get_first("NOT")
                        if isinstance(not_blk, PdxBlock):
                            gvar = not_blk.get_first("has_global_variable")
                    calls = [ck for ck, _, cv in v.pairs if cv == "yes"]
                    on_tech_triggers.append(
                        {
                            "required_techs": techs,
                            "global_variable_guard": gvar,
                            "effects_called": calls,
                        }
                    )

    # 汇总每个注入资源的全局统计
    resource_summary: dict[str, Any] = {}
    for rtype, state_counter in sorted(resource_state_totals.items()):
        overlap_states = {
            st: hits
            for st, hits in resource_state_tier_hits[rtype].items()
            if len(hits) > 1
        }
        # 查找关联的触发方式
        called_effects = {t["effect"] for t in resource_tiers[rtype]}
        trigger_mode = "unknown"
        trigger_techs: list[str] = []
        if called_effects & set(init_calls):
            trigger_mode = "history_global_init (create_tech_and_res_resource_deposits)"
        else:
            for trig in on_tech_triggers:
                if called_effects & set(trig["effects_called"]):
                    trigger_mode = "on_acquired_technology_deposits"
                    trigger_techs = trig["required_techs"]
                    break

        resource_summary[rtype] = {
            "trigger_mode": trigger_mode,
            "trigger_techs": trigger_techs,
            "tiers": resource_tiers[rtype],
            "stats": compute_series_stats(dict(state_counter)),
            "duplicate_or_multi_tier_states": overlap_states,
        }

    # 8. 其他关键定义（用于冲突检测）
    state_traits = _collect_top_keys_in_dir(mod_dir / "common" / "state_traits", mod_dir, parse_warnings)
    on_actions_keys = _collect_top_keys_in_dir(mod_dir / "common" / "on_actions", mod_dir, parse_warnings)
    scripted_effect_keys = _collect_top_keys_in_dir(mod_dir / "common" / "scripted_effects", mod_dir, parse_warnings)
    modifier_type_keys = _collect_top_keys_in_dir(mod_dir / "common" / "modifier_type_definitions", mod_dir, parse_warnings)
    static_modifier_keys = _collect_top_keys_in_dir(mod_dir / "common" / "static_modifiers", mod_dir, parse_warnings)
    game_rule_keys = _collect_top_keys_in_dir(mod_dir / "common" / "game_rules", mod_dir, parse_warnings)
    defines_detail = _collect_defines(mod_dir / "common" / "defines", mod_dir, parse_warnings)

    return {
        "metadata": metadata,
        "file_counts": {"non_localization": len(non_loc_files), "localization": len(loc_files)},
        "non_loc_files": non_loc_files,
        "loc_files": loc_files,
        "has_map_data_state_regions": (mod_dir / "map_data" / "state_regions").exists(),
        "building_groups": building_groups,
        "resource_buildings": resource_buildings,
        "all_buildings_count": len(all_buildings),
        "goods_defined": goods_defined,
        "resource_script_hits": resource_script_hits,
        "init_deposit_effects": init_calls,
        "on_acquired_technology_triggers": on_tech_triggers,
        "global_history_called": "create_tech_and_res_resource_deposits" in global_text,
        "injected_resources": resource_summary,
        "all_referenced_states": sorted(all_referenced_states),
        "top_keys": {
            "state_traits": state_traits,
            "on_actions": on_actions_keys,
            "scripted_effects": scripted_effect_keys,
            "modifier_type_definitions": modifier_type_keys,
            "static_modifiers": static_modifier_keys,
            "game_rules": game_rule_keys,
            "buildings": {k: {"prefix": v["prefix"], "file": v["file"]} for k, v in all_buildings.items()},
            "building_groups": {k: {"prefix": v["prefix"], "file": v["file"]} for k, v in building_groups.items()},
        },
        "defines": defines_detail,
        "parse_warnings": parse_warnings,
    }


def _collect_top_keys_in_dir(
    directory: Path, mod_dir: Path, parse_warnings: list[dict[str, Any]]
) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    if not directory.exists():
        return out
    for fp in sorted(directory.glob("*.txt")):
        rel = fp.relative_to(mod_dir).as_posix()
        blk, w = parse_pdx_file(fp)
        if w:
            parse_warnings.append({"file": rel, "warnings": w})
        for raw_k, _, _ in blk.pairs:
            if raw_k.startswith("@"):
                continue
            prefix, clean_k = split_prefix_key(raw_k)
            out[clean_k] = {"prefix": prefix or "CREATE", "file": rel}
    return out


def _collect_defines(
    directory: Path, mod_dir: Path, parse_warnings: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    if not directory.exists():
        return out
    for fp in sorted(directory.glob("*.txt")):
        rel = fp.relative_to(mod_dir).as_posix()
        blk, w = parse_pdx_file(fp)
        if w:
            parse_warnings.append({"file": rel, "warnings": w})
        for sec_k, _, sec_v in blk.pairs:
            if sec_k.startswith("@") or not isinstance(sec_v, PdxBlock):
                continue
            for item_k, _, item_v in sec_v.pairs:
                full_key = f"{sec_k}.{item_k}"
                out[full_key] = {"file": rel, "value": item_v}
    return out


# ---------------------------------------------------------------------------
# 模块二：扫描 真实资源储量&耕地 (3459869359)
# ---------------------------------------------------------------------------
def scan_real_resources(mod_dir: Path) -> dict[str, Any]:
    parse_warnings: list[dict[str, Any]] = []
    metadata = read_json_lenient(mod_dir / ".metadata" / "metadata.json")
    non_loc_files, loc_files = list_mod_files(mod_dir)

    # 1. 解析 state_regions
    sr_dir = mod_dir / "map_data" / "state_regions"
    land_states: dict[str, dict[str, Any]] = {}
    sea_states: dict[str, dict[str, Any]] = {}

    arable_by_state: dict[str, int] = {}
    capped_by_type: dict[str, dict[str, int]] = defaultdict(dict)
    resource_discovered: dict[str, dict[str, int]] = defaultdict(dict)
    resource_undiscovered: dict[str, dict[str, int]] = defaultdict(dict)
    resource_total: dict[str, dict[str, int]] = defaultdict(dict)
    resource_depleted_types: dict[str, set[str]] = defaultdict(set)
    legacy_discoverable_count = 0
    state_traits_used_in_regions: Counter[str] = Counter()

    if sr_dir.exists():
        for fp in sorted(sr_dir.glob("*.txt")):
            rel = fp.relative_to(mod_dir).as_posix()
            blk, w = parse_pdx_file(fp)
            if w:
                parse_warnings.append({"file": rel, "warnings": w})

            is_sea_file = fp.name == "99_seas.txt"
            for st_name, _, st_blk in blk.pairs:
                if not isinstance(st_blk, PdxBlock):
                    continue
                if is_sea_file or st_name.startswith("STATE_SEA_") or "SEA" in st_name and st_blk.get_first("arable_land") is None:
                    sea_states[st_name] = {"file": rel, "id": to_number(st_blk.get_first("id"))}
                    continue

                arable = to_number(st_blk.get_first("arable_land"))
                if arable is not None:
                    arable_by_state[st_name] = int(arable)

                traits_blk = st_blk.get_first("traits")
                if isinstance(traits_blk, PdxBlock):
                    for t in traits_blk.items:
                        state_traits_used_in_regions[str(t)] += 1

                # capped_resources
                capped_blk = st_blk.get_first("capped_resources")
                capped_dict: dict[str, int] = {}
                if isinstance(capped_blk, PdxBlock):
                    for ck, _, cv in capped_blk.pairs:
                        num = to_number(cv)
                        if num is not None:
                            capped_dict[ck] = int(num)
                            capped_by_type[ck][st_name] = int(num)

                # discoverable_resources (检查是否保留旧式语法)
                if st_blk.get_all("discoverable_resources"):
                    legacy_discoverable_count += 1

                # 1.x resource = { ... } 块
                res_list: list[dict[str, Any]] = []
                for res_blk in st_blk.get_all("resource"):
                    if not isinstance(res_blk, PdxBlock):
                        continue
                    rtype = res_blk.get_first("type")
                    dep = res_blk.get_first("depleted_type")
                    disc = to_number(res_blk.get_first("discovered_amount")) or 0
                    undisc = to_number(res_blk.get_first("undiscovered_amount")) or 0
                    if rtype:
                        disc_i = int(disc)
                        undisc_i = int(undisc)
                        tot_i = disc_i + undisc_i
                        res_list.append(
                            {
                                "type": rtype,
                                "depleted_type": dep,
                                "discovered_amount": disc_i,
                                "undiscovered_amount": undisc_i,
                                "total": tot_i,
                            }
                        )
                        if dep:
                            resource_depleted_types[rtype].add(dep)
                        resource_discovered[rtype][st_name] = resource_discovered[rtype].get(st_name, 0) + disc_i
                        resource_undiscovered[rtype][st_name] = resource_undiscovered[rtype].get(st_name, 0) + undisc_i
                        resource_total[rtype][st_name] = resource_total[rtype].get(st_name, 0) + tot_i

                land_states[st_name] = {
                    "file": rel,
                    "id": to_number(st_blk.get_first("id")),
                    "arable_land": arable,
                    "capped_resources": capped_dict,
                    "resources": res_list,
                }

    # 汇总资源统计
    capped_summary = {
        rtype: compute_series_stats(smap) for rtype, smap in sorted(capped_by_type.items())
    }
    discoverable_summary: dict[str, Any] = {}
    for rtype in sorted(resource_total.keys()):
        disc_sum = sum(resource_discovered[rtype].values())
        undisc_sum = sum(resource_undiscovered[rtype].values())
        tot_sum = sum(resource_total[rtype].values())
        stats = compute_series_stats(resource_total[rtype])
        discoverable_summary[rtype] = {
            "depleted_types": sorted(resource_depleted_types.get(rtype, set())),
            "discovered_total": disc_sum,
            "undiscovered_total": undisc_sum,
            "discovered_ratio_pct": round(disc_sum / tot_sum * 100, 2) if tot_sum else 0.0,
            "stats": stats,
        }

    # 2. 解析 building_groups 及其他非本地化文件顶层键
    building_groups: dict[str, dict[str, Any]] = {}
    bg_dir = mod_dir / "common" / "building_groups"
    if bg_dir.exists():
        for fp in sorted(bg_dir.glob("*.txt")):
            blk, w = parse_pdx_file(fp)
            if w:
                parse_warnings.append({"file": fp.relative_to(mod_dir).as_posix(), "warnings": w})
            for raw_k, _, v in blk.pairs:
                if raw_k.startswith("@") or not isinstance(v, PdxBlock):
                    continue
                prefix, bg_name = split_prefix_key(raw_k)
                building_groups[bg_name] = {
                    "name": bg_name,
                    "prefix": prefix or "CREATE",
                    "file": fp.relative_to(mod_dir).as_posix(),
                    "parent_group": v.get_first("parent_group"),
                    "capped_by_resources": v.get_first("capped_by_resources"),
                    "discoverable_resource": v.get_first("discoverable_resource"),
                }

    state_traits = _collect_top_keys_in_dir(mod_dir / "common" / "state_traits", mod_dir, parse_warnings)
    on_actions_keys = _collect_top_keys_in_dir(mod_dir / "common" / "on_actions", mod_dir, parse_warnings)
    scripted_effect_keys = _collect_top_keys_in_dir(mod_dir / "common" / "scripted_effects", mod_dir, parse_warnings)
    modifier_type_keys = _collect_top_keys_in_dir(mod_dir / "common" / "modifier_type_definitions", mod_dir, parse_warnings)
    static_modifier_keys = _collect_top_keys_in_dir(mod_dir / "common" / "static_modifiers", mod_dir, parse_warnings)
    game_rule_keys = _collect_top_keys_in_dir(mod_dir / "common" / "game_rules", mod_dir, parse_warnings)
    defines_detail = _collect_defines(mod_dir / "common" / "defines", mod_dir, parse_warnings)

    return {
        "metadata": metadata,
        "file_counts": {"non_localization": len(non_loc_files), "localization": len(loc_files)},
        "non_loc_files": non_loc_files,
        "loc_files": loc_files,
        "state_regions_summary": {
            "land_state_count": len(land_states),
            "sea_state_count": len(sea_states),
            "legacy_discoverable_resources_blocks": legacy_discoverable_count,
            "arable_land_stats": compute_series_stats(arable_by_state),
            "capped_resources": capped_summary,
            "resource_blocks": discoverable_summary,
            "top_state_traits_count": len(state_traits_used_in_regions),
        },
        "land_states": land_states,
        "resource_total_by_state": {k: dict(v) for k, v in resource_total.items()},
        "resource_discovered_by_state": {k: dict(v) for k, v in resource_discovered.items()},
        "resource_undiscovered_by_state": {k: dict(v) for k, v in resource_undiscovered.items()},
        "building_groups": building_groups,
        "top_keys": {
            "state_traits": state_traits,
            "on_actions": on_actions_keys,
            "scripted_effects": scripted_effect_keys,
            "modifier_type_definitions": modifier_type_keys,
            "static_modifiers": static_modifier_keys,
            "game_rules": game_rule_keys,
            "building_groups": {k: {"prefix": v["prefix"], "file": v["file"]} for k, v in building_groups.items()},
        },
        "defines": defines_detail,
        "parse_warnings": parse_warnings,
    }


# ---------------------------------------------------------------------------
# 模块三：冲突检测与数据集扫描
# ---------------------------------------------------------------------------
def inspect_xlsx_sheets(xlsx_path: Path) -> list[str]:
    """零依赖读取 xlsx 工作表名称列表，失败时返回错误提示。"""
    try:
        with zipfile.ZipFile(xlsx_path, "r") as zf:
            if "xl/workbook.xml" not in zf.namelist():
                return []
            xml_bytes = zf.read("xl/workbook.xml")
            root = ET.fromstring(xml_bytes)
            sheets: list[str] = []
            for elem in root.iter():
                if elem.tag.endswith("sheet") and "name" in elem.attrib:
                    sheets.append(elem.attrib["name"])
            return sheets
    except Exception as exc:
        return [f"<error: {exc}>"]


def scan_datasets(datasets_dir: Path) -> dict[str, Any]:
    if not datasets_dir.exists():
        return {"exists": False, "files": []}
    xlsx_files: list[dict[str, Any]] = []
    other_files: list[dict[str, Any]] = []
    for fp in sorted(datasets_dir.rglob("*")):
        if not fp.is_file():
            continue
        rel = fp.relative_to(datasets_dir).as_posix()
        info = {"path": rel, "size_bytes": fp.stat().st_size}
        if fp.suffix.lower() == ".xlsx":
            info["sheets"] = inspect_xlsx_sheets(fp)
            xlsx_files.append(info)
        else:
            other_files.append(info)
    return {
        "exists": True,
        "xlsx_count": len(xlsx_files),
        "other_count": len(other_files),
        "xlsx_files": xlsx_files,
        "other_files_sample": other_files[:30],
    }


def analyze_conflicts(tr: dict[str, Any], rr: dict[str, Any]) -> dict[str, Any]:
    tr_non_loc = set(tr["non_loc_files"])
    rr_non_loc = set(rr["non_loc_files"])
    tr_loc = set(tr["loc_files"])
    rr_loc = set(rr["loc_files"])

    # 1. 文件级冲突
    file_conflicts_non_loc = sorted(tr_non_loc & rr_non_loc)
    file_conflicts_loc = sorted(tr_loc & rr_loc)

    # 2. 定义键级冲突
    key_conflicts: dict[str, list[dict[str, Any]]] = {}
    for cat in (
        "building_groups",
        "state_traits",
        "on_actions",
        "scripted_effects",
        "modifier_type_definitions",
        "static_modifiers",
        "game_rules",
    ):
        tr_keys = tr["top_keys"].get(cat, {})
        rr_keys = rr["top_keys"].get(cat, {})
        common = sorted(set(tr_keys.keys()) & set(rr_keys.keys()))
        if common:
            key_conflicts[cat] = [
                {
                    "key": k,
                    "tech_res": tr_keys[k],
                    "real_resources": rr_keys[k],
                }
                for k in common
            ]
        else:
            key_conflicts[cat] = []

    # 3. defines 键级冲突（展开 Section.KEY）
    tr_defs = tr["defines"]
    rr_defs = rr["defines"]
    common_defs = sorted(set(tr_defs.keys()) & set(rr_defs.keys()))
    defines_conflicts = [
        {
            "key": k,
            "tech_res": tr_defs[k],
            "real_resources": rr_defs[k],
        }
        for k in common_defs
    ]

    # 4. 州覆盖校验（Tech & Res 引用的 STATE_* 是否存在于真实资源 map_data 中）
    rr_land_states = set(rr["land_states"].keys())
    tr_ref_states = set(tr["all_referenced_states"])
    missing_states_in_rr = sorted(tr_ref_states - rr_land_states)

    # 5. 重叠资源逐州对比（尤其是 building_copper_mine）
    overlapping_resources: dict[str, Any] = {}
    tr_res_keys = set(tr["injected_resources"].keys())
    rr_res_keys = set(rr["resource_total_by_state"].keys())
    for rtype in sorted(tr_res_keys & rr_res_keys):
        rr_map = rr["resource_total_by_state"][rtype]
        tr_map: dict[str, int] = {}
        for tier in tr["injected_resources"][rtype]["tiers"]:
            pass
        # 重建每个州在 Tech & Res 中的注入值
        # 直接从 stats 之外还原：利用 resource_tiers 中的数据不完整，我们从脚本再重算或让 scan_tech_and_res 保存
        tr_by_state = tr["_injected_state_map"][rtype]
        rr_states = set(rr_map.keys())
        tr_states = set(tr_by_state.keys())
        both = sorted(rr_states & tr_states)
        only_rr = sorted(rr_states - tr_states)
        only_tr = sorted(tr_states - rr_states)
        top_combined = sorted(
            [
                {
                    "state": st,
                    "real_resources_total": rr_map.get(st, 0),
                    "real_resources_discovered": rr["resource_discovered_by_state"][rtype].get(st, 0),
                    "real_resources_undiscovered": rr["resource_undiscovered_by_state"][rtype].get(st, 0),
                    "tech_res_injected": tr_by_state.get(st, 0),
                    "combined_if_unpatched": rr_map.get(st, 0) + tr_by_state.get(st, 0),
                }
                for st in (rr_states | tr_states)
            ],
            key=lambda x: (-x["combined_if_unpatched"], x["state"]),
        )[:15]
        overlapping_resources[rtype] = {
            "real_resources_state_count": len(rr_states),
            "tech_res_state_count": len(tr_states),
            "overlap_state_count": len(both),
            "only_in_real_resources_count": len(only_rr),
            "only_in_tech_res_count": len(only_tr),
            "real_resources_total_levels": sum(rr_map.values()),
            "tech_res_total_levels": sum(tr_by_state.values()),
            "combined_total_if_unpatched": sum(rr_map.values()) + sum(tr_by_state.values()),
            "top_15_combined_states": top_combined,
        }

    # 6. 机制级联动排查：哪些 Tech & Res 资源建筑继承了 bg_mining
    bg_map = tr["building_groups"]
    inherited_bg_mining: list[dict[str, Any]] = []
    for bname, binfo in sorted(tr["resource_buildings"].items()):
        bg = binfo["building_group"]
        ancestors = binfo["bg_ancestors"]
        if bg == "bg_mining" or "bg_mining" in ancestors:
            inherited_bg_mining.append(
                {
                    "building": bname,
                    "building_group": bg,
                    "ancestors": ancestors,
                    "unlocking_technologies": binfo["unlocking_technologies"],
                    "injected_by_tr_script": bname in tr_res_keys,
                }
            )

    return {
        "file_conflicts": {
            "non_localization": file_conflicts_non_loc,
            "localization": file_conflicts_loc,
        },
        "key_conflicts": key_conflicts,
        "defines_conflicts": defines_conflicts,
        "missing_tr_states_in_real_resources": missing_states_in_rr,
        "overlapping_resources": overlapping_resources,
        "tech_res_buildings_inheriting_bg_mining": inherited_bg_mining,
    }


def main() -> int:
    for p in (TECH_RES_DIR, REAL_RES_DIR):
        if not p.exists():
            print(f"[ERROR] 参考目录不存在: {p}", file=sys.stderr)
            return 1

    print("正在扫描 Tech & Res...")
    tr_data = scan_tech_and_res(TECH_RES_DIR)

    # 辅助保存逐州注入表（供冲突对比，写入 JSON 前移除冗余字段）
    creation_blk, _ = parse_pdx_file(
        TECH_RES_DIR / "common" / "scripted_effects" / "ztr_resource_creation_scripts.txt"
    )
    injected_state_map: dict[str, Counter[str]] = defaultdict(Counter)
    for eff_name, _, eff_blk in creation_blk.pairs:
        if eff_name == "create_tech_and_res_resource_deposits" or not isinstance(eff_blk, PdxBlock):
            continue
        for eb in eff_blk.get_all("every_state_region"):
            if not isinstance(eb, PdxBlock):
                continue
            lim = eb.get_first("limit")
            states = extract_all_state_refs_from_block(lim) if isinstance(lim, PdxBlock) else []
            for rc in collect_resource_blocks_recursive(eb):
                rt = rc.get_first("type")
                amt = to_number(rc.get_first("amount"))
                if rt and amt is not None:
                    for st in states:
                        injected_state_map[rt][st] += int(amt)
    tr_data["_injected_state_map"] = {k: dict(v) for k, v in injected_state_map.items()}

    print("正在扫描 真实资源储量&耕地...")
    rr_data = scan_real_resources(REAL_RES_DIR)

    print("正在分析冲突点与数据集...")
    conflicts = analyze_conflicts(tr_data, rr_data)
    datasets_info = scan_datasets(DATASETS_DIR)

    # 清理内部大字典后写出完整报告 JSON
    tr_export = {k: v for k, v in tr_data.items() if k != "_injected_state_map"}
    rr_export = {
        k: v
        for k, v in rr_data.items()
        if k
        not in (
            "land_states",
            "resource_total_by_state",
            "resource_discovered_by_state",
            "resource_undiscovered_by_state",
        )
    }

    report = {
        "tech_and_res": tr_export,
        "real_resources": rr_export,
        "conflicts": conflicts,
        "datasets": datasets_info,
    }

    REPORT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # 打印控制台摘要
    print("\n" + "=" * 72)
    print("扫描完成！解析警告统计:")
    print(f"  Tech & Res 解析警告数: {len(tr_data['parse_warnings'])}")
    print(f"  真实资源   解析警告数: {len(rr_data['parse_warnings'])}")
    print(f"  报告已写入: {REPORT_JSON_PATH}")

    print("\n--- Tech & Res 建筑组 (building_groups) ---")
    for bg_name, bg in sorted(tr_data["building_groups"].items()):
        print(
            f"  [{bg['prefix']}] {bg_name} | parent={bg['parent_group']} | "
            f"default={bg['default_building']} | capped={bg['capped_by_resources']} | "
            f"disc={bg['discoverable_resource']} | always={bg['always_possible']} | file={bg['file']}"
        )

    print("\n--- Tech & Res 资源建筑 (resource_buildings) ---")
    for bname, b in sorted(tr_data["resource_buildings"].items()):
        print(
            f"  [{b['prefix']}] {bname} | bg={b['building_group']} | "
            f"techs={b['unlocking_technologies']} | goods={b['produced_goods']} | file={b['file']}"
        )

    print("\n--- Tech & Res 脚本注入资源统计 ---")
    for rtype, info in sorted(tr_data["injected_resources"].items()):
        st = info["stats"]
        print(
            f"  {rtype}: 州数={st['state_count']}, 总等级={st['total']}, "
            f"均值={st['mean']}, 中位数={st['median']}, 最大={st['max']} ({st['max_state']}), "
            f"重复州={len(info['duplicate_or_multi_tier_states'])}, "
            f"触发={info['trigger_mode']} {info['trigger_techs']}"
        )

    print("\n--- 真实资源 state_regions 统计 ---")
    srs = rr_data["state_regions_summary"]
    print(f"  陆地州={srs['land_state_count']}, 海域={srs['sea_state_count']}, 旧版discoverable_resources块={srs['legacy_discoverable_resources_blocks']}")
    ar = srs["arable_land_stats"]
    print(f"  arable_land: 州数={ar['state_count']}, 总耕地={ar['total']}, 均值={ar['mean']}, 最大={ar['max']} ({ar['max_state']})")
    for rtype, cinfo in srs["capped_resources"].items():
        print(f"  [capped] {rtype}: 州数={cinfo['state_count']}, 总等级={cinfo['total']}, 最大={cinfo['max']} ({cinfo['max_state']})")
    for rtype, rinfo in srs["resource_blocks"].items():
        st = rinfo["stats"]
        print(
            f"  [resource] {rtype}: 州数={st['state_count']}, 总等级={st['total']} "
            f"(已发现={rinfo['discovered_total']}, 未发现={rinfo['undiscovered_total']}, 占比={rinfo['discovered_ratio_pct']}%), "
            f"最大={st['max']} ({st['max_state']}), depleted={rinfo['depleted_types']}"
        )

    print("\n--- 冲突摘要 ---")
    print(f"  非本地化文件冲突: {conflicts['file_conflicts']['non_localization']}")
    print(f"  本地化文件冲突:   {conflicts['file_conflicts']['localization']}")
    for cat, items in conflicts["key_conflicts"].items():
        print(f"  键冲突[{cat}]: {[x['key'] for x in items]}")
    print(f"  defines 键冲突: {[x['key'] for x in conflicts['defines_conflicts']]}")
    print(f"  Tech & Res 引用但真实资源缺失的州: {conflicts['missing_tr_states_in_real_resources']}")
    for rtype, ov in conflicts["overlapping_resources"].items():
        print(
            f"  重叠资源[{rtype}]: 真实资源={ov['real_resources_total_levels']}({ov['real_resources_state_count']}州), "
            f"Tech&Res={ov['tech_res_total_levels']}({ov['tech_res_state_count']}州), "
            f"重合州={ov['overlap_state_count']}, 叠加后总等级={ov['combined_total_if_unpatched']}"
        )
    print(f"  Datasets xlsx 数量: {datasets_info.get('xlsx_count', 0)}")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
