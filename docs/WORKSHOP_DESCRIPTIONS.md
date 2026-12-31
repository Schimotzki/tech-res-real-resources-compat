# Tech&Res - 真实资源兼容包：Steam 创意工坊多语言发布文案（10 语种完整版）

> 本文档整理了 **简体中文 / English / 繁體中文 / 日本語 / 한국어 / Русский / Deutsch / Français / Español / Português (Brasil)** 共 **10 种语言** 的 Steam 创意工坊发布标题、一句话简介以及可直接复制粘贴的 **Steam BBCode** 完整介绍（已同步至 **v2.4.1** 与 Vic3Database **站点 2.3.002** 的 Playset 专属兼容包规范入口 `https://www.vic3database.org/<lang>/playset/tr-rr-compat`）。
>
> **Steam 创意工坊 ID**：`3850637387` · **链接**：https://steamcommunity.com/sharedfiles/filedetails/?id=3850637387 （下次启动器更新 Mod 时请在 `Mod ID` 栏填写 `3850637387`）
> **资料站直达（Playset 专属兼容包）**：https://www.vic3database.org/zh/playset/tr-rr-compat （English: https://www.vic3database.org/en/playset/tr-rr-compat ；已于站点 `2.3.001`–`2.3.002` 收敛为 Playset 专属组合，支持首屏霜月蓝主题与专属图标直出、严格小写多语规范路径、叠加《Tech & Res》`/tr/` 或 VC `/vc/` 浏览、原版资源对比、在线交互地图、地区特质速查、17 份 Excel + 19 张 8K 图下载及多槽位自定义汉化导入；旧链 `/tr-rr-compat/` 自动 301/302 重定向）

---

## 1. 简体中文（Simplified Chinese）

- **工坊标题（Title）**：`[1.15] Tech&Res - 真实资源兼容包`
- **一句话简介（Short Summary）**：`以《真实资源储量&耕地》同款非线性地质水文公式与 USGS / IAEA / EI / FAO 权威储量数据，为 Tech & Res 重制铝土矿、铀矿、稀土、天然气、普通/高级矿石与全球 676 州水厂，全面接入 1.15 勘探发现机制！`

### Steam BBCode 完整介绍（可直接复制）

```bbcode
[h1][1.15] Tech&Res - 真实资源储量&耕地 兼容补丁（v2.4.1）[/h1]

[quote]
[b]【设计定位与前置搭配】[/b]
订阅 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b]，并从 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]真实资源储量&耕地[/url][/b] 与 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] 中[b]二选一[/b]（勿同开；VC 已含真实资源全部内容），[b]本补丁放加载顺序最底部[/b]。
矿产按 [b]USGS / IAEA / EI / FAO[/b] 真实储量分配（全球总量约 Tech & Res 原版 3 倍，但集中于真实矿带）。[b]v2.4.0[/b] 新增 [b]3 条游戏规则[/b]，开局可自由切换勘探、保底与移民设置！
[/quote]

[h2]v2.4.0 新增：3 条游戏规则与平衡微调[/h2]
[list]
[*][b]规则 1 — 勘探与 AI 供应[/b]：默认[b]「全球技术扩散勘探」[/b]（任意国家解锁科技后，全球含矿州含落后 AI 数年内陆续显露，市场与外资不断供）；亦可选[b]「解锁即全图发现」[/b]或[b]「严格原生逐国勘探」[/b]。
[*][b]规则 2 — 分布与工业保底[/b]：默认[b]「真实地质·均衡微调」[/b]（削峰填谷 + 提高 1836 普通矿石开局发现率）；可选[b]「工业区保底 / 充裕种田」[/b]，为美国及欧美日补充铝矿、普矿与稀土保底。
[*][b]规则 3 — 矿产飞地移民倾斜[/b]：默认[b]「开启」[/b]——人口不足 100 万的已解锁矿区州获移民吸引加成（达 150 万自动移除），缓解圭亚那、西澳等飞地无人上班问题。
[/list]

[h2]核心特性[/h2]
[list]
[*][b]原版资源零漂移[/b]：同步《真实资源》最新州区、耕地与地形特质，煤铁硫铅金油胶铜与 676 州耕地 100% 保留（补 5 州开局铜矿保底）。
[*][b]真实数据与非线性公式[/b]：按 USGS / IAEA / EI / FAO 公开数据与原作者幂律公式重算 6 种新矿与水厂。
[*][b]1.15 原生勘探[/b]：普通矿石保留 21 州 1836 老矿；铝土矿、高级矿石、天然气、铀矿、稀土开局隐藏。
[*][b]物理水文水厂（676 州）[/b]：剥离水电标签干扰（保留 116 州水电特质），按径流、FAO 校准、大湖与大河干流重算水厂上限（固定上限，开局可建）。
[*][b]底层修复与 11 语种本地化[/b]：移除冗余富矿特质、合并 [i]defines[/i]、修复 33 项可再生能源特质、屏蔽重复刷矿脚本并补齐 11 语种本地化。
[/list]

[h2]重制资源总览（v2.4.1）[/h2]
[table]
[tr][th]资源[/th][th]州数[/th][th]总等级[/th][th]峰值省份[/th][/tr]
[tr][td]铝土矿[/td][td]112[/td][td]16,501[/td][td]几内亚 (2,080), 牙买加 (926), 昆士兰 (890), 帕拉 (856)[/td][/tr]
[tr][td]铀矿[/td][td]70[/td][td]6,000[/td][td]锡尔河 (378), 萨斯喀彻温 (377), 南澳 (347)[/td][/tr]
[tr][td]稀土矿[/td][td]85[/td][td]20,003[/td][td]内蒙古 (2,373), 东京 (1,292), 米纳斯吉拉斯 (1,202)[/td][/tr]
[tr][td]天然气井[/td][td]153[/td][td]30,001[/td][td]特鲁西尔海岸 (2,436), 法尔斯 (1,287), 鄂毕 (1,265)[/td][/tr]
[tr][td]普通矿石[/td][td]195[/td][td]29,994[/td][td]西里伯斯 (1,154), 北开普 (1,150), 加丹加 (1,131)[/td][/tr]
[tr][td]高级矿石[/td][td]148[/td][td]38,001[/td][td]西澳 (2,403), 安托法加斯塔 (2,350), 米纳斯吉拉斯 (1,857)[/td][/tr]
[tr][td]水厂[/td][td]676[/td][td]32,009[/td][td]亚马逊 (184)；贝加尔湖 (98/81) 与尼罗河 (52/52/52)[/td][/tr]
[/table]

[h2]资料站与数据下载[/h2]
Vic3Database（Playset 专属兼容包，支持叠加 [b]Tech & Res[/b] / [b]VC[/b] 浏览、原版资源对比、交互地图、地区特质与 17 份 Excel + 19 张 8K 图下载）：[b][url=https://www.vic3database.org/zh/playset/tr-rr-compat]https://www.vic3database.org/zh/playset/tr-rr-compat[/url][/b]

[h2]加载顺序（从上到下）[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] 或 [b]Victorian Century (VC)[/b]（二选一）
[*]汉化模组（如 [i]牛奶汉化[/i]）
[*][b][1.15] Tech&Res-真实资源兼容包[/b]（务必放最后）
[/olist]

[h2]AI 说明与致谢[/h2]
脚本校验、配图排版与多语翻译使用了 AI 辅助，数据均核校自 USGS/IAEA/EI/FAO 并在 1.15 实机验证。不含源模组资产，感谢 [b]Tech & Res[/b] 与 [b]真实资源储量&耕地[/b] 原作者！
[b]多语术语参考与致谢[/b]：衷心感谢以下社区 [i]Tech & Res[/i] 本地化模组与作者（本补丁词条及画廊多语译名均与之对齐）：[url=https://steamcommunity.com/sharedfiles/filedetails/?id=2880069248]牛奶汉化[/url] (牛奶大魔王) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3761674142]日本語化[/url] (Eruruka) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473605275]한국어[/url] (시아츠) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3729163251]Русский[/url] (Lasqa) & [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3824474208]RUS[/url] (274) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473534758]Deutsch[/url] (-TAT-Vibranium) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3526893952]Français[/url] (luluddof) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3810114565]Español[/url] · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3496243816]PT-BR[/url] (Cross) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3699484660]Türkçe[/url] (musti.yng44) · [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473138287]Italiano[/url] (mattia2110)。
```

