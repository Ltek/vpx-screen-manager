#!/usr/bin/env python3
"""VPX Screen Manager: what each monitor shows for one table in Popper's menu, in VPX's table selector and during play.

Everything is read from the cabinet's own files; nothing is written.  Standard library only.

VPX's table selector (10.9) shows the table's ``medias`` files on the backglass, DMD screen and topper, and leaves a
window without one empty.  Popper shows its own file for the table, else one from its default media folder.  Its
menu theme (``PUPVideos\\PinUpMenu\\screens.pup``) can switch a screen off or place it on another one.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

import fitter_health as health
import fitter_media as media
import fitter_popper as popper
import fitter_screens as screens
import vpx_screen_manager as core

# Popper screen number -> its media folder.  Not listed: audio (4), loading (7), info and help (10, 11).
FOLDERS = {0: "topper", 1: "dmd", 2: "backglass", 3: "playfield", 5: "menu", 6: "", 8: "other1", 9: "other2"}
OFF, HIDDEN = 0, 3  # Popper's Global Settings > Displays: not used, and only shown when called
PICTURES = media.IMAGES | media.VIDEOS


def _settings(pinup: Path) -> tuple[dict[int, int], str]:
    """``({screen number: mode}, default media folder)`` from Popper's global settings."""
    db = media._child(pinup, "PUPDatabase.db")
    if db is None:
        return {}, ""
    try:
        con = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
        con.row_factory = sqlite3.Row
        try:
            row = con.execute("SELECT * FROM GlobalSettings").fetchone()
        finally:
            con.close()
    except (sqlite3.Error, OSError, ValueError):
        return {}, ""
    values = {k.casefold(): row[k] for k in row.keys()} if row else {}
    modes = {}
    for num in range(13):
        value = str(values.get(f"display{num}", "")).strip()
        if value.isdigit():
            modes[num] = int(value)
    return modes, str(values.get("globalmediadir") or "")


def _defaults(pinup: Path, given: str) -> Path | None:
    """The default media folder: the one Popper names, else ``POPMedia\\Default`` beside it."""
    if given and Path(given).is_dir():
        return Path(given)
    pop = media._child(pinup, "POPMedia")
    return media._child(pop, "Default") if pop else None


ROLE = {"Backglass": "Backglass", "ScoreView": "FullDMD", "Topper": "Topper"}  # the page's short names


def _item(role: str, text: str, tag: str = "", title: str = "", file: str = "", label: str = "", path: str = "") -> dict[str, str]:
    """``role``: what it is (the page leaves it out under a column of that name); ``label``: a small heading such as
    Wheel; ``file``: a second line naming the file; ``title``: shown on hover; ``path``: the file itself, for a picture."""
    return {"role": role, "text": text, "tag": tag, "title": title, "file": file, "label": label, "path": path}


def _file(role: str, files: list[Path], tag: str = "") -> dict[str, str]:
    return _item(role, media._more([f.name for f in files]), tag, path=str(files[0]) if files else "")


def _wheel(files: list[Path], missing: str) -> dict[str, str]:
    return (_item("", files[0].name, label="Wheel", path=str(files[0])) if files else _item("", "no image", title=missing, label="Wheel"))


class Cabinet:
    def __init__(self, pinup: Path | None, stem: str, folder_name: str, base: "Cabinet | None" = None) -> None:
        """``base``: another Cabinet of the same Popper, so its settings are read once for many tables."""
        if base is not None:
            self.screens, self.modes, self.defaults, self.theme, self.popper_media = (
                base.screens, base.modes, base.defaults, base.theme, base.popper_media)
        else:
            self.screens = popper.screens(pinup)
            self.modes, given = _settings(pinup) if pinup else ({}, "")
            self.defaults = _defaults(pinup, given) if pinup else None
            videos = media._child(pinup, "PUPVideos") if pinup else None
            theme = media._child(videos, "PinUpMenu") if videos else None
            self.theme = core.pup_screen_rows(theme) if theme else {}
            self.popper_media = media.Popper(pinup) if pinup else None
        self.found = self.popper_media.files(stem, folder_name) if self.popper_media is not None else {}

    def popper_item(self, screen: dict[str, Any]) -> dict[str, str]:
        num, name = screen["num"], screen["name"]
        if num == 6:
            return _wheel([f for f in self.found.get("wheel", []) if f.suffix.casefold() in PICTURES],
                          "Popper has no wheel image for this table")
        sub = FOLDERS[num]
        own = [f for f in self.found.get(sub, []) if f.suffix.casefold() in PICTURES]
        if own:
            return _file(name, own)
        folder = media._child(self.defaults, sub) if self.defaults else None
        spare = [f for f in media._files(folder) if f.suffix.casefold() in PICTURES]
        if spare:
            return _file(name, spare, "default")
        return _item(name, "", "blank", "Popper has no file for this table and no default")

    def popper_on(self, rect: tuple[int, int, int, int], numbers: list[int] | None = None) -> list[dict[str, str]]:
        """The Popper screens on a monitor: those its menu uses, or (``numbers``) those kept on during play."""
        x, y, w, h = rect
        places = {s["num"]: s for s in self.screens}
        out = []
        for s in self.screens:
            at = s
            if numbers is None:  # in the menu, the theme may have placed this screen on another one
                at = places.get(core._pup_root(self.theme, s["num"]), s)
            if s["num"] not in FOLDERS or not (x <= at["x"] + at["w"] / 2 < x + w and y <= at["y"] + at["h"] / 2 < y + h):
                continue
            mode = self.modes.get(s["num"], 1)
            off = s["num"] in self.theme and self.theme[s["num"]][5].casefold() == "off"
            if (s["num"] in numbers) if numbers is not None else mode not in (OFF, HIDDEN) and not off:
                out.append(self.popper_item(s))
        return out


