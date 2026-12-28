#!/usr/bin/env python3
"""VPX Screen Manager: PinUP Popper's screens, what stays on during play, and how Popper starts VPX.

``PinUpPlayer.ini`` and ``PUPDatabase.db`` are only read.  Standard library only.
"""

from __future__ import annotations

import configparser
import re
import sqlite3
from pathlib import Path
from typing import Any

NAMES = {0: "Topper", 1: "DMD", 2: "Backglass", 3: "Playfield", 4: "Music", 5: "FullDMD", 6: "Game Select", 7: "Loading",
         8: "Other1", 9: "Other2", 10: "Game Info", 11: "Game Help"}


def _child(parent: Path, name: str) -> Path | None:
    try:
        return next((p for p in parent.iterdir() if p.name.casefold() == name.casefold()), None)
    except OSError:
        return None


def _norm(path: str) -> str:
    return str(path or "").strip().strip('"').replace("\\", "/").rstrip("/").casefold()


def screens(pinup: Path | None) -> list[dict[str, Any]]:
    """Popper's screens: ``[{num, name, x, y, w, h}]`` in desktop pixels."""
    ini = _child(pinup, "PinUpPlayer.ini") if pinup else None
    if ini is None:
        return []
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    try:
        cp.read_string(ini.read_text(encoding="utf-8-sig", errors="replace"))
    except (OSError, configparser.Error):
        return []
    out = []
    for section in cp.sections():
        m = re.fullmatch(r"INFO(\d*)", section, re.I)
        if not m:
            continue
        try:
            x, y, w, h = (int(float(cp[section][k])) for k in ("ScreenXPos", "ScreenYPos", "ScreenWidth", "ScreenHeight"))
        except (KeyError, ValueError):
            continue
        num = int(m.group(1) or 0)
        if w > 0 and h > 0:
            out.append({"num": num, "name": NAMES.get(num, f"Screen {num}"), "x": x, "y": y, "w": w, "h": h})
    return sorted(out, key=lambda s: s["num"])


def _rows(pinup: Path | None) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    db = _child(pinup, "PUPDatabase.db") if pinup else None
    if db is None:
        return [], []
    try:
        con = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
        con.row_factory = sqlite3.Row
        try:
            emus = [dict(r) for r in con.execute("SELECT * FROM Emulators")]
            games = [dict(r) for r in con.execute("SELECT * FROM Games")]
        finally:
            con.close()
    except (sqlite3.Error, OSError, ValueError):
        return [], []
    return emus, games


def settings_of(script: str) -> str:
    """The settings folder or file a launch script gives VPX (``-PrefPath`` / ``-Ini``); "" for VPX's own default."""
    live = "\n".join(x for x in (script or "").splitlines() if not x.strip().lower().startswith(("rem ", "@ ", "::")))
    m = re.search(r'-(?:PrefPath|Ini)\s+(?:"([^"]+)"|(\S+))', live, re.I)
    return (m.group(1) or m.group(2)) if m else ""


class Database:
    def __init__(self, pinup: Path | None, tables: Path) -> None:
        self.emus, self.games = _rows(pinup)
        self.tables = _norm(str(tables))

    def is_new(self, emu: dict[str, Any]) -> bool:
        """An emulator that runs VPX 10.9 (or these tables)."""
        folder = _norm(emu.get("DirGames", ""))
        return bool(settings_of(emu.get("LaunchScript", ""))) or "10.9" in str(emu.get("EmuName", "")) or (
            bool(folder) and (folder == self.tables or folder.startswith(self.tables + "/")))

    def entries(self, stem: str) -> list[dict[str, Any]]:
        """``[{emulator, new, keep, own, emu}]``: how Popper lists the table ``stem``.  ``keep``: the screens it leaves
        on while the table runs (the game's own list wins over the emulator's)."""
        by_id = {e.get("EMUID"): e for e in self.emus}
        out = []
        for g in self.games:
            name = re.split(r"[\\/]+", str(g.get("GameFileName") or ""))[-1]
            emu = by_id.get(g.get("EMUID"))
            if emu is None or name.casefold() != f"{stem}.vpx".casefold():
                continue
            own = str(g.get("GKeepDisplays") or "").strip()
            keep = [int(n) for n in re.findall(r"\d+", own or str(emu.get("KeepDisplays") or ""))]
            out.append({"emulator": str(emu.get("EmuName") or ""), "new": self.is_new(emu), "keep": keep, "own": bool(own), "emu": emu})
        return sorted(out, key=lambda e: not e["new"])

    def default_keep(self) -> list[int]:
        emu = next((e for e in self.emus if self.is_new(e)), None)
        return [int(n) for n in re.findall(r"\d+", str((emu or {}).get("KeepDisplays") or ""))]


