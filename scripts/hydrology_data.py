#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
《Tech & Res × 真实资源储量&耕地》水厂物理水文数据库（v2.3.0）。

设计目标（解决 v2.2 直接套用 TR 粗糙气候标签造成的“大湖两岸断崖”“干流跨界跳变”“地形水电充当降雨量”等问题）：
1. 彻底将“水力发电地形落差特质 (state_trait_hydroelectric_water_deposits)”与“降水径流气候带”剥离；
   水电特质仍严格保留原 116 州不变，但水厂水量改由物理年径流深、共享大淡水湖、过境大河客水与冰川液态系数决定。
2. 全部 116 个原 hydroelectric 州显式归类至 5 档真实降水径流带，同时修正 TR 原版错标（如韩国两湖、布里亚特、图瓦、塔里木盆地、尼罗河谷等）。
3. 显式建模世界主要大型淡水湖（贝加尔湖、北美五大湖、东非大湖群、拉多加/奥涅加湖、大熊/大奴/温尼伯湖、长江中下游大湖群、的喀喀湖、洞里萨湖等；严格排除里海/咸海/大盐湖等咸水湖）。
4. 显式量化主要大河干流客水（含补齐原版漏配的色楞格河、阿姆河/锡尔河、科罗拉多河等），以“径流衰减叠加”反映过境淡水可取水量。
"""

from __future__ import annotations

from typing import Any

# 5 档真实物理年均径流深（mm/yr）
RUNOFF_MM_BY_CLIMATE: dict[str, float] = {
    "hyper_arid": 18.0,   # 极干旱：撒哈拉、阿拉伯内陆、阿塔卡马、塔克拉玛干、尼罗河外围沙漠
    "arid": 70.0,         # 干旱/荒漠草原：中亚/内蒙高原/澳洲内陆/美国西南大盆地
    "sub_humid": 210.0,   # 半湿润/温带草原与亚寒带泰加林：欧亚草原、外贝加尔、华北、伊比利亚内陆
    "humid": 520.0,       # 湿润温带/亚热带季风与海洋性气候：西欧、北美东部、东亚湿润区、东非高地
    "very_humid": 1200.0, # 极湿润：热带雨林与强季风迎风坡（亚马逊、刚果、马来群岛、孟加拉、阿拉斯加东南/哥伦比亚）
}

CLIMATE_LABEL_ZH: dict[str, str] = {
    "hyper_arid": "极干旱荒漠",
    "arid": "干旱半干旱",
    "sub_humid": "半湿润/泰加",
    "humid": "湿润温带/季风",
    "very_humid": "极湿润/雨林",
}

# 显式降水径流带覆盖表：
# - 完整覆盖全部 116 个原 hydroelectric 州（100% 脱离地形落差标签干扰）
# - 顺带修正原版 TR 明显错标的气候带（如 STATE_YANGHO、STATE_BURYATIA、STATE_TIANSHAN 等）
CLIMATE_OVERRIDES: dict[str, str] = {
    # --- 116 个原 hydroelectric 州的真实降水气候带归类 ---
    "STATE_ALASKA": "humid",
    "STATE_ALTAI": "sub_humid",
    "STATE_AMHARA": "humid",
    "STATE_ANNAM": "very_humid",
    "STATE_ANTIOQUIA": "very_humid",
    "STATE_ARAUCANIA": "humid",
    "STATE_ARMENIA": "sub_humid",
    "STATE_ASSAM": "very_humid",
    "STATE_AUSTRIA": "humid",
    "STATE_AZERBAIJAN": "sub_humid",
    "STATE_BAS_CONGO": "very_humid",
    "STATE_BAVARIA": "humid",
    "STATE_BOSNIA": "humid",
    "STATE_BRITISH_COLUMBIA": "humid",
    "STATE_CAJAMARCA": "humid",
    "STATE_CALIFORNIA": "sub_humid",
    "STATE_CAMBODIA": "very_humid",
    "STATE_CAUCA": "very_humid",
    "STATE_CHELYABINSK": "sub_humid",
    "STATE_CHIANG_MAI": "humid",
    "STATE_CHIAPAS": "very_humid",
    "STATE_CHONGQING": "humid",
    "STATE_CONGO": "very_humid",
    "STATE_CUNDINAMARCA": "very_humid",
    "STATE_DAGESTAN": "sub_humid",
    "STATE_DALMATIA": "humid",
    "STATE_EASTERN_HIMALAYAS": "very_humid",
    "STATE_EASTERN_HUBEI": "humid",
    "STATE_EASTERN_NEW_GUINEA": "very_humid",
    "STATE_EASTERN_NORWAY": "humid",
    "STATE_EAST_BORNEO": "very_humid",
    "STATE_EAST_SWITZERLAND": "humid",
    "STATE_ECUADOR": "very_humid",
    "STATE_ERZURUM": "sub_humid",
    "STATE_FUJIAN": "very_humid",
    "STATE_GREATER_CAUCASUS": "humid",
    "STATE_GUANGXI": "very_humid",
    "STATE_GUAYANA": "very_humid",
    "STATE_GUERRERO": "humid",
    "STATE_GUIZHOU": "humid",
    "STATE_HIGHLANDS": "humid",
    "STATE_HIMALAYAS": "humid",
    "STATE_HUNAN": "humid",
    "STATE_ICELAND": "humid",
    "STATE_IRKUTSK": "sub_humid",
    "STATE_KACHIN": "very_humid",
    "STATE_KARS": "sub_humid",
    "STATE_KASHMIR": "sub_humid",
    "STATE_KASTAMONU": "humid",
    "STATE_KATANGA": "humid",
    "STATE_KRASNOYARSK": "sub_humid",
    "STATE_KYUSHU": "very_humid",
    "STATE_LAOS": "very_humid",
    "STATE_LA_PAZ": "humid",
    "STATE_LOMBARDY": "humid",
    "STATE_LOS_RIOS": "very_humid",
    "STATE_LUZON": "very_humid",
    "STATE_MACEDONIA": "sub_humid",
    "STATE_MANDALAY": "humid",
    "STATE_MEKONG": "very_humid",
    "STATE_MINAS_GERAIS": "humid",
    "STATE_MINDANAO": "very_humid",
    "STATE_MOCAMBIQUE": "humid",
    "STATE_MONTENEGRO": "humid",
    "STATE_MYSORE": "humid",
    "STATE_NEWFOUNDLAND": "humid",
    "STATE_NEW_SOUTH_WALES": "sub_humid",
    "STATE_NEW_YORK": "humid",
    "STATE_NORRLAND": "sub_humid",
    "STATE_NORTHERN_NORWAY": "humid",
    "STATE_NORTH_BORNEO": "very_humid",
    "STATE_NORTH_ISLAND": "humid",
    "STATE_OAXACA": "humid",
    "STATE_ONTARIO": "sub_humid",
    "STATE_OREGON": "humid",
    "STATE_OROMIA": "humid",
    "STATE_PARANA": "humid",
    "STATE_PATAGONIA": "arid",
    "STATE_PERM": "sub_humid",
    "STATE_PIEDMONT": "humid",
    "STATE_QUEBEC": "sub_humid",
    "STATE_RIO_GRANDE_DO_SUL": "humid",
    "STATE_SANTA_CATARINA": "humid",
    "STATE_SHAN_STATES": "humid",
    "STATE_SHIKOKU": "very_humid",
    "STATE_SICHUAN": "humid",
    "STATE_SLOVENIA": "humid",
    "STATE_SOUTH_ISLAND": "humid",
    "STATE_SOUTH_TYROL": "humid",
    "STATE_STYRIA": "humid",
    "STATE_TANGANYIKA": "humid",
    "STATE_TASMANIA": "humid",
    "STATE_TENASSERIM": "very_humid",
    "STATE_TENNESSEE": "humid",
    "STATE_TOHOKU": "humid",
    "STATE_TOKAI": "very_humid",
    "STATE_TONKIN": "very_humid",
    "STATE_TRABZON": "very_humid",
    "STATE_TRAVANCORE": "very_humid",
    "STATE_TYROL": "humid",
    "STATE_UFA": "sub_humid",
    "STATE_UGANDA": "humid",
    "STATE_URAL": "sub_humid",
    "STATE_VERACRUZ": "very_humid",
    "STATE_WASHINGTON": "humid",
    "STATE_WESTERN_HUBEI": "humid",
    "STATE_WESTERN_NEW_GUINEA": "very_humid",
    "STATE_WESTERN_NORWAY": "very_humid",
    "STATE_WESTERN_SERBIA": "humid",
    "STATE_WEST_BORNEO": "very_humid",
    "STATE_WEST_SWITZERLAND": "humid",
    "STATE_WEST_VIRGINIA": "humid",
    "STATE_YUNNAN": "humid",
    "STATE_ZAMBEZIA": "humid",
    "STATE_ZAMBIA": "humid",
    "STATE_ZHEJIANG": "very_humid",

    # --- 显式修正原版 TR 气候错标州 ---
    "STATE_YANGHO": "humid",             # 韩国全罗道“两湖平原”，湿润季风稻作区（TR误标arid）
    "STATE_BURYATIA": "sub_humid",       # 贝加尔湖东岸外贝加尔森林草原（TR误标arid）
    "STATE_TUVA": "sub_humid",           # 叶尼塞河上游图瓦盆地森林草原（TR误标arid）
    "STATE_TIANSHAN": "hyper_arid",      # 塔克拉玛干沙漠/塔里木盆地（TR误标normal）
    "STATE_SOUTH_AUSTRALIA": "arid",     # 大部属澳洲干旱沙漠（TR误标normal）
    "STATE_LOWER_EGYPT": "hyper_arid",   # 埃及本土全境降水量极低，全靠尼罗河客水
    "STATE_MIDDLE_EGYPT": "hyper_arid",
    "STATE_UPPER_EGYPT": "hyper_arid",
    "STATE_DONGOLA": "hyper_arid",
    "STATE_QINGHAI": "arid",             # 青藏高原东北部干旱/半干旱高原（原arid偏低靠黄河+面积）
    "STATE_LHASA": "sub_humid",          # 雅鲁藏布江中下游河谷相对湿润于阿里
    "STATE_NGARI": "arid",
    "STATE_LEON": "sub_humid",           # 西班牙北部卡斯蒂利亚-莱昂（TR误标arid）
    "STATE_NEW_CASTILE": "sub_humid",    # 西班牙中部高原（TR误标arid）
    "STATE_UPPER_ANDALUSIA": "sub_humid",# 安达卢西亚地中海气候（TR误标arid）
    "STATE_SARDINIA": "sub_humid",       # 撒丁岛地中海气候（TR误标arid）
    "STATE_BALEARIC_ISLANDS": "sub_humid",
    "STATE_MURCIA": "arid",
    "STATE_MONTANA": "sub_humid",
    "STATE_WYOMING": "sub_humid",
    "STATE_NORTH_DAKOTA": "sub_humid",
    "STATE_SOUTH_DAKOTA": "sub_humid",
    "STATE_NEBRASKA": "sub_humid",
    "STATE_KANSAS": "sub_humid",
    "STATE_OKLAHOMA": "sub_humid",
    "STATE_TEXAS": "sub_humid",
    "STATE_NUNAVUT": "arid",
    "STATE_GREENLAND": "arid",
    "STATE_KOLYMA": "arid",
    "STATE_NORTH_CAROLINA": "humid",
    "STATE_VIRGINIA": "humid",
    "STATE_MARYLAND": "humid",
    "STATE_DELAWARE": "humid",
}

# 含以下极旱沙漠特质的州默认归 hyper_arid（除非在 CLIMATE_OVERRIDES 另有规定）
HYPER_ARID_DESERT_TRAITS: set[str] = {
    "state_trait_sahara_desert",
    "state_trait_arabian_desert",
    "state_trait_atacama_desert",
    "state_trait_gobi_desert",
    "state_trait_taklamakan_desert",
}


def resolve_base_climate(state_key: str, state_cat: dict[str, Any]) -> str:
    """返回剥离水电特质后的真实降水气候带 Key。"""
    if state_key in CLIMATE_OVERRIDES:
        return CLIMATE_OVERRIDES[state_key]

    traits = set(state_cat.get("traits", []))
    if traits & HYPER_ARID_DESERT_TRAITS:
        return "hyper_arid"
    if "state_trait_australian_desert" in traits or "state_trait_the_great_basin_desert" in traits:
        return "arid"

    raw_clim = state_cat.get("water_climate", "normal")
    mapping = {
        "arid": "arid",
        "normal": "sub_humid",
        "humid": "humid",
        "very_humid": "very_humid",
        "hydroelectric": "humid",  # 理论上所有116州已由 CLIMATE_OVERRIDES 覆盖，此处仅保底
    }
    return mapping.get(raw_clim, "sub_humid")


# ---------------------------------------------------------------------------
# 世界主要大型淡水湖共享水池（单位：等效可利用淡水 km3/yr）
# 严格排除里海、咸海、大盐湖、乌尔米耶湖等内陆咸水湖/盐沼
# 格式：{ lake_name: { state_key: shared_km3, ... } }
# ---------------------------------------------------------------------------
MAJOR_FRESHWATER_LAKES: dict[str, dict[str, float]] = {
    "贝加尔湖": {
        "STATE_IRKUTSK": 125.0,
        "STATE_BURYATIA": 125.0,
    },
    "北美五大湖": {
        "STATE_MICHIGAN": 130.0,
        "STATE_ONTARIO": 125.0,
        "STATE_WISCONSIN": 85.0,
        "STATE_NEW_YORK": 75.0,
        "STATE_MINNESOTA": 65.0,
        "STATE_OHIO": 60.0,
        "STATE_ILLINOIS": 55.0,
        "STATE_INDIANA": 45.0,
        "STATE_PENNSYLVANIA": 40.0,
    },
    "维多利亚湖": {
        "STATE_UGANDA": 70.0,
        "STATE_TANGANYIKA": 70.0,
        "STATE_RIFT_VALLEY": 65.0,
        "STATE_KENYA": 28.0,
    },
    "坦噶尼喀湖": {
        "STATE_TANGANYIKA": 55.0,
        "STATE_CONGO_ORIENTALE": 55.0,
        "STATE_KATANGA": 45.0,
        "STATE_ZAMBIA": 35.0,
    },
    "马拉维湖": {
        "STATE_MOCAMBIQUE": 40.0,
        "STATE_KAZEMBE": 35.0,
        "STATE_LINDI": 30.0,
        "STATE_ZAMBEZIA": 25.0,
    },
    "拉多加-奥涅加湖": {
        "STATE_INGRIA": 55.0,
        "STATE_WEST_KARELIA": 45.0,
        "STATE_EAST_KARELIA": 45.0,
        "STATE_NOVGOROD": 30.0,
    },
    "大熊-大奴-温尼伯湖": {
        "STATE_NORTHWEST_TERRITORIES": 90.0,
        "STATE_MANITOBA": 65.0,
    },
    "鄱阳-洞庭-太湖群": {
        "STATE_JIANGXI": 45.0,
        "STATE_HUNAN": 45.0,
        "STATE_SUZHOU": 38.0,
        "STATE_JIANGSU": 35.0,
        "STATE_ZHEJIANG": 30.0,
        "STATE_NANJING": 28.0,
    },
    "的喀喀湖": {
        "STATE_AREQUIPA": 35.0,
        "STATE_LA_PAZ": 35.0,
    },
    "洞里萨湖": {
        "STATE_CAMBODIA": 55.0,
    },
    "托巴湖": {
        "STATE_NORTH_SUMATRA": 30.0,
    },
    "兴凯湖": {
        "STATE_OUTER_MANCHURIA": 25.0,
        "STATE_NORTHERN_MANCHURIA": 25.0,
    },
}


# ---------------------------------------------------------------------------
# 世界主要大河干流过境客水映射（单位：等效可利用客水 km3/yr）
# 多条大河流经同一州时，按降序衰减叠加：r1 + 0.50*r2 + 0.25*r3
# ---------------------------------------------------------------------------
RIVER_TRAIT_KM3: dict[str, tuple[str, float]] = {
    "state_trait_amazon_river": ("亚马逊河", 220.0),
    "state_trait_congo_river": ("刚果河", 150.0),
    "state_trait_yangtze_river": ("长江", 110.0),
    "state_trait_ganges_river": ("恒河", 105.0),
    "state_trait_brahmaputra_river": ("布拉马普特拉河", 95.0),
    "state_trait_parana_river": ("巴拉那河", 85.0),
    "state_trait_yenisei_river": ("叶尼塞河", 80.0),
    "state_trait_lena_river": ("勒拿河", 75.0),
    "state_trait_mississippi_river": ("密西西比河", 75.0),
    "state_trait_mekong_river": ("湄公河", 70.0),
    "state_trait_ob_river": ("鄂毕河", 65.0),
    "state_trait_st_lawrence_river": ("圣劳伦斯河", 65.0),
    "state_trait_amur_river": ("黑龙江", 55.0),
    "state_trait_nile_river": ("尼罗河", 58.0),
    "state_trait_white_nile": ("白尼罗河", 48.0),
    "state_trait_volga_river": ("伏尔加河", 48.0),
    "state_trait_pearl_river": ("珠江", 48.0),
    "state_trait_indus_river": ("印度河", 45.0),
    "state_trait_danube_river": ("多瑙河", 42.0),
    "state_trait_zambezi_river": ("赞比西河", 40.0),
    "state_trait_niger_river": ("尼日尔河", 38.0),
    "state_trait_columbia_river": ("哥伦比亚河", 38.0),
    "state_trait_tigris_river": ("底格里斯河", 35.0),
    "state_trait_euphrates_river": ("幼发拉底河", 35.0),
    "state_trait_rhine_river": ("莱茵河", 35.0),
    "state_trait_angara_river": ("安加拉河", 32.0),
    "state_trait_ohio_river": ("俄亥俄河", 32.0),
    "state_trait_red_river": ("红河", 32.0),
    "sao_francisco_river": ("圣弗朗西斯科河", 30.0),
    "state_trait_paraguay_river": ("巴拉圭河", 30.0),
    "state_trait_yellow_river": ("黄河", 28.0),
    "state_trait_songhua_river": ("松花江", 28.0),
    "state_trait_northern_dvina_river": ("北德维纳河", 26.0),
    "state_trait_pechora_river": ("伯朝拉河", 26.0),
    "state_trait_missouri_river": ("密苏里河", 25.0),
    "state_trait_irtysh_river": ("额尔齐斯河", 25.0),
    "state_trait_kama_river": ("卡马河", 25.0),
    "state_trait_rhone_river": ("罗讷河", 24.0),
    "state_trait_dnieper_river": ("第聂伯河", 22.0),
    "state_trait_po_river": ("波河", 22.0),
    "state_trait_saskatchewan_river": ("萨斯喀彻温河", 22.0),
    "state_trait_uruguay_river": ("乌拉圭河", 22.0),
    "state_trait_usumacinta_river": ("乌苏马辛塔河", 22.0),
    "state_trait_athabasca_river": ("阿萨巴斯卡河", 22.0),
    "state_trait_oka_river": ("奥卡河", 20.0),
    "state_trait_godavari_river": ("戈达瓦里河", 20.0),
    "state_trait_don_river": ("顿河", 18.0),
    "state_trait_elbe_river": ("易北河", 18.0),
    "state_trait_loire_river": ("卢瓦尔河", 18.0),
    "state_trait_senegal_river": ("塞内加尔河", 18.0),
    "state_trait_murrary_river": ("墨累河", 18.0),
    "state_trait_darling_river": ("达令河", 12.0),
    "state_trait_vistula_river": ("维斯瓦河", 18.0),
    "state_trait_sava_river": ("萨瓦河", 18.0),
    "state_trait_drava_river": ("德拉瓦河", 16.0),
    "state_trait_ili_river": ("伊犁河", 16.0),
    "state_trait_rio_grande_river": ("格兰德河", 15.0),
    "state_trait_kapuas_river": ("卡普阿斯河", 24.0),
    "state_trait_musi_river": ("穆西河", 22.0),
    "state_trait_sarawak_river": ("砂拉越河", 18.0),
    "state_trait_neva_river": ("涅瓦河", 22.0),
}
DEFAULT_SMALL_RIVER_KM3 = 14.0

# 补充原版未写入 state_traits 的关键跨州大河干流/支流客水
EXTRA_STATE_RIVERS: dict[str, list[tuple[str, float]]] = {
    "STATE_BURYATIA": [("色楞格河", 30.0)],
    "STATE_URGA": [("色楞格河", 18.0)],
    "STATE_KHIVA": [("阿姆河", 28.0)],
    "STATE_TURKMENIA": [("阿姆河", 18.0)],
    "STATE_UZBEKIA": [("阿姆河/泽拉夫尚河", 24.0)],
    "STATE_TAJIKISTAN": [("阿姆河上游", 26.0)],
    "STATE_SYRDARYA": [("锡尔河", 26.0)],
    "STATE_FERGANA": [("锡尔河上游", 24.0)],
    "STATE_BLUE_NILE": [("青尼罗河", 48.0)],
    "STATE_EQUATORIA": [("白尼罗河", 48.0)],
    "STATE_DONGOLA": [("尼罗河", 52.0)],
    "STATE_ARIZONA": [("科罗拉多河", 16.0)],
    "STATE_UTAH": [("科罗拉多河", 14.0)],
    "STATE_SONORA": [("科罗拉多河下游", 14.0)],
    "STATE_TIANSHAN": [("塔里木河", 14.0)],
    "STATE_EAST_BENGAL": [("恒河-布拉马普特拉河口", 160.0)],
    "STATE_WEST_BENGAL": [("恒河下游", 110.0)],
    "STATE_PEGU": [("伊洛瓦底江下游", 75.0)],
    "STATE_MANDALAY": [("伊洛瓦底江", 65.0)],
    "STATE_MEKONG": [("湄公河三角洲", 95.0)],
    "STATE_OUTER_MANCHURIA": [("乌苏里江", 22.0)],
}


def compute_state_lake_km3(state_key: str) -> tuple[float, list[str]]:
    """计算单州从共享大型淡水湖获得的等效淡水体量 (km3/yr) 及湖名列表。"""
    total = 0.0
    names: list[str] = []
    for lake_name, members in MAJOR_FRESHWATER_LAKES.items():
        if state_key in members:
            total += members[state_key]
            names.append(lake_name)
    return total, names


def compute_state_river_km3(state_key: str, state_cat: dict[str, Any]) -> tuple[float, list[str]]:
    """计算单州大河干流客水 (km3/yr)，采用降序衰减避免重复加倍。"""
    items: list[tuple[str, float]] = []
    seen_labels: set[str] = set()
    for r_trait in state_cat.get("rivers", []):
        if r_trait in RIVER_TRAIT_KM3:
            r_name, km3 = RIVER_TRAIT_KM3[r_trait]
        else:
            r_name = r_trait.replace("state_trait_", "").replace("_", " ")
            km3 = DEFAULT_SMALL_RIVER_KM3
        items.append((r_name, km3))
        seen_labels.add(r_name)

    for r_name, km3 in EXTRA_STATE_RIVERS.get(state_key, []):
        if r_name not in seen_labels:
            items.append((r_name, km3))
            seen_labels.add(r_name)

    if not items:
        return 0.0, []

    items.sort(key=lambda x: (-x[1], x[0]))
    weights = (1.0, 0.50, 0.25, 0.12)
    total = sum(km3 * (weights[i] if i < len(weights) else 0.08) for i, (_, km3) in enumerate(items))
    return total, [name for name, _ in items[:3]]


def validate_hydrology_keys(valid_state_keys: set[str]) -> None:
    """校验所有硬编码州 Key 均严格存在于 states_catalog.json。"""
    bad: list[str] = []
    for sk in CLIMATE_OVERRIDES:
        if sk not in valid_state_keys:
            bad.append(f"CLIMATE_OVERRIDES:{sk}")
    for lake_name, members in MAJOR_FRESHWATER_LAKES.items():
        for sk in members:
            if sk not in valid_state_keys:
                bad.append(f"LAKES[{lake_name}]:{sk}")
    for sk in EXTRA_STATE_RIVERS:
        if sk not in valid_state_keys:
            bad.append(f"EXTRA_RIVERS:{sk}")
    if bad:
        raise RuntimeError(f"hydrology_data.py 存在无效 state_key: {bad}")
