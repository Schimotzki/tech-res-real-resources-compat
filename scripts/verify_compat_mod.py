#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Victoria 3 (1.15) 兼容补丁 Mod 独立自动化校验脚本（定量地质水文模型版）。
执行全量断言验证：
1. 语法与括号闭合零警告 + JSON 合法性
2. 676 个陆地州完整性与原版储量/耕地零漂移
3. 铜矿历史开局保底准确性（仅 5 州精确补足，全图无重复铜矿块）
4. 6 种 Tech & Res 新矿产与淡水厂逐州数值与 computed_resources.json 100% 精确匹配
5. 7 份可审计 CSV 数据表完整性 + 现实地质地理排名常识断言
6. building_groups、scripted_effects、defines、state_traits 冲突修复验证
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import analyze_mods as am  # noqa: E402
import build_compat_mod as bcm  # noqa: E402


def fail(msg: str) -> None:
    raise AssertionError(msg)


def verify_syntax_and_metadata(mod_dir: Path) -> None:
    meta_fp = mod_dir / ".metadata" / "metadata.json"
    if not meta_fp.exists():
        fail(f"缺少 metadata.json: {meta_fp}")
    raw_meta = meta_fp.read_bytes()
    if raw_meta.startswith(b"\xef\xbb\xbf"):
        fail(f"metadata.json 不应包含 UTF-8 BOM: {meta_fp}")
    meta = json.loads(raw_meta.decode("utf-8"))
    for req_field in ("name", "id", "version", "supported_game_version", "game_custom_data"):
        if req_field not in meta:
            fail(f"metadata.json 缺少字段: {req_field}")
    if meta["supported_game_version"] != "1.15.*":
        fail(f"supported_game_version 异常: {meta['supported_game_version']}")
    rels = meta.get("relationships", [])
    if not any(isinstance(r, dict) and r.get("rel_type") == "dependency" and r.get("id") == "tech.res" for r in rels):
        fail(f"metadata.json relationships 缺少对 tech.res 的 dependency 声明: {rels}")
    if meta.get("picture") != "thumbnail.png":
        fail(f"metadata.json picture 字段异常: {meta.get('picture')}")
    thumb_fp = mod_dir / "thumbnail.png"
    if not thumb_fp.exists():
        fail(f"缺少模组封面: {thumb_fp}")
    if thumb_fp.stat().st_size >= 1_000_000:
        fail(f"thumbnail.png 超过 Steam 1MB 上限: {thumb_fp.stat().st_size} bytes")
    with Image.open(thumb_fp) as thumb_im:
        thumb_im.verify()

    txt_files = sorted(mod_dir.rglob("*.txt"))
    if not txt_files:
        fail("mod 目录下未生成任何 .txt 文件")
    for fp in txt_files:
        raw_bytes = fp.read_bytes()
        if not raw_bytes.startswith(b"\xef\xbb\xbf"):
            fail(f"文件缺少 UTF-8 BOM: {fp}")
        _, w = am.parse_pdx_file(fp)
        if w != 0:
            fail(f"文件存在未闭合括号或语法警告 ({w}): {fp}")

    req_disc_keys = (
        "building_bauxite_mine_discovered_resource",
        "building_commonores_mine_discovered_resource",
        "building_advancedores_mine_discovered_resource",
        "building_uranium_mine_discovered_resource",
        "building_rare_earths_mine_discovered_resource",
        "building_natural_gas_rig_discovered_resource",
        "bg_water_farms",
        "bg_uranium_mining",
    )
    lang_codes = (
        "simp_chinese",
        "english",
        "braz_por",
        "french",
        "german",
        "japanese",
        "korean",
        "polish",
        "russian",
        "spanish",
        "turkish",
    )
    loc_checks = [
        (lc, f"ztr_rr_discovered_resources_l_{lc}.yml", f"l_{lc}:")
        for lc in lang_codes
    ]
    for lang_code, fname, header in loc_checks:
        loc_fp = mod_dir / "localization" / lang_code / fname
        if not loc_fp.exists():
            fail(f"缺少本地化文件: {loc_fp}")
        loc_bytes = loc_fp.read_bytes()
        if not loc_bytes.startswith(b"\xef\xbb\xbf"):
            fail(f"本地化文件缺少 UTF-8 BOM: {loc_fp}")
        loc_text = loc_bytes.decode("utf-8-sig")
        if not loc_text.lstrip().startswith(header):
            fail(f"本地化文件头错误: {loc_fp}")
        for dk in req_disc_keys:
            if f"{dk}:0 " not in loc_text:
                fail(f"本地化文件 {loc_fp} 缺少键 {dk}:0")

    print(f"[PASS] 语法、UTF-8 BOM、11 语种本地化与元数据检查通过（共检查 {len(txt_files)} 个 .txt 与 {len(loc_checks)} 个 .yml，0 警告）")


