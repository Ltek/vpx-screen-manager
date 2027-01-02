#!/usr/bin/env python3
"""VPX Screen Manager: the guide's checks, for one front end at a time.

* **Menu** (selecting and loading a table): for PinUP Popper, each screen its menu shows (Popper's Global Settings and menu
  theme say which): it is missing when the table has no file of its own there, and Popper shows its default media or nothing.
  For VPX 10.9's own table selector: each ``(Type)`` file it shows, missing when the table's ``medias`` folder lacks it.
* **Playing**: the same for either front end, with VPX drawing every monitor (B2S, a PuP pack, the table's own screen or
  MediaLoop): a window nothing draws, or that shows only the plain DMD, is missing.

Each gap carries the fix that is possible: a copy (Popper to 10.9, 10.9 or the B2S backglass to Popper), the Editor or the
Media Editor.  Nothing here writes.  Standard library only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import fitter_loop as loop
import fitter_media as media
import fitter_popper as popper_app
import fitter_screens as screens
import fitter_views as views
import vpx_screen_manager as core

# Popper screen number -> (name, its media folder, the 10.9 type it pairs with).  Not checked: Music (4), Game Info and Help.
MENU = {0: ("Topper", "topper", "Topper"), 1: ("DMD", "dmd", ""), 2: ("Backglass", "backglass", "Backglass"),
        3: ("Playfield", "playfield", "Playfield"), 5: ("FullDMD", "menu", "ScoreView"), 6: ("Wheel", "wheel", "Wheel"),
        7: ("Loading", "loading", "Loading"), 8: ("Other1", "other1", ""), 9: ("Other2", "other2", "")}
VPX_NAMES = {"Playfield": "Playfield preview", "Backglass": "Backglass", "ScoreView": "FullDMD (ScoreView)", "Topper": "Topper",
             "Wheel": "Wheel", "Loading": "Loading"}
WINDOW_NAMES = {"Backglass": "Backglass", "ScoreView": "FullDMD (ScoreView)", "Topper": "Topper"}
KEPT = {0: "Topper", 1: "DMD", 2: "Backglass", 5: "FullDMD"}  # Popper screens that would sit over a VPX window


def _copy(to: str, typ: str, source: str = "") -> dict[str, str]:
    return {"action": "copy", "to": to, "type": typ, "source": source}


def _gap(ident: str, label: str, state: str, text: str, fix: dict[str, str]) -> dict[str, Any]:
    return {"id": ident, "label": label, "state": state, "text": text, "fix": fix}


def popper_menu(cab: views.Cabinet, folder: Path, has_b2s: bool) -> dict[str, Any]:
    """Popper's menu for one table: ``{checked, gaps}``.  A screen showing Popper's default media counts as missing."""
    checked, gaps = 0, []
    for s in cab.screens:
        num = s["num"]
        if num not in MENU:
            continue
        off = num in cab.theme and cab.theme[num][5].casefold() == "off"
        if cab.modes.get(num, 1) in (views.OFF, views.HIDDEN) or off:
            continue
        label, sub, pair = MENU[num]
        checked += 1
        if [f for f in cab.found.get(sub, []) if f.suffix.casefold() in views.PICTURES]:
            continue
        spare = []
        if num != 6 and cab.defaults is not None:
            spare = [f for f in media._files(media._child(cab.defaults, sub)) if f.suffix.casefold() in views.PICTURES]
        lead = "Popper shows its default media" if spare else ("Popper has no wheel image" if num == 6 else "Popper has no file, and no default media")
        mine = media.medias_files(folder, pair) if pair else []
        if pair and (mine or (pair == "Backglass" and has_b2s)):
            have = mine[0].name if mine else "the table's .directb2s backglass picture"
            gaps.append(_gap(f"popper:{label}", label, "default" if spare else "none", f"{lead}. 10.9 has {have}.", _copy("popper", pair)))
        else:
            why = "10.9 has none either." if pair else f"{label} exists only in Popper."
            gaps.append(_gap(f"popper:{label}", label, "default" if spare else "none", f"{lead}. {why}", {"action": "media-editor"}))
    return {"checked": checked, "gaps": gaps}


def vpx_menu(folder: Path, pfiles: dict[str, list[Path]], settings: dict[str, dict[str, str]], has_b2s: bool, popper_ok: bool) -> dict[str, Any]:
    """VPX 10.9's table selector for one table: the ``(Type)`` files it shows, for the windows that are on."""
    types = ["Playfield"] + [w for w in loop.WINDOWS if settings.get(w.casefold(), {}).get(f"{w}Output".casefold()) == "1"] + ["Wheel", "Loading"]
    gaps = []
    for typ in types:
        if media.medias_files(folder, typ):
            continue
        name = VPX_NAMES[typ]
        sub, pop = media.popper_pick(pfiles, typ)
        lead = f"No ({typ}) file in medias"
        if pop:
            gaps.append(_gap(f"vpx:{typ}", name, "none", f"{lead}. Popper has {pop[0].parent.name}\\{pop[0].name}.", _copy("vpx", typ)))
        elif typ == "Backglass" and has_b2s:
            gaps.append(_gap(f"vpx:{typ}", name, "none", f"{lead}. The table's .directb2s has a backglass picture that can be copied out.", _copy("vpx", typ, "b2s")))
        else:
            gaps.append(_gap(f"vpx:{typ}", name, "none", f"{lead}, and " + ("Popper has none either." if popper_ok else "there is nothing to copy from."),
                             {"action": "media-editor"}))
    return {"checked": len(types), "gaps": gaps}


