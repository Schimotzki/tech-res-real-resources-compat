# [1.15] Tech & Res × Explorable Real-World Resources Compat (`v2.4.1`)

<p align="center">
  <a href="#english"><strong>English</strong></a> ·
  <a href="#简体中文"><strong>简体中文</strong></a> ·
  <a href="https://steamcommunity.com/sharedfiles/filedetails/?id=3850637387"><strong>Steam Workshop</strong></a> ·
  <a href="https://www.vic3database.org/en/playset/tr-rr-compat"><strong>Interactive Atlas &amp; 8K Maps (Playset)</strong></a>
</p>

<p align="center">
  <img src="assets/workshop_gallery/01_overview_poster.jpg" alt="Tech &amp; Res × Real-World Resources Compat Overview" width="920" />
</p>

---

<a id="english"></a>

## English

### Overview

**Tech & Res – Real Resources Compat** (`id: ztr.real.resources.compat`, `v2.4.1`) is a quantitative compatibility and geological-hydrological overhaul patch for **Victoria 3 (`1.15.*`)**.

It integrates the 6 new mineral & energy resources and freshwater plants introduced by **[`[1.15] Tech & Res`](https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460)** ([GitHub: `mattia2110/tech-and-res`](https://github.com/mattia2110/tech-and-res)) into **[`Explorable Real-World Resources`](https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359)** (or **[`Victorian Century`](https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272)**, which bundles it), recalculating all **676 land states** from authoritative **USGS, IAEA, Energy Institute (EI), and FAO AQUASTAT** reserves using the original nonlinear power-law compression model and native 1.15 resource discovery mechanics.

- **Steam Workshop**: https://steamcommunity.com/sharedfiles/filedetails/?id=3850637387
- **Interactive Web Database & 8K Map Bundles (Vic3Database Playset)**: https://www.vic3database.org/en/playset/tr-rr-compat *(supports layering with Tech & Res / VC, vanilla resource diffs, combined Excel/8K bundles, and multi-slot custom localization import; legacy `/tr-rr-compat/` links redirect automatically)*

### Load Order (Top to Bottom)

1. **[1.15] Tech & Res** ([Workshop `3472248460`](https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460))
2. **Explorable Real-World Resources** ([Workshop `3459869359`](https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359)) **OR** **Victorian Century (VC)** ([Workshop `3219394272`](https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272)) — *choose ONE only; VC already includes Real-World Resources*
3. *(Optional)* Localization mods
4. **[1.15] Tech & Res - Real Resources Compat** *(Always load last)*

### Key Features

- **Zero Drift on Base Resources & Upstream Trait Fixes**: Preserves 100% of *Explorable Real-World Resources*' arable land and vanilla extractable deposits across all 676 land states (plus 5 historical 1836 copper floor states required by Tech & Res starting buildings, and restores 18 accidentally dropped vanilla river/terrain traits such as the Yellow River and Brazilian `terra_roxa`).
- **Quantitative Geological & Hydrological Modeling**:
  - **6 Discoverable Minerals & Gas** (Bauxite, Uranium, Rare Earths, Natural Gas, Common Ores, Advanced Ores): State-by-state reserves mapped from USGS MCS, IAEA/NEA *Red Book*, and EI *Statistical Review*, compressed via a blended country-pool (70%) + standalone-state (30%) power-law formula.
  - **Physical Hydrology Water Plants (676 States)**: Decouples terrain hydroelectric potential (`116` states preserved via `state_trait_hydroelectric_water_deposits`) from freshwater supply. Models climatic runoff, FAO AQUASTAT TARWR calibration, major lakes (Baikal, Great Lakes, East African Lakes), and transboundary river mainstems (Amazon, Nile, Congo, Yangtze). Configured as fixed `capped_resources` (`discoverable_resource = no`).
- **3 Customizable Game Rules (`v2.4.x`)**:
  1. **New Mineral Discovery & AI Supply**: *Global Tech Diffusion* (default — zero 1836 spoilers; once any nation researches the mining tech, deposits worldwide including lagging AI states gradually discover over several years) / *Instant Global Discovery* / *Strict Per-Country*.
  2. **Distribution & Industrial Core Floor**: *Realistic Geology – Tuned* (default) / *Industrial Core Floor* (adds baseline bauxite, common ores, and rare earths to major industrial regions in USA, Europe, and Japan).
  3. **Mining Enclave Migration Pull**: *Enabled* (default — unlocked mining states under 1M pop gain migration attraction until reaching 1.5M) / *Disabled*.
- **Clean Conflict Resolution & 11-Language Localization**: Safely neutralizes all 34 dynamic `*_add_deposits` spawners in Tech & Res to prevent double-stacking, merges `defines`, patches 33 overlapping renewable-energy state traits, and ships with complete UTF-8 BOM localization for all 11 supported Victoria 3 languages.

### Quantitative Resource Summary (`v2.4.1`)

| Resource (`building_*`) | States | Global Total | Top States (Levels) | Primary Data Sources |
| :--- | ---: | ---: | :--- | :--- |
| **Bauxite** (`building_bauxite_mine`) | 112 | 16,501 | Guinea (2,080), Jamaica (926), Queensland (890), Pará (856) | USGS MCS / Geoscience Australia |
| **Uranium** (`building_uranium_mine`) | 70 | 6,000 | Syrdarya (378), Saskatchewan (377), South Australia (347) | IAEA & OECD/NEA *Uranium Red Book* |
| **Rare Earths** (`building_rare_earths_mine`) | 85 | 20,003 | Inner Mongolia (2,373), Tonkin (1,292), Minas Gerais (1,202) | USGS MCS / Bayan Obo & Ionic Clay Surveys |
| **Natural Gas** (`building_natural_gas_rig`) | 153 | 30,001 | Trucial Coast (2,436), Fars (1,287), Ob (1,265) | EI *Statistical Review* / USGS World Petroleum |
| **Common Ores** (`building_commonores_mine`) | 195 | 29,994 | Celebes (1,154), Northern Cape (1,150), Katanga (1,131) | USGS (Ni, Mn, Cr, Zn, Sn, B, Asbestos) |
| **Advanced Ores** (`building_advancedores_mine`) | 148 | 38,001 | Western Australia (2,403), Antofagasta (2,350), Minas Gerais (1,857) | USGS (Li, Co, Ti, Pt/PGM, W, Mo, Nb, Ta, Si) |
| **Water Plants** (`building_water_plant`) | 676 | 32,009 | Amazonas (184); Baikal (98/81) & Nile (52/52/52) | FAO AQUASTAT TARWR & GRDC Basin Runoff |

### Repository Layout & Reproducible Build Pipeline

```text
.
├── mod/                        # Ready-to-play Victoria 3 compatibility mod package
├── datasets/
│   ├── 01_*.csv ~ 07_*.csv     # State-level quantitative source & output tables (UTF-8 BOM)
│   └── Excel文件/               # 7 multi-sheet .xlsx workbooks with live Excel formulas
├── scripts/
│   ├── _paths.py               # Cross-platform Steam library auto-discovery & env overrides
│   ├── geological_data.py      # Curated real-world mineral & gas deposit database
│   ├── hydrology_data.py       # FAO AQUASTAT & transboundary river/lake hydrology parameters
│   ├── compute_real_resources.py # Nonlinear power-law & hydrology calculation engine
│   ├── export_real_resource_excels.py # Multi-sheet .xlsx workbook exporter
│   ├── build_compat_mod.py     # Lossless Paradox Script patch generator -> mod/
│   └── verify_compat_mod.py    # Automated syntax, BOM, zero-drift & geological assertion suite
├── analysis/                   # JSON build summaries, state catalog & computed resource tables
├── assets/                     # Mod thumbnail & compressed Steam Workshop gallery posters
└── docs/                       # 10-language Steam Workshop BBCode release descriptions
```

> **Note on Large 8K Maps**: To keep git clones fast (`~11 MB`), the uncompressed 8K (`8192×3616`) PNG distribution maps and `>160 MB` archive bundles are excluded from git history and hosted via **GitHub Releases** and **[vic3database.org/en/playset/tr-rr-compat](https://www.vic3database.org/en/playset/tr-rr-compat)**.

#### Manual Installation (Non-Steam)

Copy the [`mod/`](./mod) subfolder into your local Victoria 3 mod directory (`Documents/Paradox Interactive/Victoria 3/mod/TechRes_RealResources_Compat`) and enable it **after** *Tech & Res* and *Explorable Real-World Resources* in the Paradox Launcher.

#### Rebuilding & Running Automated Verification

The build scripts automatically discover your local Steam installation and Workshop folders (`3472248460` and `3459869359`). You can also override paths explicitly via environment variables (`TECH_RES_DIR`, `REAL_RES_DIR`, `VIC3_GAME_DIR`, or `STEAM_LIBRARY`):

```bash
# 1. Recompute all 7 quantitative CSVs and analysis/computed_resources.json
python scripts/compute_real_resources.py

# 2. Rebuild the complete mod/ directory from upstream Workshop sources
python scripts/build_compat_mod.py

# 3. Run the full verification suite (UTF-8 BOM, braces, 676-state zero-drift, realism assertions)
python scripts/verify_compat_mod.py
```

---

<a id="简体中文"></a>

## 简体中文

### 项目简介

**`[1.15] Tech&Res - 真实资源兼容包`**（`id: ztr.real.resources.compat`，当前版本 `v2.4.1`）是面向《维多利亚 3》（`1.15.*`）的定量地质与水文兼容重制模组。

本工程采用与《真实资源储量&耕地》一致的**非线性幂律压缩公式**，结合 **USGS（美国地质调查局）、IAEA（国际原子能机构《铀红皮书》）、EI（世界能源统计年鉴）与 FAO AQUASTAT（联合国粮农组织全球水资源库）** 权威统计数据，将 **[`[1.15] Tech & Res`](https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460)**（[GitHub: `mattia2110/tech-and-res`](https://github.com/mattia2110/tech-and-res)）新增的 **6 种现代矿产/天然气与 676 州水厂** 无缝融合进 **[`真实资源储量&耕地`](https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359)**（或已内置真实资源的 **[`Victorian Century (VC)`](https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272)**），并全面接入 1.15 原生勘探发现体系。

- **Steam 创意工坊**：https://steamcommunity.com/sharedfiles/filedetails/?id=3850637387
- **在线交互地图与 17 份 Excel + 19 张 8K 分布图下载（Vic3Database Playset 专属兼容包）**：https://www.vic3database.org/zh/playset/tr-rr-compat （支持与 Tech & Res / VC 叠加浏览、原版资源对比、复合包下载及多槽位自定义汉化导入；旧链 `/tr-rr-compat/` 自动重定向）

### 加载顺序（从上到下）

1. **`[1.15] Tech & Res`**（[工坊 `3472248460`](https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460)）
2. **`Explorable Real-World Resources（真实资源储量&耕地）`**（[工坊 `3459869359`](https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359)）**或** **`Victorian Century (VC)`**（[工坊 `3219394272`](https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272)）—— **二选一，切勿同开**（VC 已完整包含真实资源）
3. *（可选）* 汉化模组（如牛奶汉化）
4. **`[1.15] Tech&Res-真实资源兼容包`**（**务必置于最后**）

### 核心特性

- **基础资源零漂移与原版特质修复**：100% 保留《真实资源》全部 676 个陆地州的耕地与煤、铁、硫、铅、金、石油、橡胶、铜分布（仅对 Tech & Res 开局历史预建铜矿不足的 5 个州补充最小历史保底，并自动补回上游遗漏的直隶/山东黄河特质以修复 1.15.3 `on_river` 触发器及南美 10 州 16 条地形风味特质）。
- **定量地质与物理水文双引擎**：
  - **6 种可勘探新矿产与天然气**（铝土矿、铀矿、稀土、天然气、普通矿石、高级矿石）：采用“70% 国家资源池分配 + 30% 州级独立规模”双轨幂律压缩，既防止多州大国矿脉被过度摊薄，又避免单州小国数值失控；1836 年除 21 个普通矿石历史老矿外全部隐藏，随科技逐步勘探发现。
  - **676 州物理水文水厂上限**：彻底剥离水力发电落差标签干扰（完整保留全部 `116` 个水电潜力州特质 `state_trait_hydroelectric_water_deposits`），综合气候径流深、FAO AQUASTAT 国别可再生水资源校准、跨界大湖（贝加尔湖、五大湖、东非大湖）与国际大河干流（亚马逊河、尼罗河、刚果河、长江等）重算固定水厂上限（`discoverable_resource = no`）。
- **3 条开局自定义游戏规则（`v2.4.1` 已修复选国大厅切换即时生效）**：
  1. **新矿产勘探与 AI 供应**：默认「全球技术扩散勘探」（任一国家解锁科技后，含落后 AI 在内的全球矿床数年内陆续探明，保障全球市场与外资不断供）；亦可选「科技解锁即全图发现」或「严格原生逐国勘探」。
  2. **矿产分布与工业保底**：默认「真实地质·均衡微调」；可选「工业区保底 / 充裕种田」（为美、欧、日现实贫矿工业区补充铝土、普通矿石与稀土保底）。
  3. **矿产飞地移民倾斜**：默认「开启」（人口低于 100 万的已解锁矿区州获移民吸引力加成，达 150 万自动移除）。
- **底层冲突全清零与 11 语种本地化**：精准清空 Tech & Res 全部 34 个动态注矿脚本（防双倍叠矿），无损合并 `defines`，修复 33 个重叠可再生能源地形特质的吞吐量加成，并内置完整 11 语种 UTF-8 BOM 本地化文件。

### 从源码复现构建与自动化校验

本仓库所有构建脚本均已通过 `scripts/_paths.py` 实现跨平台 Steam 库自动探测（零硬编码本机路径），亦支持通过环境变量 `TECH_RES_DIR`、`REAL_RES_DIR`、`VIC3_GAME_DIR` 或 `STEAM_LIBRARY` 显式指定路径：

```bash
# 1. 运行非线性地质与水文定量模型，生成 datasets/01_*.csv ~ 07_*.csv 与 computed_resources.json
python scripts/compute_real_resources.py

# 2. 基于上游模组与定量结果无损构建 mod/ 目录（含 676 州地图数据、规则脚本与 11 语种本地化）
python scripts/build_compat_mod.py

# 3. 执行全套静态断言（语法括号、UTF-8 BOM、676 州零漂移、地质/水文常识排名、游戏规则钩子校验）
python scripts/verify_compat_mod.py
```

### 致谢与开源许可（Credits & License）

- 本仓库原创兼容脚本、定量地质/水文模型代码与衍生数据表采用 **[MIT License](./LICENSE)** 开源。
- 衷心感谢 **[Tech & Res](https://github.com/mattia2110/tech-and-res)** 作者 **Mattia (`mattia2110`)** 与 **[Explorable Real-World Resources](https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359)** 原作者构建的杰出模组生态；本仓库不包含上游模组的核心美术与本体资产。
- **多语种术语参考与致谢（Community Localization Credits）**：本补丁的 11 语种资源名称与画廊多语术语均对齐并参考自社区各语种 *Tech & Res* 本地化模组，谨致诚挚谢意：
  - **简体中文**：[牛奶汉化](https://steamcommunity.com/sharedfiles/filedetails/?id=2880069248)（牛奶大魔王）
  - **日本語**：[Tech&Res 日本語化](https://steamcommunity.com/sharedfiles/filedetails/?id=3761674142)（Eruruka）
  - **한국어**：[[korean] Tech & Res](https://steamcommunity.com/sharedfiles/filedetails/?id=3473605275)（시아츠）
  - **Русский**：[[1.15] Tech & Res: Русская локализация](https://steamcommunity.com/sharedfiles/filedetails/?id=3729163251)（Lasqa）& [[1.15] Русификатор [RUS] — Tech & Res](https://steamcommunity.com/sharedfiles/filedetails/?id=3824474208)（274）
  - **Deutsch**：[Tech & Res - german translation](https://steamcommunity.com/sharedfiles/filedetails/?id=3473534758)（-TAT-Vibranium）
  - **Français**：[Tech & Res - Français](https://steamcommunity.com/sharedfiles/filedetails/?id=3526893952)（luluddof）
  - **Español**：[Tech & Res - Traduccion al Español](https://steamcommunity.com/sharedfiles/filedetails/?id=3810114565) & [Traducción al español [1.7]](https://steamcommunity.com/sharedfiles/filedetails/?id=3817610138)（Milo）
  - **Português (Brasil)**：[Tech & Res - Tradução PT-BR](https://steamcommunity.com/sharedfiles/filedetails/?id=3496243816)（Cross）
  - **Türkçe**：[Tech & Res Türkçe Çeviri](https://steamcommunity.com/sharedfiles/filedetails/?id=3699484660)（musti.yng44）
  - **Italiano**：[[1.15] Tech & Res - Traduzione Italiana](https://steamcommunity.com/sharedfiles/filedetails/?id=3473138287)（mattia2110）