def _resolve_repo_path(raw_path: str) -> Path:
    fp = Path(raw_path)
    return fp if fp.is_absolute() else (bcm.PROJECT_ROOT / fp)


def verify_csv_and_geological_realism(computed_data: dict[str, Any]) -> None:
    for rtype, m_res in computed_data["minerals"].items():
        csv_fp = _resolve_repo_path(m_res["csv_file"])
        if not csv_fp.exists():
            fail(f"缺少 CSV 数据表: {csv_fp}")
    fw_csv = _resolve_repo_path(computed_data["freshwater"]["csv_file"])
    if not fw_csv.exists():
        fail(f"缺少淡水 CSV 数据表: {fw_csv}")

    # 现实地质地理排名校验
    baux_top1 = computed_data["minerals"]["building_bauxite_mine"]["top_10_countries"][0]["country"]
    if baux_top1 != "几内亚":
        fail(f"铝土矿全球第一应为几内亚，实际为: {baux_top1}")

    u_top3 = {x["country"] for x in computed_data["minerals"]["building_uranium_mine"]["top_10_countries"][:3]}
    if u_top3 != {"澳大利亚", "加拿大", "哈萨克斯坦"}:
        fail(f"铀矿前三应为 澳大利亚/加拿大/哈萨克斯坦，实际为: {u_top3}")

    re_top1 = computed_data["minerals"]["building_rare_earths_mine"]["top_10_countries"][0]["country"]
    if re_top1 != "中华人民共和国":
        fail(f"稀土全球第一应为中国，实际为: {re_top1}")

    gas_top4 = {x["country"] for x in computed_data["minerals"]["building_natural_gas_rig"]["top_10_countries"][:4]}
    if not {"俄罗斯", "伊朗", "阿拉伯联合酋长国", "美国"}.issubset(gas_top4):
        fail(f"天然气前四未覆盖俄/伊/阿联酋(卡塔尔)/美: {gas_top4}")

    fw_top1_state = computed_data["freshwater"]["top_10_states"][0]["state"]
    if fw_top1_state != "STATE_AMAZONAS":
        fail(f"淡水资源单州第一应为亚马逊(STATE_AMAZONAS)，实际为: {fw_top1_state}")

    # v2.3.0 水文物理合理性断言（贝加尔湖/五大湖/尼罗河/两湖平原/塔里木/116水电州）
    fw_vals = computed_data["freshwater"]["state_values"]
    irk, bur = fw_vals["STATE_IRKUTSK"], fw_vals["STATE_BURYATIA"]
    if bur < 75 or max(irk, bur) / min(irk, bur) > 1.35:
        fail(f"贝加尔湖两岸水厂失衡: STATE_IRKUTSK={irk}, STATE_BURYATIA={bur}")
    ont, mic = fw_vals["STATE_ONTARIO"], fw_vals["STATE_MICHIGAN"]
    if mic < 75 or max(ont, mic) / min(ont, mic) > 1.50:
        fail(f"五大湖两岸水厂失衡: STATE_ONTARIO={ont}, STATE_MICHIGAN={mic}")
    nile = [fw_vals["STATE_LOWER_EGYPT"], fw_vals["STATE_MIDDLE_EGYPT"], fw_vals["STATE_UPPER_EGYPT"]]
    if min(nile) < 40 or max(nile) / min(nile) > 1.35:
        fail(f"尼罗河埃及干流连续性异常: {nile}")
    if fw_vals["STATE_YANGHO"] < 35:
        fail(f"韩国两湖平原水厂过低: STATE_YANGHO={fw_vals['STATE_YANGHO']}")
    if fw_vals["STATE_TIANSHAN"] > 38:
        fail(f"塔里木盆地荒漠水厂偏高: STATE_TIANSHAN={fw_vals['STATE_TIANSHAN']}")
    if len(computed_data["freshwater"]["hydroelectric_states"]) != 116:
        fail(f"水电州数量应为 116，实际: {len(computed_data['freshwater']['hydroelectric_states'])}")

    print("[PASS] 7 份 CSV 数据表完整性、现实地质排名与 v2.3.0 水文物理校验通过")