def playing(info: dict[str, Any], settings: dict[str, dict[str, str]], pfiles: dict[str, list[Path]], global_on: bool) -> dict[str, Any]:
    """The running table: a monitor's window that nothing draws, or that shows only the plain DMD, when it is on.

    A window the table brings its own drawing for (B2S, a PuP pack, its own screen), that MediaLoop draws, or that was set to
    play nothing, is fine.  ``info``: ``loop.read`` of the table."""
    checked, gaps = 0, []
    for window, x in info["windows"].items():
        if settings.get(window.casefold(), {}).get(f"{window}Output".casefold()) != "1":
            continue  # a monitor the cabinet does not have
        checked += 1
        if x["mode"] in ("pattern", "list", "none") or x["wins"] or x["left_to_nix"] or x["rivals"]:
            continue
        name = WINDOW_NAMES[window]
        shown = "only the plain DMD is shown" if window == "ScoreView" else "nothing is shown"
        sub, pop = media.popper_pick(pfiles, window)
        ident = f"play:{window}"
        if x["files"]:
            first = x["files"][0]["name"]
            if info["enabled"]:
                gaps.append(_gap(ident, name, "none", f"{name}: {shown}. The table's medias has {first}, but MediaLoop's priority is too low here: the fix puts MediaLoop first.",
                                 {"action": "priority", "window": window}))
            else:
                gaps.append(_gap(ident, name, "none", f"{name}: {shown}. The table's medias has {first}, but MediaLoop is switched off.",
                                 {"action": "medialoop-setup" if not global_on else "editor"}))
        elif pop:
            gaps.append(_gap(ident, name, "none", f"{name}: {shown}. Popper has {pop[0].parent.name}\\{pop[0].name}; copied into medias, MediaLoop plays it.",
                             _copy("vpx", window)))
        else:
            gaps.append(_gap(ident, name, "none", f"{name}: {shown}, and there is no file for it in medias or Popper.", {"action": "media-editor"}))
    return {"checked": checked, "gaps": gaps}


def _kept(db: popper_app.Database | None, stem: str) -> list[str]:
    """The Popper screens kept on while this table runs that would sit over a VPX window."""
    if db is None:
        return []
    try:
        entry = next((e for e in db.entries(stem) if e["new"]), None)
    except Exception:  # noqa: BLE001 - Popper's database is read-only and may be odd
        return []
    return [KEPT[n] for n in (entry["keep"] if entry else []) if n in KEPT]