---

## 2. 英语（English）

- **Workshop Title**: `[1.15] Tech & Res - Real Resources Compat`
- **Short Summary**: `Integrates Tech & Res minerals, natural gas, and freshwater into Explorable Real-World Resources using USGS/IAEA/EI/FAO quantitative datasets, the original nonlinear formula, and native 1.15 resource discovery.`

### Steam BBCode Description (Ready to Copy)

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources Compat (v2.4.1)[/h1]

[quote]
[b][Requirements & Design Note][/b]
Subscribe to [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b] and choose [b]ONE[/b] of [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] or [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] (do NOT enable both; VC already includes Real-World Resources). Always load [b]this patch last[/b].
Minerals follow real [b]USGS/IAEA/EI/FAO[/b] reserves (~3× base Tech & Res global totals, concentrated in real mining belts). Use the [b]3 v2.4.0 Game Rules[/b] to customize discovery, industrial floors, and enclave migration!
[/quote]

[h2]New in v2.4.0: 3 Game Rules & Balance Tuning[/h2]
[list]
[*][b]Rule 1 — Mineral Discovery & AI Supply[/b]: Defaults to [b]Global Tech Diffusion[/b] (zero 1836 spoilers; once any country unlocks the tech, deposits worldwide—including lagging AI—discover over several years so markets and foreign investment keep flowing). Also supports [b]Instant Global Discovery[/b] and [b]Strict Per-Country[/b].
[*][b]Rule 2 — Balance & Industrial Floor[/b]: Defaults to [b]Realistic Geology - Tuned[/b] (gentler power-law compression + higher 1836 Common Ores discovery); optional [b]Industrial Core Floor[/b] adds bauxite, common ores, and rare earths to USA, Europe, and Japan.
[*][b]Rule 3 — Mining Enclave Migration[/b]: Defaults to [b]Enabled[/b]—states under 1M pop with unlocked new minerals gain migration pull (auto-removed at 1.5M) to staff remote enclaves like Guyana and Western Australia.
[/list]

[h2]Core Features[/h2]
[list]
[*][b]Zero Drift on Base Resources[/b]: Synced with the latest [i]Explorable Real-World Resources[/i] state, arable land, and mountain/river traits; all vanilla extractables and 676-state arable land stay 100% intact (+ copper floor on 5 Tech & Res starting states).
[*][b]Quantitative Formula[/b]: Bauxite, Uranium, Rare Earths, Natural Gas, Common/Advanced Ores, and Water Plants recalculated state-by-state from [b]USGS[/b], [b]IAEA[/b], [b]EI[/b], and [b]FAO[/b] data via the original nonlinear power-law model.
[*][b]1.15 Tech-Gated Discovery[/b]: Common Ores keep 21 historical 1836 mines; Bauxite, Advanced Ores, Natural Gas, Uranium, and Rare Earths start hidden in 1836.
[*][b]Physical Hydrology Water Plants (676 States)[/b]: Decouples terrain hydroelectric traits (all 116 preserved) from precipitation, modeling runoff, FAO calibration, major lakes (Baikal, Great Lakes, East African Lakes), and transboundary rivers (Nile, Amazon, Congo, Yangtze). Fixed-capped ([i]discoverable_resource = no[/i]).
[*][b]Conflict Fixes & 11-Language Loc[/b]: Removes redundant mineral traits (fixing gas-on-oil bleed), merges [i]defines[/i], restores 33 renewable-energy traits, disables duplicate spawners, and adds full 11-language localization.
[/list]

[h2]Resource Overview (v2.4.1)[/h2]
[table]
[tr][th]Resource[/th][th]States[/th][th]Total[/th][th]Top States[/th][/tr]
[tr][td]Bauxite[/td][td]112[/td][td]16,501[/td][td]Guinea (2,080), Jamaica (926), Queensland (890), Para (856)[/td][/tr]
[tr][td]Uranium[/td][td]70[/td][td]6,000[/td][td]Syrdarya (378), Saskatchewan (377), South Australia (347)[/td][/tr]
[tr][td]Rare Earths[/td][td]85[/td][td]20,003[/td][td]Inner Mongolia (2,373), Tonkin (1,292), Minas Gerais (1,202)[/td][/tr]
[tr][td]Natural Gas[/td][td]153[/td][td]30,001[/td][td]Trucial Coast (2,436), Fars (1,287), Ob (1,265)[/td][/tr]
[tr][td]Common Ores[/td][td]195[/td][td]29,994[/td][td]Celebes (1,154), Northern Cape (1,150), Katanga (1,131)[/td][/tr]
[tr][td]Advanced Ores[/td][td]148[/td][td]38,001[/td][td]Western Australia (2,403), Antofagasta (2,350), Minas Gerais (1,857)[/td][/tr]
[tr][td]Water Plants[/td][td]676[/td][td]32,009[/td][td]Amazonas (184); balanced Baikal (98/81) & Nile (52/52/52)[/td][/tr]
[/table]

[h2]Online Database & Datasets[/h2]
Vic3Database Playset page (layer with [b]Tech & Res[/b] / [b]VC[/b], vanilla resource diffs, interactive map, traits & Excel/8K map downloads): [b][url=https://www.vic3database.org/en/playset/tr-rr-compat]https://www.vic3database.org/en/playset/tr-rr-compat[/url][/b]

[h2]Load Order (Top to Bottom)[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] OR [b]Victorian Century (VC)[/b] (one only)
[*][i](Optional)[/i] Localization mods
[*][b][1.15] Tech & Res - Real Resources Compat[/b] [i](Last)[/i]
[/olist]

[h2]AI Disclosure & Credits[/h2]
AI assisted with data/validation scripts, gallery layouts, and multilingual translations; all values are verified against USGS/IAEA/EI/FAO data and tested in Victoria 3 (1.15). No core parent assets included. Thanks to the [b]Tech & Res[/b] team and the author of [b]Explorable Real-World Resources[/b]!
[b]Localization Terminology Credits[/b]: Multilingual resource names in this patch and gallery align with the community [i]Tech & Res[/i] translation mods — thank you to [url=https://steamcommunity.com/sharedfiles/filedetails/?id=2880069248]牛奶汉化[/url] (ZH, 牛奶大魔王), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3761674142]Tech&Res 日本語化[/url] (JA, Eruruka), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473605275][korean] Tech & Res[/url] (KO, 시아츠), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3729163251]Русская локализация[/url] (RU, Lasqa) & [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3824474208]Русификатор[/url] (274), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473534758]German[/url] (-TAT-Vibranium), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3526893952]Français[/url] (luluddof), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3810114565]Español[/url], [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3496243816]PT-BR[/url] (Cross), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3699484660]Türkçe[/url] (musti.yng44), and [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473138287]Italiano[/url] (mattia2110).
```

---

## 3. 繁体中文（Traditional Chinese）

- **工坊標題（Title）**：`[1.15] Tech&Res - 真實資源相容補丁`
- **一句話簡介（Short Summary）**：`以《真實資源儲量&耕地》同款非線性地質水文公式與 USGS / IAEA / EI / FAO 權威數據，為 Tech & Res 重製鋁土礦、鈾礦、稀土、天然氣、普通/高級礦石與全球 676 州水廠，全面接入 1.15 勘探發現機制！`

### Steam BBCode 完整介紹（可直接複製）

```bbcode
[h1][1.15] Tech&Res × 真實資源儲量&耕地 相容補丁（v2.4.1）[/h1]

[quote]
[b]【設計定位與前置搭配】[/b]
訂閱 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b]，並從 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]真實資源儲量&耕地[/url][/b] 與 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] 中[b]二選一[/b]（勿同開；VC 已含真實資源全部內容），[b]本補丁放載入順序最底部[/b]。
礦產依 [b]USGS / IAEA / EI / FAO[/b] 真實儲量分配（全球總量約原版 3 倍，但集中於真實礦帶）。[b]v2.4.0[/b] 新增 [b]3 條遊戲規則[/b]，開局可自由切換！
[/quote]