def verify_state_regions_and_resources(
    mod_dir: Path, rr_dir: Path, tr_dir: Path, computed_data: dict[str, Any]
) -> None:
    rr_data = am.scan_real_resources(rr_dir)
    rr_land = rr_data["land_states"]
    hist_levels = bcm.load_tr_history_buildings(tr_dir)

    out_sr_dir = mod_dir / "map_data" / "state_regions"
    out_files = sorted(p.name for p in out_sr_dir.glob("*.txt"))
    expected_files = sorted(
        p.name for p in (rr_dir / "map_data" / "state_regions").glob("*.txt") if p.name != "99_seas.txt"
    )
    if out_files != expected_files:
        fail(f"state_regions 文件清单不一致: got={out_files}, expected={expected_files}")

    mod_land: dict[str, dict[str, Any]] = {}
    for fname in out_files:
        blk, _ = am.parse_pdx_file(out_sr_dir / fname)
        for st_name, _, st_blk in blk.pairs:
            if not isinstance(st_blk, am.PdxBlock):
                continue
            arable = am.to_number(st_blk.get_first("arable_land"))
            traits_blk = st_blk.get_first("traits")
            traits_list = [str(x) for x in traits_blk.items] if isinstance(traits_blk, am.PdxBlock) else []
            if len(traits_list) != len(set(traits_list)):
                dup = [k for k, c in Counter(traits_list).items() if c > 1]
                fail(f"州 {st_name} 存在重复 traits: {dup}")

            capped_blk = st_blk.get_first("capped_resources")
            capped: dict[str, int] = {}
            if isinstance(capped_blk, am.PdxBlock):
                for ck, _, cv in capped_blk.pairs:
                    n = am.to_number(cv)
                    if n is not None:
                        if ck in capped:
                            fail(f"州 {st_name} capped_resources 存在重复键 {ck}")
                        capped[ck] = int(n)

            res_by_type: dict[str, dict[str, int]] = {}
            for rblk in st_blk.get_all("resource"):
                if not isinstance(rblk, am.PdxBlock):
                    continue
                rt = rblk.get_first("type")
                d = int(am.to_number(rblk.get_first("discovered_amount")) or 0)
                u = int(am.to_number(rblk.get_first("undiscovered_amount")) or 0)
                if rt in res_by_type:
                    fail(f"州 {st_name} 存在重复的 resource 块 type={rt}")
                res_by_type[rt] = {"discovered": d, "undiscovered": u, "total": d + u}

            mod_land[st_name] = {
                "arable_land": int(arable) if arable is not None else None,
                "traits": traits_list,
                "capped": capped,
                "resources": res_by_type,
            }

    if set(mod_land.keys()) != set(rr_land.keys()):
        fail(f"陆地州集合不一致: diff={set(mod_land.keys()) ^ set(rr_land.keys())}")

    vanilla_res_types = {
        "building_coal_mine",
        "building_iron_mine",
        "building_lead_mine",
        "building_sulfur_mine",
        "building_gold_field",
        "building_oil_rig",
        "building_rubber_plantation",
    }
    expected_copper_patches = {
        "STATE_CHONGQING": 1,
        "STATE_NEW_JERSEY": 2,
        "STATE_PENNSYLVANIA": 5,
        "STATE_PROVENCE": 1,
        "STATE_RUHR": 1,
    }

    for st_name, rr_st in rr_land.items():
        m_st = mod_land[st_name]
        if m_st["arable_land"] != rr_st["arable_land"]:
            fail(f"{st_name} arable_land 漂移: {m_st['arable_land']} != {rr_st['arable_land']}")

        # 校验已清除全部非法/冗余 capped_resources = 0 条目，其余原版条目零漂移
        zero_capped = [k for k, v in m_st["capped"].items() if v <= 0]
        if zero_capped:
            fail(f"{st_name} capped_resources 存在非法 <= 0 条目: {zero_capped}")
        m_capped_no_water = {k: v for k, v in m_st["capped"].items() if k != "building_water_plant"}
        rr_capped_positive = {k: v for k, v in rr_st["capped_resources"].items() if v > 0}
        if m_capped_no_water != rr_capped_positive:
            fail(f"{st_name} 原版 capped_resources 漂移: got={m_capped_no_water}, expected={rr_capped_positive}")

        # 校验全图不存在总储量 <= 0 的空 resource 块
        zero_res = [rt for rt, rv in m_st["resources"].items() if rv["total"] <= 0]
        if zero_res:
            fail(f"{st_name} 存在总储量 <= 0 的无效空 resource 块: {zero_res}")

        rr_res_map = {r["type"]: r for r in rr_st["resources"]}
        for rt in vanilla_res_types:
            rr_r = rr_res_map.get(rt)
            if rr_r is not None and (rr_r["discovered_amount"] + rr_r["undiscovered_amount"]) <= 0:
                rr_r = None  # P1-1: ERWR 源中的 0/0 无效空块（如 STATE_JUJUY 金矿田）已在兼容包中合法清理
            m_r = m_st["resources"].get(rt)
            if (rr_r is None) != (m_r is None):
                fail(f"{st_name} {rt} 存在性改变")
            if rr_r is not None and m_r is not None:
                if m_r["discovered"] != rr_r["discovered_amount"] or m_r["undiscovered"] != rr_r["undiscovered_amount"]:
                    fail(f"{st_name} {rt} 数值漂移")

        rr_cu = rr_res_map.get("building_copper_mine")
        m_cu = m_st["resources"].get("building_copper_mine")
        if st_name in expected_copper_patches:
            if rr_cu is not None:
                fail(f"预期 {st_name} 原无铜矿块")
            if not m_cu or m_cu["discovered"] != expected_copper_patches[st_name] or m_cu["undiscovered"] != 0:
                fail(f"{st_name} 铜矿历史保底错误: {m_cu}")
        else:
            if (rr_cu is None) != (m_cu is None):
                fail(f"{st_name} 非保底州铜矿存在性改变")
            if rr_cu and m_cu:
                if m_cu["discovered"] != rr_cu["discovered_amount"] or m_cu["undiscovered"] != rr_cu["undiscovered_amount"]:
                    fail(f"{st_name} 铜矿数值漂移")

    # 逐州核对 6 种新矿产与 computed_resources.json 精确一致
    late_types = {
        "building_bauxite_mine",
        "building_advancedores_mine",
        "building_natural_gas_rig",
        "building_uranium_mine",
        "building_rare_earths_mine",
    }
    for rtype, m_res in computed_data["minerals"].items():
        expected_map = m_res["state_values"]
        actual_map = {st: m["resources"][rtype] for st, m in mod_land.items() if rtype in m["resources"]}
        if set(actual_map.keys()) != set(expected_map.keys()):
            fail(f"{rtype} 州集合与计算表不符")
        for st, exp in expected_map.items():
            act = actual_map[st]
            if act["discovered"] != exp["discovered"] or act["undiscovered"] != exp["undiscovered"]:
                fail(f"{rtype} @ {st} 数值不匹配: actual={act}, expected={exp}")
        if rtype in late_types and sum(v["discovered"] for v in actual_map.values()) != 0:
            fail(f"后期矿产 {rtype} 初始已发现应全为 0")

    # 校验开局历史建筑 (commonores 21 州 & copper 12 州)
    for btype in ("building_commonores_mine", "building_copper_mine"):
        for st_name, hist_lvl in hist_levels.get(btype, {}).items():
            m_st = mod_land[st_name]
            disc_avail = m_st["resources"].get(btype, {}).get("discovered", 0) + m_st["capped"].get(btype, 0)
            if disc_avail < hist_lvl:
                fail(f"历史开局 {btype} @ {st_name} 需要 {hist_lvl}，但开局仅可用 {disc_avail}")

    # 校验淡水厂 676 州与 computed_resources.json 一致 + 116 水电州特质
    fw_expected = computed_data["freshwater"]["state_values"]
    for st, exp_w in fw_expected.items():
        act_w = mod_land[st]["capped"].get("building_water_plant")
        if act_w != exp_w:
            fail(f"淡水厂 @ {st} 不匹配: actual={act_w}, expected={exp_w}")
    for st in computed_data["freshwater"]["hydroelectric_states"]:
        if "state_trait_hydroelectric_water_deposits" not in mod_land[st]["traits"]:
            fail(f"水电州 {st} 缺失 state_trait_hydroelectric_water_deposits")

    # 校验 P1-2 / P1-3 补回的黄河与南美原版特质
    for st, req_traits in bcm.UPSTREAM_TRAIT_RESTORATIONS.items():
        for tr in req_traits:
            if tr not in mod_land[st]["traits"]:
                fail(f"修复州 {st} 缺失补回特质 {tr}")

    mineral_trait_pat = re.compile(
        r"^state_trait_(nano|small|medium|big|huge)_(bauxite|commonores|advancedores|uranium|rare_earths|natural_gas)_"
    )
    for st_name, m_st in mod_land.items():
        bad_traits = [t for t in m_st["traits"] if mineral_trait_pat.match(t)]
        if bad_traits:
            fail(f"州 {st_name} 仍残留冗余矿产富矿特质: {bad_traits}")

    print(
        "[PASS] 676 陆地州、原版储量零漂移、5 州铜矿保底、6 种定量新矿产、水厂及无冗余矿产富矿特质验证通过"
    )