def check(tables: Path, root: str, pinup: Path | None, marks: dict[str, list[str]], only: str | list[str] = "", progress: Any = None) -> list[dict[str, Any]]:
    """The rows for every table (or ``only`` one), in name order."""
    app_path = screens.global_ini(tables, root)
    app = screens.read_ini(app_path) if app_path else {}
    global_on = app.get(loop.SECTION.casefold(), {}).get("enable") == "1"
    pm = media.Popper(pinup)
    base = views.Cabinet(pinup, "", "") if pinup else None
    db = popper_app.Database(pinup, tables) if pinup else None
    names = [only] if isinstance(only, str) and only else list(only) if not isinstance(only, str) else []
    folders = [p for p in core.table_folders(tables, []) if any(p.glob("*.vpx")) and (not names or p.name in names)]
    out = []
    for n, folder in enumerate(folders, 1):
        if progress is not None:
            progress(n, len(folders), folder.name)
        stem = media._stem(folder)
        inis = screens.table_inis(folder)
        settings = screens.merged(app, screens.read_ini(inis[0]) if inis else {})
        pfiles = pm.files(stem, folder.name)
        has_b2s = media.b2s.file(folder) is not None
        known = bool(pm.games.get(stem.casefold()))
        row: dict[str, Any] = {"table": folder.name, "known": known}
        cab = views.Cabinet(pinup, stem, folder.name, base) if pinup else None
        row["popper_menu"] = popper_menu(cab, folder, has_b2s) if cab is not None and known else {"checked": 0, "gaps": []}
        row["vpx_menu"] = vpx_menu(folder, pfiles, settings, has_b2s, pinup is not None)
        try:
            row["play"] = playing(loop.read(tables, folder, root, pm), settings, pfiles, global_on)
        except (OSError, ValueError):
            row["play"] = {"checked": 0, "gaps": []}
        row["advice"] = _kept(db, stem) if known else []
        try:  # what each monitor shows in the menus and while playing, for the Blank screens grid
            row["views"] = views.views(tables, folder, root, pinup)
        except Exception:  # noqa: BLE001 - a table whose files cannot be read still gets its gaps
            row["views"] = {"popper": False, "screens": []}
        fine = set(marks.get(folder.name, []))
        for part in ("popper_menu", "vpx_menu", "play"):
            for g in row[part]["gaps"]:
                g["fine"] = g["id"] in fine
        out.append(row)
    return sorted(out, key=lambda r: r["table"].casefold())


