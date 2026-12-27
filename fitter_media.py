#!/usr/bin/env python3
"""VPX Screen Manager: a table's ``medias`` files, PinUP Popper's media for it, and copying what is missing.

VPX 10.9 reads ``<table>\\medias\\(Type) <name>.ext`` and prefers the table's own name; MediaLoop plays the
``(Backglass)``, ``(ScoreView)`` and ``(Topper)`` ones, unless the table's ``.ini`` names other files.  Popper keeps
``POPMedia\\<emulator>\\<screen>\\<game>.ext``.  Popper's files and database are only read.  Standard library only.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
from pathlib import Path
from typing import Any

import fitter_ini as ini_file

IMAGES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".apng"}
VIDEOS = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".mpg", ".mpeg", ".m4v", ".f4v", ".wmv", ".flv"}
AUDIO = {".mp3", ".ogg", ".wav", ".wma", ".flac", ".m4a"}
# (medias type, Popper folders in order of preference, needed)
TYPES = (("Playfield", ("playfield",), True), ("Backglass", ("backglass",), True),
         ("ScoreView", ("scoreview", "fulldmd", "menu", "dmd"), True), ("Wheel", ("wheel",), True),
         ("Topper", ("topper",), False), ("Audio", ("audio",), False), ("AudioLaunch", ("audiolaunch",), False),
         ("Loading", ("loading",), False), ("GameInfo", ("gameinfo",), False), ("GameHelp", ("gamehelp",), False))
PLUGIN_KEYS = ("Backglass", "ScoreView", "Topper")


def _extensions(kind: str) -> set[str]:
    return AUDIO if kind.startswith("Audio") else IMAGES | VIDEOS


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
    print("fitter_media self-test passed")
