#!/usr/bin/env python3
"""VPX Screen Manager: a table's ``medias`` files, PinUP Popper's media for it, and copying what is missing.

VPX 10.9 reads ``<table>\\medias\\(Type) <name>.ext`` and prefers the table's own name; MediaLoop plays the
``(Backglass)``, ``(ScoreView)`` and ``(Topper)`` ones, unless the table's ``.ini`` names other files.  Popper keeps
``POPMedia\\<emulator>\\<screen>\\<game>.ext``.  Popper's files and database are only read.  Standard library only.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import fitter_b2s as b2s
import fitter_ini as ini_file

IMAGES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".apng"}
VIDEOS = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".mpg", ".mpeg", ".m4v", ".f4v", ".wmv", ".flv"}
AUDIO = {".mp3", ".ogg", ".wav", ".wma", ".flac", ".m4a"}
# (medias type, Popper folders in order of preference, needed)
TYPES = (("Playfield", ("playfield",), True), ("Backglass", ("backglass",), True),
         ("ScoreView", ("menu", "scoreview", "fulldmd"), True), ("Wheel", ("wheel",), True),
         ("Topper", ("topper",), False), ("Audio", ("audio",), False), ("AudioLaunch", ("audiolaunch",), False),
         ("Loading", ("loading",), False), ("GameInfo", ("gameinfo",), False), ("GameHelp", ("gamehelp",), False))
PLUGIN_KEYS = ("Backglass", "ScoreView", "Topper")
# The Media Checker's columns.  10.9's ``(Type)`` files pair with a Popper folder; Popper's FullDMD screen (5) keeps its media
# in ``Menu``.  These Popper folders have no 10.9 type, and ``System`` gets a column only when a file there is named after the table.
PAIRS = (("Playfield", "PlayField"), ("Backglass", "BackGlass"), ("ScoreView", "Menu"), ("Wheel", "Wheel"), ("Topper", "Topper"),
         ("Audio", "Audio"), ("AudioLaunch", "AudioLaunch"), ("Loading", "Loading"), ("GameInfo", "GameInfo"), ("GameHelp", "GameHelp"))
POPPER_ONLY = ("DMD", "GameSelect", "Other1", "Other2")
SYSTEM = "System"


def _extensions(kind: str) -> set[str]:
    return AUDIO if kind.startswith("Audio") else IMAGES | VIDEOS


def extensions_for(key: str) -> set[str]:
    """What a column may hold: sound for Audio and AudioLaunch, pictures and videos for the rest."""
    return _extensions(key)


def _child(parent: Path, name: str) -> Path | None:
    try:
        return next((p for p in parent.iterdir() if p.name.casefold() == name.casefold()), None)
    except OSError:
        return None


def _files(folder: Path | None) -> list[Path]:
    try:
        return sorted((p for p in folder.iterdir() if p.is_file()), key=lambda p: p.name.casefold()) if folder else []
    except OSError:
        return []


def find_popper(tables: Path, given: str = "") -> Path | None:
    """The PinUPSystem folder: the one given, else beside or above the VPX folder, else the usual places."""
    places = [Path(given)] if given else [p / "PinUPSystem" for p in list(tables.parents)[:3]] + [
        Path("C:/vPinball/PinUPSystem"), Path("C:/PinUPSystem")]
    for p in places:
        try:
            if p.is_dir() and (_child(p, "POPMedia") or _child(p, "PUPDatabase.db")):
                return p
        except OSError:
            continue
    return None


class Popper:
    """What Popper calls each table, and where its media is.  Read once, then asked per table."""

    def __init__(self, pinup: Path | None) -> None:
        self.root = pinup
        self.games: dict[str, list[tuple[str, Path | None]]] = {}
        self.dirs: list[Path] = []
        self._cache: dict[Path, dict[str, list[Path]]] = {}
        if pinup is None:
            return
        db = _child(pinup, "PUPDatabase.db")
        if db is not None:
            try:
                con = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
                try:
                    emus = {r[0]: (str(r[1] or ""), str(r[2] or "")) for r in con.execute("SELECT EMUID, EmuName, DirMedia FROM Emulators")}
                    for file_name, game, emu in con.execute("SELECT GameFileName, GameName, EMUID FROM Games"):
                        stem = re.split(r"[\\/]+", str(file_name or ""))[-1]
                        if not stem.casefold().endswith(".vpx"):
                            continue
                        media = Path(emus[emu][1]) if emu in emus and emus[emu][1] else None
                        self.games.setdefault(stem[:-4].casefold(), []).append((str(game or stem[:-4]), media))
                    self.dirs = [Path(d) for n, d in emus.values() if d and "visual pinball" in n.casefold()]
                finally:
                    con.close()
            except (sqlite3.Error, OSError, ValueError):
                pass
        pop = _child(pinup, "POPMedia")
        default = _child(pop, "Visual Pinball X") if pop else None
        if default is not None:
            self.dirs.append(default)

    def files(self, stem: str, folder_name: str) -> dict[str, list[Path]]:
        """``{popper folder (lower case): the table's files there}``."""
        games = self.games.get(stem.casefold(), [])
        keys = list(dict.fromkeys([g.casefold() for g, _ in games] + [stem.casefold(), folder_name.casefold()]))
        dirs = list(dict.fromkeys([d for _, d in games if d is not None] + self.dirs))
        out: dict[str, list[Path]] = {}
        for media in dirs:
            if media not in self._cache:
                try:
                    subs = [p for p in media.iterdir() if p.is_dir()]
                except OSError:
                    subs = []
                self._cache[media] = {p.name.casefold(): _files(p) for p in subs}
            for sub, files in self._cache[media].items():
                if sub in out:
                    continue
                for key in keys:
                    hit = [f for f in files if re.fullmatch(re.escape(key) + r"(?: ?\(\d+\)|0\d)?", f.stem.casefold())]
                    if hit:
                        out[sub] = hit
                        break
        return out


def popper_pick(found: dict[str, list[Path]], kind: str) -> tuple[str, list[Path]]:
    """``(popper folder, files)`` that stand for this medias type; ("", []) when Popper has none."""
    for sub in next(t[1] for t in TYPES if t[0] == kind):
        files = [f for f in found.get(sub, []) if f.suffix.casefold() in _extensions(kind)]
        if files:
            return sub, files
    return "", []


def medias_files(folder: Path, kind: str) -> list[Path]:
    """The table's ``(Type) *`` files, the one VPX would show first."""
    prefix = f"({kind.casefold()})"
    files = [f for f in _files(_child(folder, "medias"))
             if f.name.casefold().startswith(prefix) and f.suffix.casefold() in _extensions(kind)]
    stems = [p.stem.casefold() for p in folder.glob("*.vpx")]

    def rank(f: Path) -> tuple[int, int, str]:
        name = f.stem[len(prefix):].strip().casefold()
        return (0 if name in stems else 1 if name == folder.name.casefold() else 2,
                0 if f.suffix.casefold() in VIDEOS else 1, f.name.casefold())

    return sorted(files, key=rank)


def _more(names: list[str]) -> str:
    return "" if not names else names[0] + (f" (+{len(names) - 1} more)" if len(names) > 1 else "")


def shown(folder: Path, popper: Popper) -> dict[str, dict[str, str]]:
    """``{Playfield | Backglass | ScoreView | Topper: {medias, popper}}``: the file each is set to show."""
    vpx = next(iter(sorted(folder.glob("*.vpx"))), None)
    stem = vpx.stem if vpx else folder.name
    found = popper.files(stem, folder.name)
    ini = folder / f"{stem}.ini"
    plugin = ini_file.parse(ini.read_bytes()).get("plugin.medialoop", {}) if ini.is_file() else {}
    out = {}
    for kind in ("Playfield", *PLUGIN_KEYS):
        own = plugin.get(kind.casefold()) if kind in PLUGIN_KEYS else None
        if own is not None:
            value = own[2].split(";", 1)[0].strip()
            mine = f"{value} (set in the table's .ini)" if value and value.casefold() != "none" else "switched off in the table's .ini"
        else:
            mine = _more([f.name for f in medias_files(folder, kind)])
        sub, files = popper_pick(found, kind)
        theirs = _more([f.name for f in files])
        out[kind] = {"medias": mine, "popper": f"{files[0].parent.name}\\{theirs}" if files else ""}
    return out


def check_table(folder: Path, popper: Popper, topper_on: bool = False) -> dict[str, Any]:
    """``{table, items: [{type, needed, medias, popper, copy}]}`` for what is needed, there, or could be copied."""
    vpx = next(iter(sorted(folder.glob("*.vpx"))), None)
    found = popper.files(vpx.stem if vpx else folder.name, folder.name)
    items = []
    for kind, _, needed in TYPES:
        needed = needed or (kind == "Topper" and topper_on)
        have = [f.name for f in medias_files(folder, kind)]
        files = popper_pick(found, kind)[1]
        if not (needed or have or files):
            continue
        items.append({"type": kind, "needed": needed, "medias": _more(have),
                      "popper": f"{files[0].parent.name}\\{_more([f.name for f in files])}" if files else "",
                      "copy": bool(files and not have)})
    return {"table": folder.name, "items": items}


def copy(folder: Path, popper: Popper, types: list[str]) -> list[str]:
    """Copy Popper's files into ``medias`` for the types the table has none of.  Nothing is overwritten."""
    vpx = next(iter(sorted(folder.glob("*.vpx"))), None)
    if vpx is None:
        raise ValueError(f"No .vpx file in {folder.name}.")
    found = popper.files(vpx.stem, folder.name)
    keys = sorted([g for g, _ in popper.games.get(vpx.stem.casefold(), [])] + [vpx.stem, folder.name], key=len, reverse=True)
    target = _child(folder, "medias") or folder / "medias"
    made: list[Path] = []
    for kind, _, _ in TYPES:
        if kind not in types or medias_files(folder, kind):
            continue
        for source in popper_pick(found, kind)[1]:
            extra = next((source.stem[len(k):] for k in keys if source.stem.casefold().startswith(k.casefold())), "")
            dest = target / f"({kind}) {vpx.stem}{extra}{source.suffix}"
            if dest.exists():
                continue
            target.mkdir(exist_ok=True)
            part = dest.with_name(dest.name + ".part")
            shutil.copyfile(source, part)
            os.replace(part, dest)
            made.append(dest)
    if made:
        ini_file.record(folder, f"Popper media copied to medias ({len(made)} file(s))", {}, made=made)
    return [p.name for p in made]


# --------------------------------------------------------------------------- the Media Checker's model

def _stem(folder: Path) -> str:
    vpx = next(iter(sorted(folder.glob("*.vpx"))), None)
    return vpx.stem if vpx else folder.name


def _named(files: list[Path], key: str) -> list[Path]:
    return [f for f in files if f.suffix.casefold() in _extensions(key)]


def content_ids(paths: list[str]) -> dict[str, str]:
    """``{path: id}``: files with the same content get the same id, any others their own path.  A file is read only when
    another one has its size; a big one by its first, middle and last megabyte."""
    by_size: dict[int, list[str]] = {}
    for p in dict.fromkeys(x for x in paths if x):
        try:
            by_size.setdefault(Path(p).stat().st_size, []).append(p)
        except OSError:
            continue
    out: dict[str, str] = {}
    for size, group in by_size.items():
        if len(group) == 1:
            out[group[0]] = group[0]
            continue
        for p in group:
            try:
                digest = hashlib.sha1()
                with open(p, "rb") as fh:
                    if size <= 8 << 20:
                        digest.update(fh.read())
                    else:
                        for at in (0, size // 2, size - (1 << 20)):
                            fh.seek(at)
                            digest.update(fh.read(1 << 20))
                out[p] = f"{size}:{digest.hexdigest()}"
            except OSError:
                out[p] = p
    return out


def matrix(folder: Path, popper: Popper, types: list[str] | None = None) -> dict[str, Any]:
    """One table's media on both sides, one cell per column: ``{table, stem, game, known, cells: [...]}``.

    A cell is ``{key, vpx, popper, vpx_files, b2s, popper_files, popper_folder, state}``: ``key`` is the 10.9 type (or the
    Popper-only folder), ``vpx`` that type or "" for a Popper-only folder, ``popper`` the Popper folder name; ``state`` is
    ``both``, ``one`` (a file on one side only) or ``none``.  A Popper-only folder is ``both`` or ``none``.  The table's
    ``.directb2s`` counts as a 10.9 Backglass (``b2s``).
    """
    stem = _stem(folder)
    found = popper.files(stem, folder.name)
    games = popper.games.get(stem.casefold(), [])
    has_b2s = b2s.file(folder) is not None
    cells: list[dict[str, Any]] = []
    for vpx_type, pop in PAIRS:
        if types is not None and vpx_type not in types:
            continue
        mine = [f.name for f in medias_files(folder, vpx_type)]
        sub, files = popper_pick(found, vpx_type)
        first = medias_files(folder, vpx_type)
        cell = {"key": vpx_type, "vpx": vpx_type, "popper": pop, "vpx_files": mine, "b2s": vpx_type == "Backglass" and has_b2s,
                "vpx_path": str(first[0]) if first else "", "popper_path": str(files[0]) if files else "",
                "popper_files": [f.name for f in files], "popper_folder": files[0].parent.name if files else pop}
        here = bool(mine) or cell["b2s"]
        cell["state"] = "both" if here and files else "one" if here or files else "none"
        cells.append(cell)
    extra = [(k, k) for k in POPPER_ONLY] + ([(SYSTEM, SYSTEM)] if _named(found.get(SYSTEM.casefold(), []), SYSTEM) else [])
    for key, pop in extra:
        if types is not None and key not in types:
            continue
        files = _named(found.get(pop.casefold(), []), key)
        cells.append({"key": key, "vpx": "", "popper": pop, "vpx_files": [], "b2s": False, "popper_files": [f.name for f in files],
                      "vpx_path": "", "popper_path": str(files[0]) if files else "",
                      "popper_folder": files[0].parent.name if files else pop, "state": "both" if files else "none"})
    ids = content_ids([c[k] for c in cells for k in ("vpx_path", "popper_path")])  # the same picture on both sides, or under two types
    for c in cells:
        c["vpx_id"], c["popper_id"] = ids.get(c["vpx_path"], ""), ids.get(c["popper_path"], "")
    return {"table": folder.name, "stem": stem, "game": games[0][0] if games else "", "known": bool(games), "cells": cells}


def grid(folders: list[Path], popper: Popper, progress: Any = None) -> list[dict[str, Any]]:
    """``matrix`` for each table folder, in name order (file names only, so it is quick).  ``progress(n, total, name)`` is called per table."""
    out = []
    for n, folder in enumerate(folders, 1):
        if progress is not None:
            progress(n, len(folders), folder.name)
        out.append(matrix(folder, popper))
    return sorted(out, key=lambda r: r["table"].casefold())


def columns() -> list[dict[str, str]]:
    """Every column the Media tab can show: ``{key, vpx, popper}``."""
    return ([{"key": v, "vpx": v, "popper": p} for v, p in PAIRS] + [{"key": k, "vpx": "", "popper": k} for k in POPPER_ONLY]
            + [{"key": SYSTEM, "vpx": "", "popper": SYSTEM}])


def popper_files(folder: Path, popper: Popper, key: str) -> list[Path]:
    """The table's files in one Popper column (``key`` as in ``matrix``), as paths."""
    found = popper.files(_stem(folder), folder.name)
    pair = next((v for v, p in PAIRS if v == key), "")
    return popper_pick(found, pair)[1] if pair else _named(found.get(key.casefold(), []), key)


def popper_target(folder: Path, popper: Popper, key: str) -> dict[str, Any]:
    """Where a copy into one Popper column goes: ``{ok, reason, dir, game}``.  The file is named after the game's name in
    Popper's database, so a table Popper does not list cannot be a target."""
    stem = _stem(folder)
    if key not in {v for v, _ in PAIRS} | set(POPPER_ONLY) | {SYSTEM}:
        return {"ok": False, "reason": f"{key} is not a Popper media folder.", "dir": None, "game": ""}
    if popper.root is None:
        return {"ok": False, "reason": "PinUP Popper was not found: set its folder under Setup.", "dir": None, "game": ""}
    games = popper.games.get(stem.casefold(), [])
    if not games:
        return {"ok": False, "reason": f"Popper does not list {stem}.vpx, so it has no name to give a file.", "dir": None, "game": ""}
    pop = next((p for v, p in PAIRS if v == key), key)
    roots = [d for _, d in games if d is not None] + popper.dirs
    root = next((d for d in roots if d.is_dir()), None)
    if root is None:
        return {"ok": False, "reason": "Popper's media folder for this emulator was not found.", "dir": None, "game": games[0][0]}
    name = re.sub(r'[<>:"/\\|?*]', "", games[0][0]).strip()
    return {"ok": bool(name), "reason": "" if name else "Popper's name for this table is not a usable file name.",
            "dir": _child(root, pop) or root / pop, "game": name}


def plan_copy(folder: Path, popper: Popper, source: Path, to_side: str, to_key: str) -> dict[str, Any]:
    """What ``copy_one`` would do: ``{ok, error, dest, old}``.  ``old`` is the file already there under that name (Replace would swap it)."""
    def no(why: str) -> dict[str, Any]:
        return {"ok": False, "error": why, "dest": None, "old": None, "extra": None}

    if not source.is_file():
        return no("That file is not there any more.")
    if to_side not in ("vpx", "popper"):
        return no("Choose where to copy to.")
    if source.suffix.casefold() not in extensions_for(to_key):
        return no(f"A {source.suffix.casefold() or 'file without an extension'} file cannot be {to_key} media "
                  f"({'sound' if to_key.startswith('Audio') else 'pictures and videos'} only).")
    stem = _stem(folder)
    if to_side == "vpx":
        if to_key not in {v for v, _ in PAIRS}:
            return no(f"{to_key} has no 10.9 type: it exists only in Popper.")
        if not any(folder.glob("*.vpx")):
            return no(f"No .vpx file in {folder.name}.")
        target = _child(folder, "medias") or folder / "medias"
        dest = target / f"({to_key}) {stem}{source.suffix}"
    else:
        info = popper_target(folder, popper, to_key)
        if not info["ok"]:
            return no(info["reason"])
        dest = info["dir"] / f"{info['game']}{source.suffix}"
    here = {f.name.casefold(): f for f in _files(dest.parent)}
    old = here.get(dest.name.casefold())
    if old is not None and source.resolve() == old.resolve():
        return no("That file is already there.")
    extra = None  # the name an added file gets beside the one there: "<name> (2).ext", then (3) ...
    if old is not None:
        n = 2
        while f"{dest.stem} ({n}){dest.suffix}".casefold() in here:
            n += 1
        extra = dest.with_name(f"{dest.stem} ({n}){dest.suffix}")
    return {"ok": True, "error": "", "dest": dest, "old": old, "extra": extra}


def copy_one(folder: Path, popper: Popper, source: Path, to_side: str, to_key: str, replace: bool = False, add: bool = False) -> Path:
    """Copy one file into a column (``to_side`` is ``vpx`` or ``popper``, ``to_key`` a column key).  Written through ``.part``.

    When the name is taken, ``add`` saves it beside the one there as ``<name> (2)`` (VPX, MediaLoop and Popper all take
    more than one file of a type), and ``replace`` swaps it, keeping the old file in the table's backup folder first.
    Otherwise nothing is written.  The copy is recorded so the table's Undo takes it back, whichever side it went to.
    """
    plan = plan_copy(folder, popper, source, to_side, to_key)
    if not plan["ok"]:
        raise ValueError(plan["error"])
    dest, old = plan["dest"], plan["old"]
    if old is not None and add:
        dest, old = plan["extra"], None
    if old is not None and not replace:
        raise ValueError(f"{old.name} is already in {dest.parent.name}: choose Add to keep both, or Replace (the old one is kept).")
    swapped: list[tuple[Path, Path]] = []
    if old is not None:
        keep = folder / ini_file.BACKUP_DIR / f"media-{datetime.now().strftime('%Y%m%d-%H%M%S')}" / f"{to_side}__{old.name}"
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(old, keep)
        swapped.append((old, keep))
        dest = old
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    try:
        shutil.copyfile(source, part)
        os.replace(part, dest)
    finally:
        if part.exists():
            part.unlink()
    where = "medias" if to_side == "vpx" else f"Popper {dest.parent.name}"
    ini_file.record(folder, f"Media copied: {source.name} to {where}" + (" (replaced)" if swapped else ""), {},
                    made=[] if swapped else [dest], replaced=swapped)
    return dest


def _info(path: Path, origin: str, name: str = "") -> dict[str, Any]:
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    ext = path.suffix.casefold()
    return {"name": name or path.name, "path": str(path), "size": size, "from": origin,
            "kind": "image" if ext in IMAGES else "video" if ext in VIDEOS else "audio" if ext in AUDIO else ""}


def detail(folder: Path, popper: Popper, cache: Path = b2s.CACHE) -> dict[str, Any]:
    """One table for the Media Editor: ``matrix`` plus, per column, the files with their paths and sizes, and where a copy to Popper goes."""
    m = matrix(folder, popper)
    found = popper.files(m["stem"], folder.name)
    blocks = []
    for cell in m["cells"]:
        vpx_files = [_info(f, "vpx") for f in medias_files(folder, cell["vpx"])] if cell["vpx"] else []
        note = ""
        if cell["b2s"]:
            pic = b2s.backglass_picture(folder, cache)
            if pic is not None:
                vpx_files.append(_info(pic, "b2s", f"{m['stem']}.directb2s (its backglass picture)"))
            else:
                note = "The table's .directb2s has no backglass picture that can be read."
        pair = cell["vpx"]
        files = popper_pick(found, pair)[1] if pair else _named(found.get(cell["key"].casefold(), []), cell["key"])
        target = popper_target(folder, popper, cell["key"])
        blocks.append({**cell, "vpx_files": vpx_files, "popper_files": [_info(f, "popper") for f in files], "note": note,
                       "target": {"ok": target["ok"], "reason": target["reason"]}})
    ids = content_ids([f["path"] for b in blocks for f in b["vpx_files"] + b["popper_files"]])
    for b in blocks:
        for f in b["vpx_files"] + b["popper_files"]:
            f["id"] = ids.get(f["path"], f["path"])
    history = ini_file.history(folder)
    return {"table": folder.name, "stem": m["stem"], "game": m["game"], "known": m["known"], "blocks": blocks,
            "medias_dir": str(_child(folder, "medias") or folder / "medias"), "undo": history[-1].get("what", "") if history else "",
            "vpx_types": [v for v, _ in PAIRS], "popper_types": [{"key": v, "label": p} for v, p in PAIRS] + [{"key": k, "label": k} for k in POPPER_ONLY]}


def sources(folder: Path, popper: Popper, cache: Path = b2s.CACHE) -> dict[str, Path]:
    """Every file the Media Editor offers as a source for this table, by its path as text (and which side it is on)."""
    out: dict[str, Path] = {}
    for block in detail(folder, popper, cache)["blocks"]:
        for f in block["vpx_files"] + block["popper_files"]:
            out[f["path"]] = Path(f["path"])
    return out


def copy_to_popper(folder: Path, popper: Popper, types: list[str]) -> list[str]:
    """Copy the table's ``medias`` files into Popper for the types Popper has none of (a Backglass with only a ``.directb2s`` gives that
    picture).  Named after the table's name in Popper's database; nothing is overwritten.  Recorded for Undo."""
    stem = _stem(folder)
    found = popper.files(stem, folder.name)
    made: list[Path] = []
    reason = ""
    for kind, _, _ in TYPES:
        if kind not in types or popper_pick(found, kind)[1]:
            continue
        files = medias_files(folder, kind)
        if not files and kind == "Backglass":
            pic = b2s.backglass_picture(folder)
            files = [pic] if pic is not None else []
        if not files:
            continue
        info = popper_target(folder, popper, kind)
        if not info["ok"]:
            reason = info["reason"]
            continue
        prefix = f"({kind}) {stem}".casefold()
        for n, source in enumerate(files):
            extra = source.stem[len(prefix):] if source.stem.casefold().startswith(prefix) else ("" if n == 0 else f"({n + 1})")
            dest = info["dir"] / f"{info['game']}{extra}{source.suffix}"
            if dest.exists():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            part = dest.with_name(dest.name + ".part")
            shutil.copyfile(source, part)
            os.replace(part, dest)
            made.append(dest)
    if made:
        ini_file.record(folder, f"Media copied to Popper ({len(made)} file(s))", {}, made=made)
    elif reason:
        raise ValueError(reason)
    return [p.name for p in made]


def place(folder: Path, popper: Popper, source: Path, targets: list[tuple[str, str]], replace: bool = False, add: bool = False) -> list[Path]:
    """Save one file (dropped or browsed) as media of this table in each target ``(side, key)``, e.g. the menu's
    ``[("popper", "Backglass"), ("vpx", "Backglass")]``.  Each target is checked first, so nothing is written when one
    cannot take it (an unlisted table in Popper, a name taken without ``replace``, the wrong kind of file)."""
    if not targets:
        raise ValueError("Nothing to save it as.")
    plans = []
    for side, key in targets:
        plan = plan_copy(folder, popper, source, side, key)
        if not plan["ok"]:
            raise ValueError(plan["error"])
        if plan["old"] is not None and not replace and not add:
            raise ValueError(f"{plan['old'].name} is already in {plan['dest'].parent.name}: choose Add to keep both, or Replace (the old one is kept).")
        plans.append((side, key))
    return [copy_one(folder, popper, source, side, key, replace, add) for side, key in plans]


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "vPinball"
        tables = root / "VPinballX" / "Tables"
        folder = tables / "AFM"
        folder.mkdir(parents=True)
        (folder / "AFM.vpx").write_bytes(b"x")
        media = root / "PinUPSystem" / "POPMedia" / "Visual Pinball X"
        for sub, name in (("BackGlass", "Attack from Mars.mp4"), ("Menu", "Attack from Mars.mp4"), ("Menu", "Attack from Mars(2).mp4"),
                          ("Wheel", "Attack from Mars.png"), ("PlayField", "AFM.mp4"), ("Audio", "Attack from Mars.mp3"),
                          ("Wheel", "Attack from Mars Remake.png")):
            (media / sub).mkdir(parents=True, exist_ok=True)
            (media / sub / name).write_bytes(b"m")
        con = sqlite3.connect(root / "PinUPSystem" / "PUPDatabase.db")
        con.execute("CREATE TABLE Emulators (EMUID INTEGER, EmuName TEXT, DirMedia TEXT)")
        con.execute("CREATE TABLE Games (GameFileName TEXT, GameName TEXT, EMUID INTEGER)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Visual Pinball X 10.9', ?)", (str(media),))
        con.execute("INSERT INTO Games VALUES ('AFM\\AFM.vpx', 'Attack from Mars', 1)")
        con.commit()
        con.close()
        assert find_popper(tables) == root / "PinUPSystem"
        popper = Popper(find_popper(tables))
        (folder / "medias").mkdir()
        (folder / "medias" / "(Backglass) other.png").write_bytes(b"x")
        (folder / "medias" / "(Backglass) AFM.png").write_bytes(b"x")
        got = {i["type"]: i for i in check_table(folder, popper)["items"]}
        assert got["Backglass"]["medias"] == "(Backglass) AFM.png (+1 more)" and not got["Backglass"]["copy"], got
        assert got["ScoreView"]["copy"] and got["Wheel"]["copy"] and got["Playfield"]["copy"] and not got["Audio"]["needed"], got
        assert "Topper" not in got and shown(folder, popper)["ScoreView"]["popper"].startswith("Menu\\"), got
        made = copy(folder, popper, ["ScoreView", "Wheel", "Backglass"])
        assert sorted(made) == ["(ScoreView) AFM(2).mp4", "(ScoreView) AFM.mp4", "(Wheel) AFM.png"], made
        assert shown(folder, popper)["ScoreView"]["medias"] == "(ScoreView) AFM.mp4 (+1 more)", shown(folder, popper)
        ini_file.undo(folder)
        assert not (folder / "medias" / "(Wheel) AFM.png").exists() and (folder / "medias" / "(Backglass) AFM.png").exists()
        (folder / "AFM.ini").write_bytes(b"[Plugin.MediaLoop]\r\nScoreView = none\r\n")
        assert "switched off" in shown(folder, popper)["ScoreView"]["medias"]
        assert not check_table(folder, Popper(None))["items"][0]["copy"]
    _ids_test()
    _matrix_test()
    print("fitter_media self-test passed")


def _ids_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "a.png").write_bytes(b"same bytes"); (d / "b.png").write_bytes(b"same bytes")
        (d / "c.png").write_bytes(b"other byte"); (d / "d.png").write_bytes(b"longer than the rest")
        ids = content_ids([str(d / n) for n in ("a.png", "b.png", "c.png", "d.png", "", "none.png")])
        assert ids[str(d / "a.png")] == ids[str(d / "b.png")] != ids[str(d / "c.png")], ids
        assert ids[str(d / "d.png")] == str(d / "d.png") and str(d / "none.png") not in ids, ids


def _matrix_test() -> None:
    import base64
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "vPinball"
        tables = root / "VPinballX" / "Tables"
        media = root / "PinUPSystem" / "POPMedia" / "Visual Pinball X"
        for name in ("AFM", "Unlisted"):
            (tables / name / "medias").mkdir(parents=True)
            (tables / name / f"{name}.vpx").write_bytes(b"x")
        folder, other = tables / "AFM", tables / "Unlisted"
        for sub, name in (("BackGlass", "Attack from Mars.mp4"), ("Menu", "Attack from Mars.mp4"), ("Wheel", "Attack from Mars.png"),
                          ("DMD", "Attack from Mars.png"), ("System", "Attack from Mars.png"), ("Audio", "Attack from Mars.mp3"),
                          ("PlayField", "Attack from Mars.txt"), ("GameSelect", "other game.png")):
            (media / sub).mkdir(parents=True, exist_ok=True)
            (media / sub / name).write_bytes(b"popper " + name.encode())
        con = sqlite3.connect(root / "PinUPSystem" / "PUPDatabase.db")
        con.execute("CREATE TABLE Emulators (EMUID INTEGER, EmuName TEXT, DirMedia TEXT)")
        con.execute("CREATE TABLE Games (GameFileName TEXT, GameName TEXT, EMUID INTEGER)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Visual Pinball X 10.9', ?)", (str(media),))
        con.execute("INSERT INTO Games VALUES ('AFM\\AFM.vpx', 'Attack from Mars', 1)")
        con.commit()
        con.close()
        popper = Popper(find_popper(tables))
        (folder / "medias" / "(Wheel) AFM.png").write_bytes(b"mine wheel")
        (folder / "medias" / "(Loading) AFM.mp4").write_bytes(b"mine loading")
        (folder / "AFM.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
        m = matrix(folder, popper)
        cells = {c["key"]: c for c in m["cells"]}
        assert m["game"] == "Attack from Mars" and m["known"], m
        assert [c["key"] for c in m["cells"]] == [v for v, _ in PAIRS] + list(POPPER_ONLY) + [SYSTEM], [c["key"] for c in m["cells"]]
        assert cells["Wheel"]["state"] == "both" and cells["Wheel"]["vpx_files"] == ["(Wheel) AFM.png"], cells["Wheel"]
        assert cells["Wheel"]["vpx_id"] and cells["Wheel"]["vpx_id"] != cells["Wheel"]["popper_id"] and not cells["Topper"]["popper_id"], cells["Wheel"]
        assert cells["Wheel"]["vpx_path"].endswith("(Wheel) AFM.png") and cells["Wheel"]["popper_path"].endswith("Attack from Mars.png"), cells["Wheel"]
        assert cells["DMD"]["popper_path"] and not cells["DMD"]["vpx_path"] and not cells["Topper"]["popper_path"], cells["DMD"]
        assert cells["Backglass"]["state"] == "both" and cells["Backglass"]["b2s"] and not cells["Backglass"]["vpx_files"], cells["Backglass"]
        assert cells["ScoreView"]["popper"] == "Menu" and cells["ScoreView"]["popper_folder"] == "Menu" and cells["ScoreView"]["state"] == "one"
        assert cells["Loading"]["state"] == "one" and not cells["Loading"]["popper_files"], cells["Loading"]
        assert cells["Playfield"]["state"] == "none", cells["Playfield"]  # a .txt is no media
        assert cells["Audio"]["state"] == "one" and cells["Topper"]["state"] == "none"
        assert cells["DMD"]["state"] == "both" and cells["GameSelect"]["state"] == "none" and cells["Other1"]["state"] == "none"
        assert cells["System"]["state"] == "both" and cells["DMD"]["vpx"] == ""
        assert [c["key"] for c in matrix(folder, popper, ["Wheel", "DMD"])["cells"]] == ["Wheel", "DMD"]
        rows = grid([other, folder], popper, lambda n, total, name: None)
        assert [r["table"] for r in rows] == ["AFM", "Unlisted"] and not rows[1]["known"] and rows[1]["cells"][3]["state"] == "none", rows
        assert [c["key"] for c in columns()][:3] == ["Playfield", "Backglass", "ScoreView"] and columns()[-1]["key"] == SYSTEM
        (media / "System" / "Attack from Mars.png").unlink()
        assert SYSTEM not in {c["key"] for c in matrix(folder, Popper(find_popper(tables)))["cells"]}  # Popper reads the folders once
        # bulk into Popper: what Popper lacks, named after the game; a Backglass with only a B2S gives its picture
        (folder / "medias" / "(Topper) AFM.png").write_bytes(b"topper")
        (folder / "medias" / "(Topper) AFM(2).png").write_bytes(b"topper2")
        got = copy_to_popper(folder, Popper(find_popper(tables)), ["Topper", "Wheel", "Backglass", "Audio"])
        assert sorted(got) == ["Attack from Mars(2).png", "Attack from Mars.png"], got  # Wheel, Backglass and Audio already have a file there
        assert (media / "Topper" / "Attack from Mars(2).png").read_bytes() == b"topper2"
        assert copy_to_popper(folder, Popper(find_popper(tables)), ["Topper"]) == []  # nothing is overwritten
        ini_file.undo(folder)
        assert not (media / "Topper").exists() or not list((media / "Topper").iterdir())
        try:
            copy_to_popper(other, popper, ["Wheel"])
        except ValueError:
            raise AssertionError("no files, no error expected")
        (other / "medias" / "(Wheel) Unlisted.png").write_bytes(b"w")
        try:
            copy_to_popper(other, popper, ["Wheel"])
            raise AssertionError("an unlisted table was copied into")
        except ValueError as exc:
            assert "does not list" in str(exc)
        (other / "medias" / "(Wheel) Unlisted.png").unlink()
        # a table Popper does not list, and no Popper at all
        assert not popper_target(other, popper, "Wheel")["ok"] and "does not list" in popper_target(other, popper, "Wheel")["reason"]
        assert not popper_target(folder, Popper(None), "Wheel")["ok"]
        assert not popper_target(folder, popper, "..\\..\\evil")["ok"] and not popper_target(folder, popper, "")["ok"]
        t = popper_target(folder, popper, "ScoreView")
        assert t["ok"] and t["dir"] == media / "Menu" and t["game"] == "Attack from Mars", t
        assert popper_target(folder, popper, "DMD")["dir"] == media / "DMD"
        assert [f.name for f in popper_files(folder, popper, "DMD")] == ["Attack from Mars.png"]
        d = detail(folder, popper, Path(td) / "cache")
        blocks = {b["key"]: b for b in d["blocks"]}
        assert d["game"] == "Attack from Mars" and blocks["Wheel"]["vpx_files"][0]["name"] == "(Wheel) AFM.png" and blocks["Wheel"]["vpx_files"][0]["size"] == 10
        assert blocks["Backglass"]["popper_files"][0]["kind"] == "video" and blocks["Wheel"]["target"]["ok"] and not blocks["Wheel"]["note"]
        assert str(media / "Wheel" / "Attack from Mars.png") in sources(folder, popper, Path(td) / "cache")
        assert detail(other, popper, Path(td) / "cache")["blocks"][0]["target"]["ok"] is False
        plan = plan_copy(folder, popper, folder / "medias" / "(Wheel) AFM.png", "popper", "Wheel")
        assert plan["ok"] and plan["old"] == media / "Wheel" / "Attack from Mars.png" and plan["dest"] == plan["old"], plan
        assert plan_copy(folder, popper, media / "Wheel" / "Attack from Mars.png", "popper", "Wheel")["error"] == "That file is already there."
        # place: one file into Popper and medias at once; all checked before anything is written
        drop = Path(td) / "dropped.png"
        drop.write_bytes(b"dropped")
        try:
            place(other, popper, drop, [("vpx", "Wheel"), ("popper", "Wheel")])
            raise AssertionError("an unlisted table took a Popper file")
        except ValueError:
            assert not (other / "medias" / "(Wheel) Unlisted.png").exists()
        got = place(folder, popper, drop, [("popper", "GameHelp"), ("vpx", "GameHelp")])
        assert [p.name for p in got] == ["Attack from Mars.png", "(GameHelp) AFM.png"] and got[1].read_bytes() == b"dropped", got
        ini_file.undo(folder)
        ini_file.undo(folder)
        assert not got[0].exists() and not got[1].exists()
        # copy: 10.9 to Popper (a folder that does not exist yet), Popper to 10.9, and the rules
        made = copy_one(folder, popper, folder / "medias" / "(Loading) AFM.mp4", "popper", "Loading")
        assert made == media / "Loading" / "Attack from Mars.mp4" and made.read_bytes() == b"mine loading"
        got = copy_one(folder, popper, media / "Menu" / "Attack from Mars.mp4", "vpx", "ScoreView")
        assert got == folder / "medias" / "(ScoreView) AFM.mp4", got
        got = copy_one(folder, popper, media / "Menu" / "Attack from Mars.mp4", "vpx", "Topper")  # any type to any type
        assert got.name == "(Topper) AFM.mp4"
        for bad, why in ((("vpx", "ScoreView"), "already in"), (("vpx", "Audio"), "sound only"), (("vpx", "DMD"), "only in Popper"),
                         (("popper", "Audio"), "sound only")):
            try:
                copy_one(folder, popper, media / "Menu" / "Attack from Mars.mp4", *bad)
            except ValueError as exc:
                assert why in str(exc), (bad, exc)
            else:
                raise AssertionError(bad)
        try:
            copy_one(other, popper, folder / "medias" / "(Wheel) AFM.png", "popper", "Wheel")
        except ValueError as exc:
            assert "does not list" in str(exc)
        else:
            raise AssertionError("unlisted table")
        # the B2S backglass, copied out as a picture
        png = bytes([0x89]) + b"PNG\r\n\x1a\n" + b"x" * 30
        (folder / "AFM.directb2s").write_bytes(b'<DirectB2SData><Images><BackglassOnImage Value="' + base64.b64encode(png) + b'"/></Images></DirectB2SData>')
        pic = b2s.backglass_picture(folder, Path(td) / "cache")
        assert pic is not None
        got = copy_one(folder, popper, pic, "vpx", "Backglass")
        assert got.name == "(Backglass) AFM.png" and got.read_bytes() == png, got
        # add: beside the one there, as "<name> (2)", then (3); Undo removes it
        (folder / "medias" / "(Wheel) AFM.png").write_bytes(b"mine wheel")
        extra = Path(td) / "extra.png"
        extra.write_bytes(b"extra")
        a1 = copy_one(folder, popper, extra, "vpx", "Wheel", add=True)
        a2 = copy_one(folder, popper, extra, "popper", "Wheel", add=True)
        a3 = copy_one(folder, popper, extra, "popper", "Wheel", add=True)
        assert a1.name == "(Wheel) AFM (2).png" and a2.name == "Attack from Mars (2).png" and a3.name == "Attack from Mars (3).png", (a1, a2, a3)
        assert {f.name for f in popper_files(folder, Popper(find_popper(tables)), "Wheel")} >= {"Attack from Mars (2).png", "Attack from Mars (3).png"}
        assert plan_copy(folder, popper, extra, "vpx", "Wheel")["extra"].name == "(Wheel) AFM (3).png"
        for _ in range(3):
            ini_file.undo(folder)
        assert not a1.exists() and not a2.exists() and not a3.exists()
        # replace keeps the old file, and Undo puts everything back, on both sides
        (folder / "medias" / "(Wheel) AFM.png").write_bytes(b"mine wheel")
        src = folder / "medias" / "new.png"
        src.write_bytes(b"new wheel")
        copy_one(folder, popper, src, "popper", "Wheel", replace=True)
        assert (media / "Wheel" / "Attack from Mars.png").read_bytes() == b"new wheel"
        ini_file.undo(folder)
        assert (media / "Wheel" / "Attack from Mars.png").read_bytes() == b"popper Attack from Mars.png"
        ini_file.undo(folder)
        assert not (folder / "medias" / "(Backglass) AFM.png").exists()
        for _ in range(3):  # the Topper copy, the ScoreView copy, the copy into Popper
            ini_file.undo(folder)
        assert not (folder / "medias" / "(ScoreView) AFM.mp4").exists() and not (media / "Loading" / "Attack from Mars.mp4").exists()