def self_test() -> None:
    import sqlite3
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "VPX"
        tables, pref = root / "Tables", root / "Settings" / "10.9"
        pref.mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        (pref / "VPinballX.ini").write_text("[Plugin.MediaLoop]\nEnable = 1\n[Backglass]\nBackglassOutput = 1\nPriority.B2S = 20\n[ScoreView]\n"
                                            "ScoreViewOutput = 1\nPriority.Nixie = 30\nPriority.MediaLoop = 35\n[Topper]\nTopperOutput = 0\n", encoding="utf-8")
        pinup = Path(td) / "PinUPSystem"
        emu = pinup / "POPMedia" / "Visual Pinball X"
        screen = "[INFO{}]\nScreenXPos={}\nScreenYPos=0\nScreenWidth=100\nScreenHeight=100\n"
        pinup.mkdir(parents=True, exist_ok=True)
        (pinup / "PinUpPlayer.ini").write_text("".join(screen.format(n, x) for n, x in (("2", 0), ("5", 100), ("6", 200), ("7", 300), ("8", 400))), encoding="utf-8")
        for d in (emu / "BackGlass", emu / "Menu", emu / "Wheel", emu / "Loading", pinup / "POPMedia" / "Default" / "Menu"):
            d.mkdir(parents=True, exist_ok=True)
        (pinup / "POPMedia" / "Default" / "Menu" / "spare.png").write_bytes(b"x")
        con = sqlite3.connect(pinup / "PUPDatabase.db")
        con.execute("CREATE TABLE GlobalSettings (GlobalMediaDir TEXT, display2 INTEGER, display5 INTEGER, display6 INTEGER, display7 INTEGER, display8 INTEGER)")
        con.execute("INSERT INTO GlobalSettings VALUES ('', 1, 1, 1, 1, 0)")  # Other1 is switched off
        con.execute("CREATE TABLE Emulators (EMUID INTEGER, EmuName TEXT, DirMedia TEXT)")
        con.execute("CREATE TABLE Games (GameFileName TEXT, GameName TEXT, EMUID INTEGER)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Visual Pinball X 10.9', ?)", (str(emu),))
        for name in ("Full", "Half", "Empty", "Plain"):
            con.execute("INSERT INTO Games VALUES (?, ?, 1)", (f"{name}\\{name}.vpx", f"{name} Game"))
        con.commit()
        con.close()

        def table(name: str, medias: tuple[str, ...] = (), b2s: bool = False) -> Path:
            f = tables / name
            (f / "medias").mkdir(parents=True)
            (f / f"{name}.vpx").write_bytes(b"x")
            for m in medias:
                (f / "medias" / m).write_bytes(b"x")
            if b2s:
                (f / f"{name}.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
            return f

        # Full: its own file on every Popper screen, and everything 10.9 shows
        table("Full", ("(Backglass) Full.mp4", "(ScoreView) Full.mp4", "(Playfield) Full.mp4", "(Wheel) Full.png", "(Loading) Full.png"))
        for sub in ("BackGlass", "Menu", "Wheel", "Loading"):
            (emu / sub / "Full Game.png").write_bytes(b"x")
        # Half: Popper has only a wheel; 10.9 has a backglass and a wheel
        table("Half", ("(Backglass) Half.mp4", "(Wheel) Half.png"))
        (emu / "Wheel" / "Half Game.png").write_bytes(b"x")
        # Empty: nothing anywhere; Plain: in Popper's database, a B2S backglass and a FullDMD video only in Popper
        table("Empty")
        table("Plain", b2s=True)
        (emu / "Menu" / "Plain Game.mp4").write_bytes(b"x")
        table("Unlisted", ("(Wheel) Unlisted.png",))
        rows = {r["table"]: r for r in check(tables, str(root), pinup, {})}
        assert not rows["Full"]["popper_menu"]["gaps"] and rows["Full"]["popper_menu"]["checked"] == 4, rows["Full"]["popper_menu"]
        assert not rows["Full"]["vpx_menu"]["gaps"] and not rows["Full"]["play"]["gaps"], rows["Full"]
        assert "screens" in rows["Full"]["views"], rows["Full"]["views"]
        half = {g["id"]: g for g in rows["Half"]["popper_menu"]["gaps"]}
        assert set(half) == {"popper:Backglass", "popper:FullDMD", "popper:Loading"}, half  # Wheel is there; Other1 is switched off
        assert half["popper:Backglass"]["fix"] == _copy("popper", "Backglass") and half["popper:Backglass"]["state"] == "none", half
        assert half["popper:FullDMD"]["state"] == "default" and half["popper:FullDMD"]["fix"] == {"action": "media-editor"}, half["popper:FullDMD"]
        assert "default media" in half["popper:FullDMD"]["text"] and "10.9 has none either" in half["popper:FullDMD"]["text"], half
        vhalf = {g["id"]: g for g in rows["Half"]["vpx_menu"]["gaps"]}
        assert set(vhalf) == {"vpx:Playfield", "vpx:ScoreView", "vpx:Loading"} and vhalf["vpx:ScoreView"]["fix"] == {"action": "media-editor"}, vhalf
        plain = {g["id"]: g for g in rows["Plain"]["vpx_menu"]["gaps"]}
        assert plain["vpx:ScoreView"]["fix"] == _copy("vpx", "ScoreView") and "Menu\\Plain Game.mp4" in plain["vpx:ScoreView"]["text"], plain
        assert plain["vpx:Backglass"]["fix"] == _copy("vpx", "Backglass", "b2s"), plain
        assert "Topper" not in {g["label"] for g in rows["Plain"]["vpx_menu"]["gaps"]}, plain  # no topper monitor
        assert rows["Unlisted"]["popper_menu"]["checked"] == 0 and not rows["Unlisted"]["known"], rows["Unlisted"]
        # playing: Half's backglass has its file but MediaLoop loses to the B2S-less default? here nothing rivals it, so MediaLoop draws it
        assert [g["id"] for g in rows["Half"]["play"]["gaps"]] == ["play:ScoreView"], rows["Half"]["play"]  # Backglass is drawn by MediaLoop
        assert rows["Half"]["play"]["gaps"][0]["fix"] == {"action": "media-editor"}, rows["Half"]["play"]
        empty = {g["id"]: g for g in rows["Empty"]["play"]["gaps"]}
        assert set(empty) == {"play:Backglass", "play:ScoreView"} and empty["play:Backglass"]["fix"] == {"action": "media-editor"}, empty
        assert rows["Plain"]["play"]["gaps"] == [g for g in rows["Plain"]["play"]["gaps"] if g["id"] == "play:ScoreView"], rows["Plain"]["play"]
        assert rows["Plain"]["play"]["gaps"][0]["fix"] == _copy("vpx", "ScoreView"), rows["Plain"]["play"]  # Popper has a FullDMD video: copy it into medias
        # ignored gaps are marked, and one table can be checked alone
        marked = check(tables, str(root), pinup, {"Empty": ["play:Backglass"]}, only="Empty")
        assert len(marked) == 1 and [g["fine"] for g in marked[0]["play"]["gaps"]] == [True, False], marked[0]["play"]
        # no Popper at all: the 10.9 menu still works, the Popper menu has nothing to say
        nop = {r["table"]: r for r in check(tables, str(root), None, {})}
        assert nop["Half"]["popper_menu"]["gaps"] == [] and {g["id"] for g in nop["Half"]["vpx_menu"]["gaps"]} == {"vpx:Playfield", "vpx:ScoreView", "vpx:Loading"}, nop["Half"]
        assert nop["Half"]["vpx_menu"]["gaps"][0]["text"].endswith("there is nothing to copy from."), nop["Half"]["vpx_menu"]["gaps"][0]
    print("fitter_guide self-test passed")


if __name__ == "__main__":
    self_test()