def vpx_menu(folder: Path, windows: list[str]) -> list[dict[str, str]]:
    """VPX's own table selector on one monitor, given the windows that are on it."""
    out = []
    for window in windows:
        files = media.medias_files(folder, window)
        out.append(_file(ROLE[window], files) if files else _item(ROLE[window], "", "blank", "No file in medias"))
    return out


def vpx_playfield(folder: Path) -> list[dict[str, str]]:
    """VPX's table selector on the playfield: a preview of the table (when it has one) and the wheel."""
    preview = media.medias_files(folder, "Playfield")
    return ([_file("Playfield", preview)] if preview else []) + [
        _wheel(media.medias_files(folder, "Wheel"), "No (Wheel) file in medias")]


def sources(folder: Path, popper_media: media.Popper) -> dict[str, dict[str, str]]:
    """``{window: {plugin: the file or pack it draws from}}`` for one table."""
    shown, listed = media.shown(folder, popper_media), core.window_media(folder, deep=False)
    b2s = next(iter(sorted(folder.glob("*.directb2s"))), None)
    out = {}
    for window in screens.WINDOWS:
        pack = next((t.removeprefix("PuP pack ") for t in listed.get(window, []) if t.startswith("PuP pack ")), "")
        out[window] = {"PuP pack": pack, "B2S backglass": b2s.name if b2s else "",
                       "MediaLoop": shown.get(window, {}).get("medias", ""),
                       ".nix layout": next((f.name for f in sorted(folder.glob("*.nix"))), "")}
    return out


def playing(drawn: dict[str, dict[str, str]], windows: list[str], files: dict[str, dict[str, str]],
            modes: dict[str, str]) -> list[dict[str, str]]:
    """The running table on one monitor: what draws each window on it, with the plugin priorities (``priority``, shown
    when asked for); on hover, how the window sits."""
    out = []
    for window in windows:
        winner = (drawn.get(window) or {}).get("winner", "")
        who = re.sub(r" \(\d+\)", "", winner)
        who = who.removeprefix("the ")
        file = files.get(window, {}).get(who, "")
        others = (drawn.get(window) or {}).get("others", "")
        title = modes.get(window, "").capitalize()
        number = re.search(r"\((\d+)\)", winner)
        priority = f"Priority {number[1]}" + (f", over {others.replace('the ', '')}" if others else "") if number else ""
        start = len(out)
        who = who[:1].upper() + who[1:]
        if window == "ScoreView":
            out.append(_item(ROLE[window], f"{who} + live DMD" if who else "Live DMD", title=title, file=file))
        else:
            out.append(_item(ROLE[window], who, title=title, file=file) if who
                       else _item(ROLE[window], "", "blank", "Nothing to draw"))
        out[start]["priority"] = priority
    return out


