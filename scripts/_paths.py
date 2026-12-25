#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
跨平台零硬编码路径解析工具。

优先级：
1. 显式环境变量覆盖：
   - TECH_RES_DIR       : [1.15] Tech & Res 模组目录 (Workshop ID 3472248460)
   - REAL_RES_DIR       : Explorable Real-World Resources 模组目录 (Workshop ID 3459869359)
   - VIC3_GAME_DIR      : Victoria 3 游戏 game 目录
   - STEAM_LIBRARY      : 自定义 Steam 库根目录（支持 os.pathsep 分隔多个路径）
   - ERWR_DATASETS_DIR  : Explorable Real-World Resources datasets 参考表目录（可选）
   - TRRR_SITE_DIR      : 在线预览子站静态构建目录（仅渲染 8K 图/画廊时可选）
2. 自动探测本机已安装的 Steam 库（解析 Windows 注册表 / libraryfolders.vdf / 标准跨平台挂载点）。
3. 仓库内部路径统一基于 PROJECT_ROOT 相对解析与序列化，确保生成产物不泄漏任何本机绝对路径。
"""

from __future__ import annotations

import os
import re
import string
import sys
from pathlib import Path

VIC3_APP_ID = "529340"
TECH_RES_WORKSHOP_ID = "3472248460"
REAL_RES_WORKSHOP_ID = "3459869359"

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent


def rel_to_project(path: Path) -> str:
    """将项目内路径转为相对 PROJECT_ROOT 的 POSIX 路径，防止 JSON 产物写入本机绝对路径。"""
    resolved = path.resolve()
    try:
        return resolved.relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_libraryfolders_vdf(vdf_path: Path) -> list[Path]:
    libs: list[Path] = []
    if not vdf_path.is_file():
        return libs
    try:
        text = vdf_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return libs
    for match in re.finditer(r'"path"\s+"([^"]+)"', text):
        raw = match.group(1).replace("\\\\", "\\")
        p = Path(raw)
        if p.is_dir():
            libs.append(p)
    return libs


def discover_steam_libraries() -> list[Path]:
    """跨平台自动发现本机所有 Steam 库根目录（每个根目录下含 steamapps/）。"""
    candidates: list[Path] = []

    env_libs = os.environ.get("STEAM_LIBRARY", "").strip()
    if env_libs:
        for part in env_libs.split(os.pathsep):
            if part.strip():
                candidates.append(Path(part.strip()))

    if sys.platform == "win32":
        try:
            import winreg

            reg_locations = [
                (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
            ]
            for hive, subkey, val_name in reg_locations:
                try:
                    with winreg.OpenKey(hive, subkey) as key:
                        val, _ = winreg.QueryValueEx(key, val_name)
                        if val:
                            candidates.append(Path(str(val)))
                except OSError:
                    continue
        except ImportError:
            pass

        pf86 = os.environ.get("ProgramFiles(x86)")
        if pf86:
            candidates.append(Path(pf86) / "Steam")
        for letter in string.ascii_uppercase:
            drive_root = Path(f"{letter}:/")
            if drive_root.exists():
                candidates.append(drive_root / "SteamLibrary")
                candidates.append(drive_root / "Steam")
    else:
        home = Path.home()
        candidates.extend(
            [
                home / ".local" / "share" / "Steam",
                home / ".steam" / "steam",
                home / "Library" / "Application Support" / "Steam",
            ]
        )

    expanded: list[Path] = []
    seen: set[str] = set()

    def _add(p: Path) -> None:
        key = str(p).lower() if sys.platform == "win32" else str(p)
        if key not in seen and p.is_dir():
            seen.add(key)
            expanded.append(p)

    for base in candidates:
        _add(base)
        vdf = base / "steamapps" / "libraryfolders.vdf"
        for extra in _parse_libraryfolders_vdf(vdf):
            _add(extra)

    return expanded


def resolve_workshop_mod_dir(workshop_id: str, env_var: str) -> Path:
    env_val = os.environ.get(env_var, "").strip()
    if env_val:
        return Path(env_val)
    rel = Path("steamapps") / "workshop" / "content" / VIC3_APP_ID / workshop_id
    for lib in discover_steam_libraries():
        target = lib / rel
        if target.is_dir():
            return target
    return Path("steamapps") / "workshop" / "content" / VIC3_APP_ID / workshop_id


def resolve_tech_res_dir() -> Path:
    return resolve_workshop_mod_dir(TECH_RES_WORKSHOP_ID, "TECH_RES_DIR")


def resolve_real_res_dir() -> Path:
    return resolve_workshop_mod_dir(REAL_RES_WORKSHOP_ID, "REAL_RES_DIR")


def resolve_game_dir() -> Path:
    env_val = os.environ.get("VIC3_GAME_DIR", "").strip()
    if env_val:
        return Path(env_val)
    rel = Path("steamapps") / "common" / "Victoria 3" / "game"
    for lib in discover_steam_libraries():
        target = lib / rel
        if target.is_dir():
            return target
    return rel


def resolve_erwr_datasets_dir() -> Path:
    env_val = os.environ.get("ERWR_DATASETS_DIR", "").strip()
    if env_val:
        return Path(env_val)
    search_relatives = [
        PROJECT_ROOT / "upstream_datasets" / "Explorable Real-World Resources datasets",
        PROJECT_ROOT.parent / "Explorable Real-World Resources datasets",
    ]
    if len(PROJECT_ROOT.parents) >= 2:
        ws_root = PROJECT_ROOT.parents[1]
        search_relatives.extend(
            [
                ws_root / "素材库与知识库" / "Explorable Real-World Resources datasets",
                ws_root / "Explorable Real-World Resources datasets",
            ]
        )
    for cand in search_relatives:
        if cand.is_dir():
            return cand
    return search_relatives[0]


def resolve_preview_site_dir() -> Path:
    env_val = os.environ.get("TRRR_SITE_DIR", "").strip()
    if env_val:
        return Path(env_val)
    candidates = [PROJECT_ROOT.parent / "vic3database" / "site" / "tr-rr-compat"]
    if len(PROJECT_ROOT.parents) >= 2:
        candidates.insert(0, PROJECT_ROOT.parents[1] / "vic3database" / "site" / "tr-rr-compat")
    for cand in candidates:
        if cand.is_dir():
            return cand
    return candidates[0]


def resolve_system_font(filenames: list[str]) -> Path:
    """跨平台按候选文件名查找系统字体目录中的字体文件。"""
    font_dirs: list[Path] = []
    env_font_dir = os.environ.get("SYSTEM_FONTS_DIR", "").strip()
    if env_font_dir:
        font_dirs.append(Path(env_font_dir))
    if sys.platform == "win32":
        windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or ""
        if windir:
            font_dirs.append(Path(windir) / "Fonts")
        local_app = os.environ.get("LOCALAPPDATA", "")
        if local_app:
            font_dirs.append(Path(local_app) / "Microsoft" / "Windows" / "Fonts")
    elif sys.platform == "darwin":
        font_dirs.extend([Path("/System/Library/Fonts"), Path("/Library/Fonts"), Path.home() / "Library" / "Fonts"])
    else:
        font_dirs.extend([Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".local" / "share" / "fonts"])

    for name in filenames:
        for fdir in font_dirs:
            fp = fdir / name
            if fp.is_file():
                return fp
    return Path(filenames[0])