def verify_conflict_fixes(mod_dir: Path, computed_data: dict[str, Any]) -> None:
    bg_fp = mod_dir / "common" / "building_groups" / "ztr_rr_building_groups.txt"
    bg_blk, _ = am.parse_pdx_file(bg_fp)
    bg_map = {am.split_prefix_key(rk)[1]: rv for rk, _, rv in bg_blk.pairs}
    for req in ("bg_mining", "bg_water_farms", "bg_uranium_mining"):
        if req not in bg_map:
            fail(f"building_groups 缺少 {req}")
    if bg_map["bg_mining"].get_first("discoverable_resource") != "yes":
        fail("bg_mining 未开启 discoverable_resource = yes")
    if bg_map["bg_water_farms"].get_first("discoverable_resource") != "no":
        fail("bg_water_farms 未显式关闭 discoverable_resource = no")
    if bg_map["bg_water_farms"].get_first("capped_by_resources") != "yes":
        fail("bg_water_farms 未设置 capped_by_resources = yes")
    if bg_map["bg_uranium_mining"].get_first("always_possible") is not None:
        fail("bg_uranium_mining 不应保留 always_possible = yes")
    if bg_map["bg_uranium_mining"].get_first("discoverable_resource") != "yes":
        fail("bg_uranium_mining 未开启 discoverable_resource = yes")

    rc_fp = mod_dir / "common" / "scripted_effects" / "ztr_rr_resource_creation.txt"
    rc_text = rc_fp.read_text(encoding="utf-8")
    rc_code_only = "\n".join(line.split("#", 1)[0] for line in rc_text.splitlines())
    if "change_resource_potential" in rc_code_only:
        fail("ztr_rr_resource_creation.txt 代码体中仍然包含 change_resource_potential")
    rc_blk, _ = am.parse_pdx_file(rc_fp)
    if len(rc_blk.pairs) != 34:
        fail(f"ztr_rr_resource_creation.txt 应覆写 34 个 effect，实际 {len(rc_blk.pairs)}")

    # 验证全部 34 个 *_add_deposits 覆写块均为零语句空块
    for rk, _, rv in rc_blk.pairs:
        if not isinstance(rv, am.PdxBlock) or rv.pairs or rv.items:
            fail(f"deposit 覆写 {rk} 应为空块，实际非空")

    def_fp = mod_dir / "common" / "defines" / "ztr_rr_defines.txt"
    def_blk, _ = am.parse_pdx_file(def_fp)
    def_sections: dict[str, set[str]] = defaultdict(set)
    for sk, _, sv in def_blk.pairs:
        if not sk.startswith("@") and isinstance(sv, am.PdxBlock):
            for ik, _, _ in sv.pairs:
                def_sections[sk].add(ik)
    if "END_DATE" not in def_sections["NGame"]:
        fail("defines 缺少 NGame.END_DATE")
    if "POLLUTION_MAX" not in def_sections["NEconomy"] or "MIN_POPS_PER_PROFESSION" not in def_sections["NEconomy"]:
        fail("defines NEconomy 合并缺失")
    if "POP_GROWTH_STABLE_SOL" not in def_sections["NPops"] or "WORKING_ADULT_RATIO_BASE" not in def_sections["NPops"]:
        fail("defines NPops 合并缺失")
    if len(def_sections["NMilitary"]) != 3:
        fail(f"defines NMilitary 应有 3 项，实际 {def_sections['NMilitary']}")

    st_fp = mod_dir / "common" / "state_traits" / "ztr_rr_renewable_traits_fix.txt"
    st_blk, _ = am.parse_pdx_file(st_fp)
    if len(st_blk.pairs) != 33:
        fail(f"ztr_rr_renewable_traits_fix.txt 应包含 33 个 INJECT 特质，实际 {len(st_blk.pairs)}")
    st_keys = {raw_k for raw_k, _, _ in st_blk.pairs}
    if "INJECT:state_trait_anatolia_plateau" not in st_keys:
        fail("ztr_rr_renewable_traits_fix.txt 缺少 INJECT:state_trait_anatolia_plateau")

    # 校验 P0-1 / P0-2 游戏规则与开局钩子修复
    oa_fp = mod_dir / "common" / "on_actions" / "ztr_rr_on_actions.txt"
    oa_blk, _ = am.parse_pdx_file(oa_fp)
    oa_keys = [rk for rk, _, _ in oa_blk.pairs]
    if "on_game_started_after_lobby" not in oa_keys or "on_game_started" in oa_keys:
        fail(f"ztr_rr_on_actions.txt 必须挂在 on_game_started_after_lobby 而非 on_game_started: {oa_keys}")
    oa_text = oa_fp.read_text(encoding="utf-8-sig")
    if oa_text.count("ztr_rr_instant_discover_commonores = yes") < 2:
        fail("ztr_rr_on_actions.txt 缺少开局普通矿石即时发现调用")
    if oa_text.count("force_resource_discovery = building_commonores_mine") < 2:
        fail("ztr_rr_on_actions.txt 缺少普通矿石 global_diffusion 首轮扩散分支")

    eff_fp = mod_dir / "common" / "scripted_effects" / "ztr_rr_game_rule_effects.txt"
    eff_text = eff_fp.read_text(encoding="utf-8-sig")
    if eff_text.count("remove_modifier = ztr_rr_mineral_enclave_migration_mod") < 2:
        fail("ztr_rr_game_rule_effects.txt 缺少关闭飞地移民倾斜规则时的 else 兜底移除分支")

    print("[PASS] 建筑组隔离、34 个 deposit 全空覆写、defines 合并、33 个特质修复与 P0 游戏规则钩子检查通过")


def main() -> int:
    mod_dir = Path(bcm.CONFIG["output_mod_dir"])
    tr_dir = Path(bcm.CONFIG["tech_res_dir"])
    rr_dir = Path(bcm.CONFIG["real_res_dir"])
    comp_path = Path(bcm.CONFIG["computed_json_path"])

    if not comp_path.exists():
        fail(f"缺少计算结果文件: {comp_path}")
    computed_data = json.loads(comp_path.read_text(encoding="utf-8"))

    verify_syntax_and_metadata(mod_dir)
    verify_csv_and_geological_realism(computed_data)
    verify_state_regions_and_resources(mod_dir, rr_dir, tr_dir, computed_data)
    verify_conflict_fixes(mod_dir, computed_data)
    print("\nALL VERIFICATIONS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