def wrong_settings(emu: dict[str, Any], app_ini: Path, appdata: str) -> str:
    """Why this emulator's tables do not read the settings the app edits; "" when they do."""
    given = settings_of(emu.get("LaunchScript", ""))
    mine = _norm(str(app_ini.parent))
    if not given:
        default = _norm(f"{appdata}/VPinballX/10.9")
        return "" if mine == default else (f"Popper's emulator \"{emu.get('EmuName')}\" starts VPX without -PrefPath, so VPX reads "
                                           f"the settings in %APPDATA%, not {app_ini.parent}.")
    want = _norm(given)
    if want.endswith(".ini"):
        want = want.rsplit("/", 1)[0]
    return "" if want == mine else (f"Popper's emulator \"{emu.get('EmuName')}\" starts VPX with the settings in {given}, not "
                                    f"{app_ini.parent}: what you change here has no effect on tables started from Popper.")


def overlaps(screen: dict[str, Any], rect: tuple[int, int, int, int]) -> bool:
    x, y, w, h = rect
    return w > 0 and h > 0 and screen["x"] < x + w and x < screen["x"] + screen["w"] and screen["y"] < y + h and y < screen["y"] + screen["h"]


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        pinup = Path(td) / "PinUPSystem"
        pinup.mkdir()
        (pinup / "PinUpPlayer.ini").write_text("[INFO]\nScreenXPos=4480\nScreenYPos=0\nScreenWidth=1280\nScreenHeight=256\n"
                                               "[INFO5]\nScreenXPos=4480\nScreenYPos=0\nScreenWidth=1280\nScreenHeight=720\n", encoding="utf-8")
        assert [(s["num"], s["name"]) for s in screens(pinup)] == [(0, "Topper"), (5, "FullDMD")]
        con = sqlite3.connect(pinup / "PUPDatabase.db")
        con.execute("CREATE TABLE Emulators (EMUID INTEGER, EmuName TEXT, DirGames TEXT, KeepDisplays TEXT, LaunchScript TEXT)")
        con.execute("CREATE TABLE Games (EMUID INTEGER, GameFileName TEXT, GKeepDisplays TEXT)")
        con.execute("INSERT INTO Emulators VALUES (1,'Visual Pinball X','C:\\v\\Old','5','START vpinballx.exe -play x')")
        con.execute("INSERT INTO Emulators VALUES (2,'Visual Pinball X 10.9','C:\\v\\Tables','','rem -PrefPath \"C:\\no\"\nSTART x -PrefPath \"C:\\v\\Settings\\10.9\" -play y')")
        con.execute("INSERT INTO Games VALUES (1,'T.vpx','')")
        con.execute("INSERT INTO Games VALUES (2,'T\\T.vpx','2,5')")
        con.commit()
        con.close()
        db = Database(pinup, Path("C:/v/Tables"))
        e = db.entries("t")
        assert [(x["new"], x["keep"], x["own"]) for x in e] == [(True, [2, 5], True), (False, [5], False)], e
        assert db.default_keep() == []
        assert not wrong_settings(e[0]["emu"], Path("C:/v/Settings/10.9/VPinballX.ini"), "C:/a")
        assert "no effect" in wrong_settings(e[0]["emu"], Path("C:/other/VPinballX.ini"), "C:/a")
        assert overlaps(screens(pinup)[1], (4480, 0, 1280, 720)) and not overlaps(screens(pinup)[1], (2560, 0, 1920, 1080))
    print("fitter_popper self-test passed")