[h2]v2.4.0 新增：3 條遊戲規則與平衡微調[/h2]
[list]
[*][b]規則 1 — 勘探與 AI 供應[/b]：預設[b]「全球技術擴散勘探」[/b]（任意國家解鎖科技後，全球含礦州含落後 AI 數年內陸續顯露）；亦可選[b]「解鎖即全圖發現」[/b]或[b]「嚴格原生逐國勘探」[/b]。
[*][b]規則 2 — 分布與工業保底[/b]：預設[b]「真實地質·均衡微調」[/b]（削峰填谷 + 提高 1836 普通礦石開局發現率）；可選[b]「工業區保底」[/b]，為美國及歐美日補充鋁礦、普礦與稀土保底。
[*][b]規則 3 — 礦產飛地移民傾斜[/b]：預設[b]「開啟」[/b]——人口低於 100 萬的已解鎖礦區州獲移民吸引加成（達 150 萬自動移除），緩解飛地無人上班問題。
[/list]

[h2]核心特色[/h2]
[list]
[*][b]原版資源零漂移[/b]：同步《真實資源》最新州區與耕地，676 州原有資源 100% 保留（補 5 州開局銅礦保底）。
[*][b]真實數據與非線性公式[/b]：依 USGS / IAEA / EI / FAO 數據與原作者冪律公式重算 6 種新礦與水廠。
[*][b]1.15 原生勘探[/b]：普通礦石保留 21 州 1836 老礦；鋁土礦、高級礦石、天然氣、鈾礦、稀土開局隱藏。
[*][b]物理水文水廠（676 州）[/b]：分離水電標籤（保留 116 州特質），依徑流、FAO 校準、大湖與大河重算水廠固定上限。
[*][b]底層修復與 11 語種[/b]：移除冗餘富礦特質、合併 [i]defines[/i]、修復 33 項再生能源特質並補齊 11 語種本地化。
[/list]

[h2]重製資源總覽（v2.4.1）[/h2]
[table]
[tr][th]資源[/th][th]州數[/th][th]總等級[/th][th]峰值省份[/th][/tr]
[tr][td]鋁土礦[/td][td]112[/td][td]16,501[/td][td]幾內亞 (2,080), 牙買加 (926), 昆士蘭 (890), 帕拉 (856)[/td][/tr]
[tr][td]鈾礦[/td][td]70[/td][td]6,000[/td][td]錫爾河 (378), 薩斯喀徹溫 (377), 南澳 (347)[/td][/tr]
[tr][td]稀土礦[/td][td]85[/td][td]20,003[/td][td]內蒙古 (2,373), 東京 (1,292), 米納斯吉拉斯 (1,202)[/td][/tr]
[tr][td]天然氣井[/td][td]153[/td][td]30,001[/td][td]特魯西爾海岸 (2,436), 法爾斯 (1,287), 鄂畢 (1,265)[/td][/tr]
[tr][td]普通礦石[/td][td]195[/td][td]29,994[/td][td]西里伯斯 (1,154), 北開普 (1,150), 加丹加 (1,131)[/td][/tr]
[tr][td]高級礦石[/td][td]148[/td][td]38,001[/td][td]西澳 (2,403), 安托法加斯塔 (2,350), 米納斯吉拉斯 (1,857)[/td][/tr]
[tr][td]水廠[/td][td]676[/td][td]32,009[/td][td]亞馬遜 (184)；貝加爾湖 (98/81) 與尼羅河 (52/52/52)[/td][/tr]
[/table]