def views(tables: Path, folder: Path, root: str, pinup: Path | None) -> dict[str, Any]:
    """``{popper: bool, screens: [{id, playfield, roles, popper: [...], vpx: [...], play: [...]}]}``, one entry per
    monitor.  ``roles``: what the screen defaults put there.  An item is ``{role, text, tag, title}``; ``tag`` is "",
    "blank" or "default"."""
    state = screens.state(tables, folder, root)
    stem = screens.table_inis(folder)[0].stem
    cab = Cabinet(pinup, stem, folder.name)
    drawn = health.drawn(tables, folder, root)
    files = sources(folder, media.Popper(pinup))
    entry = next((e for e in popper.Database(pinup, tables).entries(stem) if e["new"]), None) if pinup else None
    kept = entry["keep"] if entry else []
    out = []
    for s in state["screens"]:
        m = re.search(r"\[(-?\d+), (-?\d+)\]$", s["id"])
        rect = (int(m[1]), int(m[2]), s["width"], s["height"]) if m and s["width"] and s["height"] else None
        here = lambda wanted: [w for w in screens.WINDOWS if wanted.get(w) == s["id"]]
        if s["playfield"]:
            roles = ["Playfield"]
            vpx = vpx_playfield(folder)
            play = [_item("Playfield", "Table")]
            play += [_item(ROLE[w], "Drawn on the playfield") for w in state["embedded"] if w not in state["now"]]
        else:
            roles = [ROLE[w] for w in here(state["normal"])]
            vpx = vpx_menu(folder, here(state["normal"]))  # the table selector uses your screen defaults
            play = playing(drawn, here(state["now"]), files, state["modes"])
        if rect:
            play += [{**i, "label": "Popper, kept on"} for i in cab.popper_on(rect, kept)]
        out.append({"id": s["id"], "playfield": s["playfield"], "roles": roles, "popper": cab.popper_on(rect) if rect else [],
                    "vpx": vpx, "play": play})
    return {"popper": bool(cab.screens), "screens": out}


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        pinup, table = root / "PinUPSystem", root / "Tables" / "T"
        emu = pinup / "POPMedia" / "Visual Pinball X"
        for d in (emu / "BackGlass", pinup / "POPMedia" / "Default" / "Menu", table / "medias"):
            d.mkdir(parents=True)
        (emu / "BackGlass" / "T.mp4").write_bytes(b"x")
        (pinup / "POPMedia" / "Default" / "Menu" / "spare.png").write_bytes(b"x")
        (table / "medias" / "(Backglass) T.png").write_bytes(b"x")
        screen = "[INFO{}]\nScreenXPos={}\nScreenYPos=0\nScreenWidth=100\nScreenHeight=100\n"
        (pinup / "PinUpPlayer.ini").write_text("".join(screen.format(n, x) for n, x in
                                                       (("", 0), ("2", 100), ("5", 200), ("10", 200))), encoding="utf-8")
        con = sqlite3.connect(pinup / "PUPDatabase.db")
        con.execute("CREATE TABLE GlobalSettings (GlobalMediaDir TEXT, display0 INTEGER, display2 INTEGER, display5 INTEGER)")
        con.execute("INSERT INTO GlobalSettings VALUES ('C:\\\\not\\\\here', 0, 1, 2)")
        con.execute("CREATE TABLE Emulators (EMUID INTEGER, EmuName TEXT, DirMedia TEXT)")
        con.execute("CREATE TABLE Games (EMUID INTEGER, GameName TEXT, GameFileName TEXT)")
        con.commit()
        con.close()
        cab = Cabinet(pinup, "T", "T")
        assert cab.popper_on((0, 0, 100, 100)) == []  # the topper is switched off
        assert [i["text"] for i in cab.popper_on((100, 0, 100, 100))] == ["T.mp4"]
        assert [(i["text"], i["tag"]) for i in cab.popper_on((200, 0, 100, 100))] == [("spare.png", "default")]
        assert cab.popper_on((0, 0, 100, 100), [0])[0]["tag"] == "blank"
        assert [(i["text"], i["tag"]) for i in vpx_menu(table, ["Backglass", "Topper"])] == [
            ("(Backglass) T.png", ""), ("", "blank")]
        assert [i["text"] for i in vpx_playfield(table)] == ["no image"]
        assert [(i["text"], i["tag"]) for i in playing({"Backglass": {"winner": "the B2S backglass (50)"}},
                                                       ["Backglass", "ScoreView", "Topper"], {}, {})] == [
            ("B2S backglass", ""), ("Live DMD", ""), ("", "blank")]
        assert playing({"Backglass": {"winner": "the PuP pack (45)", "others": "the B2S backglass (20)"}},
                       ["Backglass"], {}, {})[0]["priority"] == "Priority 45, over B2S backglass (20)"
        theme = pinup / "PUPVideos" / "PinUpMenu"
        theme.mkdir(parents=True)
        (theme / "screens.pup").write_text('ScreenNum,ScreenDes,PlayList,PlayFile,Loopit,Active,Priority,CustomPos\n'
                                           '2,Backglass,,,,off,1,\n5,Menu,,,,show,1,"2,0,0,50,50"\n', encoding="utf-8")
        cab = Cabinet(pinup, "T", "T")
        assert [i["role"] for i in cab.popper_on((100, 0, 100, 100))] == ["FullDMD"]  # Backglass off, FullDMD moved onto it
        assert cab.popper_on((200, 0, 100, 100)) == []
    print("fitter_views self-test passed")