[h2]資料庫與下載[/h2]
Vic3Database（Playset 專屬相容包，支援疊加 [b]Tech & Res[/b] / [b]VC[/b] 瀏覽、原版資源對比、互動地圖與 17 份 Excel + 19 張 8K 圖下載）：[b][url=https://www.vic3database.org/zh-hant/playset/tr-rr-compat]https://www.vic3database.org/zh-hant/playset/tr-rr-compat[/url][/b]

[h2]載入順序（由上而下）[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] 或 [b]Victorian Century (VC)[/b]（二選一）
[*]繁體/簡體中文化模組
[*][b][1.15] Tech&Res - 真實資源相容補丁[/b]（務必放最後）
[/olist]

[h2]AI 說明與致謝[/h2]
腳本校驗與多語翻譯使用 AI 輔助，數據皆核校自 USGS/IAEA/EI/FAO 並於 1.15 實機測試。感謝 [b]Tech & Res[/b] 與 [b]Explorable Real-World Resources[/b] 作者，並致謝 [url=https://steamcommunity.com/sharedfiles/filedetails/?id=2880069248]牛奶漢化[/url]（牛奶大魔王）及各語種社群 [i]Tech & Res[/i] 在地化模組作者（Eruruka、시아츠、Lasqa、274、-TAT-Vibranium、luluddof、Cross、musti.yng44、mattia2110 等）提供術語參考！
```

---

## 4. 日语（Japanese）

- **タイトル（Title）**: `[1.15] Tech & Res - Real Resources 互換パッチ`
- **概要（Short Summary）**: `USGS・IAEA・EI・FAO の実測統計と非線形地質・水文モデルを用い、Tech & Res の新鉱物・天然ガス・淡水プラントを Explorable Real-World Resources へ完全統合し、1.15 の資源探査システムに対応させる互換パッチです。`

### Steam BBCode 説明文（そのままコピー可能）

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources 互換パッチ (v2.4.1)[/h1]

[quote]
[b]【必須Mod・設計方針】[/b]
[b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b] と、[b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] または [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] の[b]どちらか一方[/b]を導入し、[b]本パッチを最後尾[/b]に配置してください（VC併用不可）。
資源は [b]USGS/IAEA/EI/FAO[/b] の実測統計に基づき配分（世界総量は本体比約3倍、現実の鉱床帯へ集中）。[b]v2.4.0[/b] より [b]3種のゲームルール[/b] を追加！
[/quote]

[h2]v2.4.0 新要素：3種のゲームルール＆バランス調整[/h2]
[list]
[*][b]ルール1：新鉱物探査とAI供給[/b]：既定[b]「世界技術拡散探査」[/b]（いずれかの国が技術解禁後、後進AI領を含む世界中の鉱床が数年で順次発見）。[b]「解禁即全世界発見」[/b]・[b]「厳格な国別探査」[/b]も選択可。
[*][b]ルール2：資源配分と工業地帯保証[/b]：既定[b]「リアル地質・均衡調整」[/b]（1836年一般鉱石の初期発見率UP）。任意で[b]「工業地帯保証」[/b]を選ぶと欧米・日本へ最低保証を追加。
[*][b]ルール3：鉱山飛び地移民補正[/b]：既定[b]有効[/b]。人口100万人未満の解禁済み鉱山州へ移民魅力ボーナス付与（150万人で自動解除）。
[/list]

[h2]主な特徴[/h2]
[list]
[*][b]バニラ資源100%保持[/b]：元Mod最新版に同期し全676州の資源・農地を維持（初期銅5州を保護）。
[*][b]公的統計＆非線形モデル[/b]：USGS・IAEA・EI・FAOとべき乗圧縮式で6種鉱物・淡水プラントを再算出。
[*][b]1.15ネイティブ探査[/b]：一般鉱石は初期21州保持。他5鉱物は1836年時点で完全非表示。
[*][b]物理水文モデル（676州）[/b]：水力特性（116州）と分離し、流出高・FAO・大湖・大河から固定上限を再計算。
[*][b]競合修正＆11言語対応[/b]：冗長な鉱床特性撤廃、defines統合、33州特性修復、全11言語ローカライズ補完。
[/list]

[h2]再計算データ一覧 (v2.4.1)[/h2]
[table]
[tr][th]資源[/th][th]州数[/th][th]総レベル[/th][th]主な上位州[/th][/tr]
[tr][td]ボーキサイト[/td][td]112[/td][td]16,501[/td][td]ギニア (2,080), ジャマイカ (926), クイーンズランド (890)[/td][/tr]
[tr][td]ウラン[/td][td]70[/td][td]6,000[/td][td]シルダリヤ (378), サスカチュワン (377), 南豪州 (347)[/td][/tr]
[tr][td]希土類[/td][td]85[/td][td]20,003[/td][td]内モンゴル (2,373), トンキン (1,292), ミナスジェライス (1,202)[/td][/tr]
[tr][td]天然ガス[/td][td]153[/td][td]30,001[/td][td]トルーシャル海岸 (2,436), ファールス (1,287), オビ (1,265)[/td][/tr]
[tr][td]一般鉱石[/td][td]195[/td][td]29,994[/td][td]セレベス (1,154), 北ケープ (1,150), カタンガ (1,131)[/td][/tr]
[tr][td]先端鉱石[/td][td]148[/td][td]38,001[/td][td]西豪州 (2,403), アントファガスタ (2,350), ミナスジェライス (1,857)[/td][/tr]
[tr][td]浄水場[/td][td]676[/td][td]32,009[/td][td]アマゾナス (184)；バイカル (98/81)・ナイル (52/52/52)[/td][/tr]
[/table]

[h2]オンラインDB＆ダウンロード[/h2]
Vic3Database（Playset 専用互換パック：[b]Tech & Res[/b] / [b]VC[/b] 併用表示・バニラ差分・インタラクティブ地図・Excel/8Kマップ）：[b][url=https://www.vic3database.org/ja/playset/tr-rr-compat]https://www.vic3database.org/ja/playset/tr-rr-compat[/url][/b]

[h2]ロード順（上から下）[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] または [b]Victorian Century (VC)[/b]（一方のみ）
[*][i]（任意）[/i] 日本語化Mod
[*][b][1.15] Tech & Res - Real Resources 互換パッチ[/b]（最後尾）
[/olist]

[h2]AI利用注記・クレジット[/h2]
スクリプト・画像レイアウト・翻訳にAIを補助利用。数値はUSGS/IAEA/EI/FAO基準で1.15実機検証済み。[b]Tech & Res[/b]・[b]Explorable Real-World Resources[/b]作者様、ならびに資源用語の参照元である [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3761674142]Tech&Res 日本語化[/url]（Eruruka様）ほか各言語コミュニティ翻訳MOD作者の皆様に感謝します。
```

---

## 5. 韩语（Korean）

- **제목（Title）**: `[1.15] Tech & Res - Real Resources 호환 패치`
- **요약（Short Summary）**: `USGS·IAEA·EI·FAO 실제 통계와 비선형 지질·수문 공식을 바탕으로 Tech & Res의 신규 광물, 천연가스, 담수 플랜트를 Explorable Real-World Resources에 통합하고 1.15 자원 탐사 시스템을 지원하는 호환 패치입니다.`

### Steam BBCode 설명문（복사하여 바로 사용 가능）

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources 호환 패치 (v2.4.1)[/h1]

[quote]
[b][필수 모드 및 설계 안내][/b]
[b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b]와 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] 또는 [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] 중 [b]하나만[/b] 활성화하고 [b]본 패치를 맨 아래[/b]에 배치하세요.
[b]USGS·IAEA·EI·FAO[/b] 실제 매장량 기반(전 세계 총량은 원본 약 3배, 실제 광산 지대 집중). [b]v2.4.0[/b]부터 [b]3가지 게임 규칙[/b] 지원!
[/quote]

[h2]v2.4.0 신규: 3가지 게임 규칙 및 밸런스 조정[/h2]
[list]
[*][b]규칙 1 — 신규 광물 탐사 및 AI 공급[/b]: 기본 [b]글로벌 기술 확산[/b](임의 국가가 기술 해금 시 후진 AI 포함 전 세계 매장지가 수년 내 순차 발견). [b]즉시 전체 발견[/b] 및 [b]엄격한 국가별 탐사[/b] 선택 가능.
[*][b]규칙 2 — 광물 분포 및 산업지 보정[/b]: 기본 [b]실제 지질·균형 조정[/b](1836년 일반 광물 초기 발견율 상향). 선택형 [b]산업 핵심지 보정[/b] 시 미국·유럽·일본 최소 매장량 추가.
[*][b]규칙 3 — 광산 월경지 이주 보너스[/b]: 기본 [b]활성화[/b]. 인구 100만 미만의 해금 광산 주에 이주 매력 보너스 부여(150만 도달 시 해제).
[/list]

[h2]핵심 기능[/h2]
[list]
[*][b]기존 자원 100% 보존[/b]: 최신 원본 동기화, 676개 주 바닐라 자원·경작지 유지(초기 구리 5개 주 보호).
[*][b]공신력 통계 및 비선형 모델[/b]: USGS·IAEA·EI·FAO 데이터와 거듭제곱 공식으로 6종 광물과 담수 플랜트 재산출.
[*][b]1.15 네이티브 탐사[/b]: 일반 광물 1836년 21개 주 유지; 나머지 5종은 초기 완전 숨김.
[*][b]물리 수문 모델(676개 주)[/b]: 수력 특성(116개 주 유지) 분리, 유출고·FAO·대호수·대하천 반영 고정 한도.
[*][b]충돌 수정 및 11개 언어[/b]: 중복 광물 특성 제거, defines 병합, 33개 재생에너지 특성 복구, 11개 언어 현지화.
[/list]

[h2]재산출 자원 요약 (v2.4.1)[/h2]
[table]
[tr][th]자원[/th][th]주 수[/th][th]총 레벨[/th][th]최대 주[/th][/tr]
[tr][td]보크사이트[/td][td]112[/td][td]16,501[/td][td]기니 (2,080), 자메이카 (926), 퀸즐랜드 (890)[/td][/tr]
[tr][td]우라늄[/td][td]70[/td][td]6,000[/td][td]시르다리야 (378), 서스캐처원 (377), 남호주 (347)[/td][/tr]
[tr][td]희토류[/td][td]85[/td][td]20,003[/td][td]내몽골 (2,373), 통킹 (1,292), 미나스제라이스 (1,202)[/td][/tr]
[tr][td]천연 가스[/td][td]153[/td][td]30,001[/td][td]트루셜 코스트 (2,436), 파르스 (1,287), 오비 (1,265)[/td][/tr]
[tr][td]일반 광물[/td][td]195[/td][td]29,994[/td][td]술라웨시 (1,154), 북케이프 (1,150), 카탕가 (1,131)[/td][/tr]
[tr][td]고급 광물[/td][td]148[/td][td]38,001[/td][td]서호주 (2,403), 안토파가스타 (2,350), 미나스제라이스 (1,857)[/td][/tr]
[tr][td]정수장[/td][td]676[/td][td]32,009[/td][td]아마조나스 (184); 바이칼 (98/81) 및 나일 (52/52/52)[/td][/tr]
[/table]

[h2]온라인 DB 및 다운로드[/h2]
Vic3Database(Playset 전용 호환 팩 — [b]Tech & Res[/b] / [b]VC[/b] 조합 조회, 바닐라 비교, 인터랙티브 지도 및 Excel/8K 팩): [b][url=https://www.vic3database.org/ko/playset/tr-rr-compat]https://www.vic3database.org/ko/playset/tr-rr-compat[/url][/b]

[h2]로드 순서 (위에서 아래로)[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] 또는 [b]Victorian Century (VC)[/b] (하나만)
[*][i](선택)[/i] 한국어 번역 모드
[*][b][1.15] Tech & Res - Real Resources 호환 패치[/b] (맨 마지막)
[/olist]

[h2]AI 안내 및 감사[/h2]
스크립트·이미지·번역에 AI 보조 사용; 모든 수치는 USGS·IAEA·EI·FAO 대조 및 1.15 인게임 검증 완료. [b]Tech & Res[/b], [b]Explorable Real-World Resources[/b] 제작자 및 자원 용어 기준을 제공해 주신 [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473605275][korean] Tech & Res[/url](시아츠) 외 각 언어 커뮤니티 번역 제작자분들께 감사드립니다.
```

---

## 6. 俄语（Russian）

- **Название в Мастерской (Title)**: `[1.15] Tech & Res - Real Resources Compat (Совместимость)`
- **Краткое описание (Short Summary)**: `Патч совместимости Tech & Res и Explorable Real-World Resources на базе реальных запасов (USGS, IAEA, EI, FAO), нелинейной геолого-гидрологической формулы и нативной системы разведки ресурсов версии 1.15.`

### Полное описание Steam BBCode (готово к копированию)

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources — Совместимость (v2.4.1)[/h1]

[quote]
[b][Требования и концепция][/b]
Нужен [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b] и [b]ОДИН[/b] мод: [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] или [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] (не вместе; VC уже включает Real-World Resources). Ставьте патч [b]последним[/b].
Запасы рассчитаны по [b]USGS/IAEA/EI/FAO[/b] (~3× от базы Tech & Res, с концентрацией в реальных поясах). В [b]v2.4.0[/b] добавлены [b]3 игровых правила[/b]!
[/quote]

[h2]Новое в v2.4.0: 3 правила и баланс[/h2]
[list]
[*][b]Правило 1 — Разведка и ИИ[/b]: по умолчанию [b]Глобальная диффузия[/b] (после открытия технологии любой страной залежи по всему миру, вкл. отсталый ИИ, открываются за несколько лет). Есть [b]Мгновенное открытие[/b] и [b]Строгая разведка[/b].
[*][b]Правило 2 — Баланс и промцентры[/b]: по умолчанию [b]Сглаженная геология[/b] (+ выше стартовая доля обычных руд 1836 г.); опция [b]Страховка промцентров[/b] добавляет залежи США, Европе и Японии.
[*][b]Правило 3 — Миграция в анклавы[/b]: [b]Вкл.[/b] — области с населением < 1 млн и открытыми новыми рудами получают бонус миграции (снимается при 1,5 млн).
[/list]

[h2]Ключевые особенности[/h2]
[list]
[*][b]Нулевой дрейф[/b]: синхронизация с базовым модом; ресурсы и пашня 676 областей сохранены (+ медь в 5 стартовых областях).
[*][b]Реальные данные[/b]: 6 руд и вода пересчитаны по USGS/IAEA/EI/FAO степенной моделью.
[*][b]Разведка 1.15[/b]: 21 стартовая шахта обычных руд; остальные 5 скрыты в 1836 г.
[*][b]Гидрология (676 обл.)[/b]: гидроэнергия (116 обл.) отделена от стока; учтены FAO, озёра (Байкал, Великие) и реки (Нил, Амазонка, Конго, Янцзы).
[*][b]Фиксы и 11 языков[/b]: убраны лишние черты руд, объединены defines, исправлены 33 черты ВИЭ и добавлена локализация на 11 языках.
[/list]

[h2]Сводка ресурсов (v2.4.1)[/h2]
[table]
[tr][th]Ресурс[/th][th]Обл.[/th][th]Уровни[/th][th]Лидеры[/th][/tr]
[tr][td]Бокситы[/td][td]112[/td][td]16 501[/td][td]Гвинея (2 080), Ямайка (926), Квинсленд (890)[/td][/tr]
[tr][td]Уран[/td][td]70[/td][td]6 000[/td][td]Сырдарья (378), Саскачеван (377), Юж. Австралия (347)[/td][/tr]
[tr][td]РЗЭ[/td][td]85[/td][td]20 003[/td][td]Внутр. Монголия (2 373), Тонкин (1 292), Минас-Жерайс (1 202)[/td][/tr]
[tr][td]Газ[/td][td]153[/td][td]30 001[/td][td]Дог. Оман (2 436), Фарс (1 287), Обь (1 265)[/td][/tr]
[tr][td]Обычн. руды[/td][td]195[/td][td]29 994[/td][td]Целебес (1 154), Сев. Кап (1 150), Катанга (1 131)[/td][/tr]
[tr][td]Редкие руды[/td][td]148[/td][td]38 001[/td][td]Зап. Австралия (2 403), Антофагаста (2 350), Минас-Жерайс (1 857)[/td][/tr]
[tr][td]Водоочистной завод[/td][td]676[/td][td]32 009[/td][td]Амазонас (184); Байкал (98/81), Нил (52/52/52)[/td][/tr]
[/table]

[h2]Онлайн-база и данные[/h2]
Vic3Database (Playset-пак совместимости: связка с [b]Tech & Res[/b] / [b]VC[/b], сравнение с ваниллой, карта и пакеты Excel/8K): [b][url=https://www.vic3database.org/ru/playset/tr-rr-compat]https://www.vic3database.org/ru/playset/tr-rr-compat[/url][/b]

[h2]Порядок загрузки[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] или [b]Victorian Century (VC)[/b] (один)
[*][i](По желанию)[/i] Переводы
[*][b][1.15] Tech & Res - Real Resources Compat[/b] (последним)
[/olist]

[h2]ИИ и благодарности[/h2]
ИИ использовался для скриптов, превью и переводов; данные сверены с USGS/IAEA/EI/FAO и проверены в Victoria 3 (1.15). Спасибо авторам [b]Tech & Res[/b] и [b]Explorable Real-World Resources[/b], а также авторам локализаций [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3729163251]Русская локализация[/url] (Lasqa), [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3824474208]Русификатор[/url] (274) и переводчикам других языков сообщества!
```

---

## 7. 德语（German）

- **Titel（Title）**: `[1.15] Tech & Res - Real Resources Kompatibilitätspatch`
- **Kurzbeschreibung（Short Summary）**: `Integriert Bauxit, Uran, Seltene Erden, Erdgas, Erze und Wasserwerke aus Tech & Res anhand von USGS-, IAEA-, EI- und FAO-Daten sowie der nichtlinearen Formel in Explorable Real-World Resources (inkl. 1.15-Erkundung).`

### Steam-BBCode-Beschreibung (Direkt kopierbar)

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources Kompatibilitätspatch (v2.4.1)[/h1]

[quote]
[b][Voraussetzungen & Designhinweis][/b]
Abonniere [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b] sowie [b]EINE[/b] Mod: [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] oder [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] (nicht beide; VC enthält bereits Real-World Resources). Diesen Patch immer [b]ganz unten laden[/b].
Mineralien folgen realen [b]USGS-/IAEA-/EI-/FAO[/b]-Reserven (~3× der Gesamtsumme von Tech & Res, konzentriert auf reale Bergbauregionen). Mit den [b]3 Spielregeln (v2.4.0)[/b] lassen sich Erkundung, Industrie-Minimum und Enklaven-Migration frei anpassen.
[/quote]

[h2]Neu in v2.4.0: 3 Spielregeln & Balance-Feinschliff[/h2]
[list]
[*][b]Regel 1 — Erkundung & KI-Versorgung[/b]: Standard [b]Globale Technologiediffusion[/b] (keine 1836-Spoiler; sobald eine Nation die Tech erforscht, werden Vorkommen weltweit inkl. KI über einige Jahre entdeckt). Alternativ: [b]Sofortige Weltentdeckung[/b] oder [b]Strikte Landeserkundung[/b].
[*][b]Regel 2 — Balance & Industrie-Minimum[/b]: Standard [b]Reale Geologie (feinabgestimmt)[/b] (+ höherer 1836-Startanteil für gewöhnliche Erze); optional [b]Industriekern-Minimum[/b] für USA, Europa und Japan.
[*][b]Regel 3 — Bergbau-Enklaven-Migration[/b]: Standard [b]Aktiv[/b] — Staaten unter 1 Mio. Einwohnern mit neuen Mineralien erhalten Migrationsanziehung (ab 1,5 Mio. entfernt).
[/list]

[h2]Hauptmerkmale[/h2]
[list]
[*][b]Keine Abweichung bei Basisressourcen[/b]: Synchron mit [i]Explorable Real-World Resources[/i]; alle Vanilla-Ressourcen und 676-Staaten-Ackerland bleiben 100 % erhalten (+ Kupfer-Minimum in 5 Startstaaten).
[*][b]Reale Daten & Potenzformel[/b]: 6 neue Erze und Wasserwerke nach [b]USGS/IAEA/EI/FAO[/b] mit der originalen nichtlinearen Formel neu berechnet.
[*][b]1.15-Erkundung[/b]: Gewöhnliche Erze behalten 21 Startminen (1836); Bauxit, Fortschrittliche Erze, Erdgas, Uran und Seltene Erden starten verborgen.
[*][b]Hydrologie-Modell (676 Staaten)[/b]: Trennt Wasserkraft-Traits (116 erhalten) vom Abfluss; berücksichtigt FAO, große Seen (Baikal, Große Seen) und Ströme (Nil, Amazonas, Kongo, Jangtse).
[*][b]Fixes & 11 Sprachen[/b]: Entfernt redundante Erz-Traits, vereint [i]defines[/i], repariert 33 Erneuerbare-Traits, deaktiviert doppelte Spawner und ergänzt 11-Sprachen-Lokalisierung.
[/list]

[h2]Ressourcenübersicht (v2.4.1)[/h2]
[table]
[tr][th]Ressource[/th][th]Staaten[/th][th]Gesamt[/th][th]Spitzenstaaten[/th][/tr]
[tr][td]Bauxit[/td][td]112[/td][td]16.501[/td][td]Guinea (2.080), Jamaika (926), Queensland (890), Pará (856)[/td][/tr]
[tr][td]Uran[/td][td]70[/td][td]6.000[/td][td]Syrdarja (378), Saskatchewan (377), Südaustralien (347)[/td][/tr]
[tr][td]Seltene Erden[/td][td]85[/td][td]20.003[/td][td]Innere Mongolei (2.373), Tonkin (1.292), Minas Gerais (1.202)[/td][/tr]
[tr][td]Erdgas[/td][td]153[/td][td]30.001[/td][td]Vertragsoman (2.436), Fars (1.287), Ob (1.265)[/td][/tr]
[tr][td]Gewöhnl. Erze[/td][td]195[/td][td]29.994[/td][td]Celebes (1.154), Nordkap (1.150), Katanga (1.131)[/td][/tr]
[tr][td]Fortschr. Erze[/td][td]148[/td][td]38.001[/td][td]Westaustralien (2.403), Antofagasta (2.350), Minas Gerais (1.857)[/td][/tr]
[tr][td]Wasserwerke[/td][td]676[/td][td]32.009[/td][td]Amazonas (184); Baikalsee (98/81) & Nil (52/52/52)[/td][/tr]
[/table]

[h2]Online-Datenbank & Downloads[/h2]
Vic3Database (Playset-Kompatibilitätspaket — kombinierbar mit [b]Tech & Res[/b] / [b]VC[/b], Basisspiel-Vergleich, interaktive Karte & Excel/8K-Pakete): [b][url=https://www.vic3database.org/de/playset/tr-rr-compat]https://www.vic3database.org/de/playset/tr-rr-compat[/url][/b]

[h2]Ladereihenfolge (oben nach unten)[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] oder [b]Victorian Century (VC)[/b] (nur einen)
[*][i](Optional)[/i] Übersetzungsmods
[*][b][1.15] Tech & Res - Real Resources Kompatibilitätspatch[/b] [i](Zuletzt)[/i]
[/olist]

[h2]KI-Hinweis & Dank[/h2]
KI half bei Skripten, Vorschaubildern und Übersetzungen; alle Werte wurden anhand von USGS/IAEA/EI/FAO geprüft und in Victoria 3 (1.15) getestet. Danke an [b]Tech & Res[/b], [b]Explorable Real-World Resources[/b] sowie [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3473534758]Tech & Res - german translation[/url] (-TAT-Vibranium) und alle Community-Übersetzer für die Terminologie-Referenz!
```

---

## 8. 法语（French）

- **Titre（Title）**: `[1.15] Tech & Res - Real Resources Compatibilité`
- **Résumé court（Short Summary）**: `Patch de compatibilité intégrant bauxite, uranium, terres rares, gaz naturel, minerais et usines d'eau de Tech & Res dans Explorable Real-World Resources à partir des données USGS/IAEA/EI/FAO et avec exploration native 1.15.`

### Description Steam BBCode (Prête à copier)

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources — Compatibilité (v2.4.1)[/h1]

[quote]
[b][Prérequis & conception][/b]
Abonnez-vous à [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b] et choisissez [b]UN SEUL[/b] mod : [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] ou [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] (ne pas activer ensemble ; VC inclut déjà Real-World Resources). Placez ce patch [b]en dernier[/b].
Les minerais suivent les réserves réelles [b]USGS/IAEA/EI/FAO[/b] (~3× les totaux de Tech & Res, concentrés dans les vrais bassins). Les [b]3 règles de jeu (v2.4.0)[/b] permettent d'ajuster exploration, planchers industriels et migration.
[/quote]

[h2]Nouveautés v2.4.0 : 3 règles de jeu & équilibrage[/h2]
[list]
[*][b]Règle 1 — Exploration & IA[/b] : par défaut [b]Diffusion mondiale[/b] (dès qu'un pays débloque la tech, les gisements mondiaux y compris chez les IA en retard se découvrent en quelques années). Options [b]Instantanée[/b] et [b]Stricte par pays[/b].
[*][b]Règle 2 — Équilibrage & plancher[/b] : par défaut [b]Géologie ajustée[/b] (+ part initiale 1836 accrue pour les minerais communs) ; option [b]Plancher industriel[/b] pour États-Unis, Europe et Japon.
[*][b]Règle 3 — Migration minière[/b] : [b]Activée[/b] par défaut — bonus migratoire pour les États miniers débloqués de moins de 1 M d'habitants (retiré à 1,5 M).
[/list]

[h2]Caractéristiques clés[/h2]
[list]
[*][b]Zéro dérive[/b] : synchronisé avec [i]Explorable Real-World Resources[/i] ; ressources vanilles et terres arables des 676 États intactes (+ protection cuivre sur 5 États initiaux).
[*][b]Données réelles[/b] : 6 nouveaux minerais et usines d'eau recalculés d'après [b]USGS/IAEA/EI/FAO[/b] avec la formule non linéaire originale.
[*][b]Exploration 1.15[/b] : 21 mines historiques de minerais communs en 1836 ; bauxite, minerais avancés, gaz, uranium et terres rares cachés au départ.
[*][b]Hydrologie (676 États)[/b] : dissocie hydroélectricité (116 traits conservés) du ruissellement ; intègre FAO, grands lacs (Baïkal, Grands Lacs) et fleuves (Nil, Amazone, Congo, Yangtsé).
[*][b]Fixes & 11 langues[/b] : retrait des traits miniers redondants, fusion des [i]defines[/i], 33 traits renouvelables restaurés, doublons neutralisés et localisation 11 langues.
[/list]

[h2]Ressources (v2.4.1)[/h2]
[table]
[tr][th]Ressource[/th][th]États[/th][th]Total[/th][th]Principaux États[/th][/tr]
[tr][td]Bauxite[/td][td]112[/td][td]16 501[/td][td]Guinée (2 080), Jamaïque (926), Queensland (890), Pará (856)[/td][/tr]
[tr][td]Uranium[/td][td]70[/td][td]6 000[/td][td]Syr-Daria (378), Saskatchewan (377), Australie-Mérid. (347)[/td][/tr]
[tr][td]Terres rares[/td][td]85[/td][td]20 003[/td][td]Mongolie-Int. (2 373), Tonkin (1 292), Minas Gerais (1 202)[/td][/tr]
[tr][td]Gaz naturel[/td][td]153[/td][td]30 001[/td][td]Côte des Pirates (2 436), Fars (1 287), Ob (1 265)[/td][/tr]
[tr][td]Min. communs[/td][td]195[/td][td]29 994[/td][td]Célèbes (1 154), Cap-du-Nord (1 150), Katanga (1 131)[/td][/tr]
[tr][td]Min. avancés[/td][td]148[/td][td]38 001[/td][td]Australie-Occ. (2 403), Antofagasta (2 350), Minas Gerais (1 857)[/td][/tr]
[tr][td]Usines d'eau[/td][td]676[/td][td]32 009[/td][td]Amazonas (184) ; Baïkal (98/81) & Nil (52/52/52)[/td][/tr]
[/table]

[h2]Base de données & téléchargements[/h2]
Vic3Database (pack de compatibilité Playset — combinable avec [b]Tech & Res[/b] / [b]VC[/b], comparaison jeu de base, carte interactive et packs Excel/8K) : [b][url=https://www.vic3database.org/fr/playset/tr-rr-compat]https://www.vic3database.org/fr/playset/tr-rr-compat[/url][/b]

[h2]Ordre de chargement[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] ou [b]Victorian Century (VC)[/b] (un seul)
[*][i](Optionnel)[/i] Traductions
[*][b][1.15] Tech & Res - Real Resources Compatibilité[/b] [i](En dernier)[/i]
[/olist]

[h2]IA & remerciements[/h2]
L'IA a aidé pour les scripts, visuels et traductions ; toutes les données sont vérifiées (USGS/IAEA/EI/FAO) et testées sur Victoria 3 (1.15). Merci à [b]Tech & Res[/b], [b]Explorable Real-World Resources[/b], ainsi qu'à [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3526893952]Tech & Res - Français[/url] (luluddof) et aux traducteurs de la communauté pour la terminologie !
```

---

## 9. 西班牙语（Spanish）

- **Título（Title）**: `[1.15] Tech & Res - Real Resources Parche de Compatibilidad`
- **Resumen corto（Short Summary）**: `Integra bauxita, uranio, tierras raras, gas natural, minerales y plantas de agua de Tech & Res en Explorable Real-World Resources usando datos reales (USGS/IAEA/EI/FAO), la fórmula no lineal original y exploración nativa 1.15.`

### Descripción Steam BBCode (Lista para copiar)

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources — Compatibilidad (v2.4.1)[/h1]

[quote]
[b][Requisitos y diseño][/b]
Suscríbete a [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b] y elige [b]UNO[/b]: [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] o [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] (no actives ambos; VC ya incluye Real-World Resources). Carga este parche [b]siempre al final[/b].
Los minerales siguen reservas reales [b]USGS/IAEA/EI/FAO[/b] (~3× los totales de Tech & Res, concentrados en zonas reales). Incluye [b]3 reglas de juego (v2.4.0)[/b] para ajustar exploración, piso industrial y migración.
[/quote]

[h2]Novedades v2.4.0: 3 reglas de juego y equilibrio[/h2]
[list]
[*][b]Regla 1 — Exploración e IA[/b]: por defecto [b]Difusión global[/b] (al desbloquear la tech cualquier país, los yacimientos mundiales —incl. IA atrasadas— se descubren gradualmente). También incluye [b]Instantánea[/b] y [b]Estricta por país[/b].
[*][b]Regla 2 — Equilibrio y piso industrial[/b]: por defecto [b]Geología real ajustada[/b] (+ mayor tasa inicial 1836 en minerales comunes); opción [b]Piso industrial[/b] para EE. UU., Europa y Japón.
[*][b]Regla 3 — Migración minera[/b]: [b]Activada[/b] por defecto — bono migratorio en estados mineros desbloqueados con menos de 1 M de habitantes (se retira al llegar a 1,5 M).
[/list]

[h2]Características clave[/h2]
[list]
[*][b]Cero desviación[/b]: sincronizado con [i]Explorable Real-World Resources[/i]; recursos vanilla y tierras de los 676 estados intactos (+ cobre histórico en 5 estados iniciales).
[*][b]Datos reales[/b]: 6 nuevos minerales y plantas de agua recalculados con [b]USGS/IAEA/EI/FAO[/b] y la fórmula no lineal original.
[*][b]Exploración 1.15[/b]: 21 minas históricas de minerales comunes en 1836; bauxita, avanzados, gas, uranio y tierras raras ocultos al inicio.
[*][b]Hidrología (676 estados)[/b]: separa hidroelectricidad (116 rasgos conservados) de la escorrentía; integra FAO, grandes lagos (Baikal, Grandes Lagos) y ríos (Nilo, Amazonas, Congo, Yangtsé).
[*][b]Correcciones y 11 idiomas[/b]: elimina rasgos mineros redundantes, fusiona [i]defines[/i], restaura 33 rasgos renovables, anula duplicados y añade localización en 11 idiomas.
[/list]

[h2]Resumen de recursos (v2.4.1)[/h2]
[table]
[tr][th]Recurso[/th][th]Estados[/th][th]Total[/th][th]Principales estados[/th][/tr]
[tr][td]Bauxita[/td][td]112[/td][td]16.501[/td][td]Guinea (2.080), Jamaica (926), Queensland (890), Pará (856)[/td][/tr]
[tr][td]Uranio[/td][td]70[/td][td]6.000[/td][td]Sir Daria (378), Saskatchewan (377), Australia Mer. (347)[/td][/tr]
[tr][td]Tierras raras[/td][td]85[/td][td]20.003[/td][td]Mongolia Int. (2.373), Tonkín (1.292), Minas Gerais (1.202)[/td][/tr]
[tr][td]Gas natural[/td][td]153[/td][td]30.001[/td][td]Costa Tregua (2.436), Fars (1.287), Obi (1.265)[/td][/tr]
[tr][td]Min. comunes[/td][td]195[/td][td]29.994[/td][td]Célebes (1.154), Cabo Norte (1.150), Katanga (1.131)[/td][/tr]
[tr][td]Min. avanzados[/td][td]148[/td][td]38.001[/td][td]Australia Occ. (2.403), Antofagasta (2.350), Minas Gerais (1.857)[/td][/tr]
[tr][td]Plantas de agua[/td][td]676[/td][td]32.009[/td][td]Amazonas (184); Baikal (98/81) y Nilo (52/52/52)[/td][/tr]
[/table]

[h2]Base de datos y descargas[/h2]
Vic3Database (paquete de compatibilidad Playset: combinable con [b]Tech & Res[/b] / [b]VC[/b], comparativa vanilla, mapa interactivo y paquetes Excel/8K): [b][url=https://www.vic3database.org/es/playset/tr-rr-compat]https://www.vic3database.org/es/playset/tr-rr-compat[/url][/b]

[h2]Orden de carga[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] o [b]Victorian Century (VC)[/b] (solo uno)
[*][i](Opcional)[/i] Traducciones
[*][b][1.15] Tech & Res - Real Resources Parche de Compatibilidad[/b] [i](Al final)[/i]
[/olist]

[h2]IA y créditos[/h2]
Se usó IA en scripts, galería y traducciones; todos los datos se contrastaron con USGS/IAEA/EI/FAO y se probaron en Victoria 3 (1.15). ¡Gracias a [b]Tech & Res[/b], [b]Explorable Real-World Resources[/b], y a los mods de traducción comunitarios ([url=https://steamcommunity.com/sharedfiles/filedetails/?id=3810114565]Traduccion al Español[/url] / [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3817610138]Milo[/url] y demás idiomas) por la referencia terminológica!
```

---

## 10. 巴西葡萄牙语（Portuguese - Brazil）

- **Título（Title）**: `[1.15] Tech & Res - Real Resources Patch de Compatibilidade`
- **Resumo curto（Short Summary）**: `Integra bauxita, urânio, terras raras, gás natural, minérios e estações de água do Tech & Res ao Explorable Real-World Resources com dados reais (USGS/IAEA/EI/FAO), fórmula não linear original e exploração nativa da 1.15.`

### Descrição Steam BBCode (Pronta para copiar)

```bbcode
[h1][1.15] Tech & Res × Explorable Real-World Resources — Compatibilidade (v2.4.1)[/h1]

[quote]
[b][Requisitos e proposta][/b]
Inscreva-se em [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3472248460][1.15] Tech & Res[/url][/b] e escolha [b]UM[/b]: [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3459869359]Explorable Real-World Resources[/url][/b] ou [b][url=https://steamcommunity.com/sharedfiles/filedetails/?id=3219394272]Victorian Century (VC)[/url][/b] (não ative ambos; o VC já inclui Real-World Resources). Carregue este patch [b]sempre por último[/b].
Os minerais seguem reservas reais [b]USGS/IAEA/EI/FAO[/b] (~3× os totais do Tech & Res, concentrados em zonas reais). Inclui [b]3 regras de jogo (v2.4.0)[/b] para exploração, piso industrial e migração.
[/quote]

[h2]Novidades v2.4.0: 3 regras de jogo e equilíbrio[/h2]
[list]
[*][b]Regra 1 — Exploração e IA[/b]: padrão [b]Difusão global[/b] (assim que qualquer país pesquisa a tech, jazidas no mundo todo — incl. IAs atrasadas — surgem gradualmente). Também inclui [b]Instantânea[/b] e [b]Estrita por país[/b].
[*][b]Regra 2 — Equilíbrio e piso industrial[/b]: padrão [b]Geologia ajustada[/b] (+ maior taxa inicial 1836 em minérios comuns); opção [b]Piso industrial[/b] para EUA, Europa e Japão.
[*][b]Regra 3 — Migração mineral[/b]: [b]Ativada[/b] por padrão — bônus migratório para estados minerais desbloqueados com menos de 1 M de habitantes (removido em 1,5 M).
[/list]

[h2]Principais recursos[/h2]
[list]
[*][b]Zero alteração base[/b]: sincronizado com [i]Explorable Real-World Resources[/i]; recursos originais e terras dos 676 estados intactos (+ cobre histórico em 5 estados).
[*][b]Dados reais[/b]: 6 novos minerais e estações de água recalculados com [b]USGS/IAEA/EI/FAO[/b] e a fórmula não linear original.
[*][b]Exploração 1.15[/b]: 21 minas históricas de minérios comuns em 1836; bauxita, avançados, gás, urânio e terras raras ocultos no início.
[*][b]Hidrologia (676 estados)[/b]: separa hidrelétricas (116 traços mantidos) do escoamento; integra FAO, grandes lagos (Baikal, Grandes Lagos) e rios (Nilo, Amazonas, Congo, Yangtzé).
[*][b]Correções e 11 idiomas[/b]: remove traços minerais redundantes, mescla [i]defines[/i], restaura 33 traços renováveis, neutraliza duplicatas e inclui localização em 11 idiomas.
[/list]

[h2]Resumo dos recursos (v2.4.1)[/h2]
[table]
[tr][th]Recurso[/th][th]Estados[/th][th]Total[/th][th]Principais estados[/th][/tr]
[tr][td]Bauxita[/td][td]112[/td][td]16.501[/td][td]Guiné (2.080), Jamaica (926), Queensland (890), Pará (856)[/td][/tr]
[tr][td]Urânio[/td][td]70[/td][td]6.000[/td][td]Syr Darya (378), Saskatchewan (377), Austrália Sul (347)[/td][/tr]
[tr][td]Terras raras[/td][td]85[/td][td]20.003[/td][td]Mongólia Int. (2.373), Tonquim (1.292), Minas Gerais (1.202)[/td][/tr]
[tr][td]Gás natural[/td][td]153[/td][td]30.001[/td][td]Costa Trégua (2.436), Fars (1.287), Ob (1.265)[/td][/tr]
[tr][td]Min. comuns[/td][td]195[/td][td]29.994[/td][td]Célebes (1.154), Cabo Norte (1.150), Katanga (1.131)[/td][/tr]
[tr][td]Min. avançados[/td][td]148[/td][td]38.001[/td][td]Austrália Ocid. (2.403), Antofagasta (2.350), Minas Gerais (1.857)[/td][/tr]
[tr][td]Estações de água[/td][td]676[/td][td]32.009[/td][td]Amazonas (184); Baikal (98/81) e Nilo (52/52/52)[/td][/tr]
[/table]

[h2]Banco de dados e downloads[/h2]
Vic3Database (pacote de compatibilidade Playset: combinável com [b]Tech & Res[/b] / [b]VC[/b], comparativo vanilla, mapa interativo e pacotes Excel/8K): [b][url=https://www.vic3database.org/pt-br/playset/tr-rr-compat]https://www.vic3database.org/pt-br/playset/tr-rr-compat[/url][/b]

[h2]Ordem de carregamento[/h2]
[olist]
[*][b][1.15] Tech & Res[/b]
[*][b]Explorable Real-World Resources[/b] ou [b]Victorian Century (VC)[/b] (apenas um)
[*][i](Opcional)[/i] Traduções
[*][b][1.15] Tech & Res - Real Resources Patch de Compatibilidade[/b] [i](Por último)[/i]
[/olist]

[h2]IA e créditos[/h2]
IA auxiliou nos scripts, imagens e traduções; todos os valores foram conferidos com USGS/IAEA/EI/FAO e testados no Victoria 3 (1.15). Obrigado a [b]Tech & Res[/b], [b]Explorable Real-World Resources[/b] e aos tradutores da comunidade, em especial [url=https://steamcommunity.com/sharedfiles/filedetails/?id=3496243816]Tech & Res - Tradução PT-BR[/url] (Cross), pela referência terminológica!
```

---

## 11. Steam 创意工坊更新日志（Change Notes — v2.4.1）

```bbcode
[h2]v2.4.1 深度排雷与机制修复 / Deep Audit & Bugfix Update[/h2]

[b]中文更新说明：[/b]
[list]
[*][b]修复开局游戏规则生效时机[/b]：将规则初始化从 [i]on_game_started[/i]（选国大厅改规则前触发）迁移至 [i]on_game_started_after_lobby[/i]，确保在选国界面切换「工业区保底」或关闭「矿产飞地移民倾斜」时 100% 生效，并新增关闭飞地移民规则时的残留修正兜底清理。
[*][b]修复「科技解锁即全图发现」模式下普通矿石开局未即时发现[/b]：1836 开局存在国家持有 [i]竖井采矿[/i] 时，现在会按所选规则立即触发普通矿石全图发现或首轮全球扩散，并补齐科技解锁钩子的普通矿石扩散分支。
[*][b]修复州区资源与特质缺漏[/b]：清除阿根廷胡胡伊（STATE_JUJUY）总储量为 0 的无效金矿田空块；为直隶与山东补回原版「黄河」特质（修复 1.15.3 [i]on_river[/i] 沿河判定失效）；为南美巴西/巴拉圭/阿根廷 10 个州补回 16 条原版地形与农业风味特质；批量清理 49 处 [i]capped_resources[/i] 中的冗余零值项。
[*][b]元数据与本地化完善[/b]：在 [i]metadata.json[/i] 中正式声明对 [i][1.15] Tech & Res[/i]（[i]tech.res[/i]）的前置依赖；为 11 语种本地化补齐 [i]bg_water_farms[/i]（水资源盆地）与 [i]bg_uranium_mining[/i]（铀矿）建筑组词条。
[*][b]在线资料站同步升级（Vic3Database 2.3.002）[/b]：兼容包已正式整合为 Vic3Database Playset 专属组合（[url=https://www.vic3database.org/zh/playset/tr-rr-compat]vic3database.org/zh/playset/tr-rr-compat[/url]），支持首屏无闪烁直出、叠加 [i]Tech & Res[/i] / [i]VC[/i] 浏览、原版资源对比、17 份 Excel + 19 张 8K 图下载与多槽位自定义汉化导入（旧链接 [i]/tr-rr-compat/[/i] 自动单跳规范重定向）。
[/list]

[b]English Change Notes:[/b]
[list]
[*][b]Fixed Game Rule Initialization Timing[/b]: Moved startup rule hook from [i]on_game_started[/i] (fires before lobby rule edits) to [i]on_game_started_after_lobby[/i], ensuring lobby changes to Industrial Core Floor and Mining Enclave Migration take effect reliably, with an automatic cleanup fallback when enclave migration is disabled.
[*][b]Fixed Common Ores Discovery in Instant Global Mode[/b]: When countries already start with [i]Shaft Mining[/i] in 1836, the selected discovery rule (Instant Global or initial Global Diffusion roll) now triggers immediately at campaign start, and the missing Global Diffusion branch on [i]on_acquired_technology[/i] has been restored.
[*][b]State Region Resource & Trait Fixes[/b]: Removed the invalid 0/0 empty [i]building_gold_field[/i] block in Jujuy; restored vanilla [i]state_trait_yellow_river[/i] to Zhili and Shandong (fixing vanilla 1.15.3 [i]on_river[/i] trigger checks); restored 16 missing vanilla terrain/agricultural traits across 10 South American states; cleaned up 49 redundant [i]= 0[/i] entries in [i]capped_resources[/i].
[*][b]Metadata & Localization Polish[/b]: Declared explicit [i]tech.res[/i] dependency in [i]metadata.json[/i]; added missing [i]bg_water_farms[/i] and [i]bg_uranium_mining[/i] building group localization keys across all 11 supported languages.
[*][b]Online Database Sync (Vic3Database 2.3.002)[/b]: Migrated the online companion reference to Vic3Database's Playset-only compat pack route ([url=https://www.vic3database.org/en/playset/tr-rr-compat]vic3database.org/en/playset/tr-rr-compat[/url]), featuring zero-flash Playset SSR, layering with [i]Tech & Res[/i] or [i]VC[/i], vanilla resource diffs, combined Excel/8K map downloads, and multi-slot custom localization import (legacy [i]/tr-rr-compat/[/i] links redirect cleanly).
[/list]
```
