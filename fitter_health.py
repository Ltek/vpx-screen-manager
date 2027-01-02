#!/usr/bin/env python3
"""VPX Screen Manager: one list of what would make a table's screens show the wrong thing, and the fixes.

Every fix changes only the table's own ``.ini`` and is recorded, so it can be undone.  Standard library only.
"""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import fitter_b2s as b2s_art
import fitter_ini as ini_file
import fitter_media as media_files
import fitter_medialoop as ml
import fitter_popper as popper
import fitter_screens as screens
import vpx109_nix as nix
import vpx109_pupdmd as pupdmd
import vpx109_tableini as tableini
import vpx_screen_manager as core

KINDS = {"popper": "PinUP Popper", "legacy": "10.8 window settings", "embedded": "Drawn inside the playfield", "screen": "FullDMD on the wrong screen", "window": "DMD window too small", "priority": "Wrong plugin draws a screen",
         "tie": "Two plugins tied", "media": "PuP screen with nothing to show",
         "nix": ".nix layout", "art": "Backglass art with an empty DMD"}
# VPX's own order when no settings file names one
DEFAULTS = {"pup": 45, "nixie": 30, "b2s": 20, "medialoop": 0}
NAMES = {"pup": "PUP", "nixie": "Nixie", "b2s": "B2S", "medialoop": "MediaLoop"}
SHOWN = {"pup": "the PuP pack", "nixie": "the .nix layout", "b2s": "the B2S backglass", "medialoop": "MediaLoop"}
WINDOW_SHOWN = {"Backglass": "backglass", "ScoreView": "DMD screen", "Topper": "topper"}


def _content(folder: Path, window: str, media: dict[str, list[str]], medialoop_on: bool) -> list[str]:
    """The plugins that have something of this table's own to draw on the window."""
    out = []
    for text in media.get(window, []):
        key = ("pup" if text.startswith("PuP pack") else "b2s" if text.startswith("B2S")
               else "medialoop" if text.startswith("MediaLoop") and medialoop_on else "nixie" if text.startswith(".nix") else "")
        if key and key not in out:
            out.append(key)
    return out


def _rank(settings: dict[str, dict[str, str]], window: str, key: str) -> int:
    try:
        return int(float(settings.get(window.casefold(), {}).get("priority." + key, "")))
    except ValueError:
        return DEFAULTS[key]


def _nothing_to_show(folder: Path) -> list[tuple[str, int, str]]:
    """``[(pack name, screen number, what is missing)]`` for a PuP screen that is switched on and has nothing to show:
    the playlist folder it starts with holds no video or picture at all.  One missing file beside others is not listed,
    nor is the DMD screen (1) of a pack whose FullDMD screen (5) draws the DMD monitor."""
    out = []
    for pack in sorted((folder / "pupvideos").glob("*")):
        rows = pupdmd.screen_rows(pack) if pack.is_dir() else {}
        on = {n for n, r in rows.items() if r[5].casefold() not in core.PUP_IDLE}
        for n in (5, 1, 2):
            if n not in on or (n == 1 and 5 in on):
                continue
            found = pupdmd.background_check(pack, rows, n, None)
            if found["ok"]:
                continue
            # the screen's own folder, and those of screens the pack places on top of it (Avatar, PunkPark: the picture
            # comes from screens stacked on the backglass screen)
            stacked = [n] + [m for m in on if m != n and core._pup_root(rows, m) == n]
            if any(p.suffix.casefold() in media_files.IMAGES | media_files.VIDEOS
                   for m in stacked if rows[m][2] for p in media_files._files(media_files._child(pack, rows[m][2]))):
                continue
            out.append((pack.name, n, found["missing"]))
    return out


DRAWS = {"pup": "the PuP pack", "nixie": "the .nix layout", "b2s": "the B2S backglass", "medialoop": "MediaLoop"}


def drawn(tables: Path, folder: Path, root: str = "") -> dict[str, dict[str, str]]:
    """``{window: {winner, others}}``: which plugin is expected to draw each window of this table, from the files it
    has and the priorities in force."""
    app_path = screens.global_ini(tables, root)
    inis = screens.table_inis(folder)
    if app_path is None or not inis:
        return {}
    settings = screens.merged(screens.read_ini(app_path), screens.read_ini(inis[0]))
    media = core.window_media(folder)
    on = settings.get("plugin.medialoop", {}).get("enable") == "1"
    out = {}
    for window in screens.WINDOWS:
        have = sorted(_content(folder, window, media, on), key=lambda k: -_rank(settings, window, k))
        if not have:
            out[window] = {"winner": "", "others": ""}
            continue
        top = _rank(settings, window, have[0])
        first = [k for k in have if _rank(settings, window, k) == top]
        out[window] = {"winner": " or ".join(f"{DRAWS[k]} ({top})" for k in first),
                       "others": ", ".join(f"{DRAWS[k]} ({_rank(settings, window, k)})" for k in have[len(first):])}
    return out


def check_popper(tables: Path, folders: list[Path], root: str, pinup: Path | None) -> list[dict[str, Any]]:
    """Popper starting VPX with other settings, and Popper screens kept on over a window of VPX."""
    app_path = screens.global_ini(tables, root)
    if app_path is None or pinup is None:
        return []
    db = popper.Database(pinup, tables)
    shown = popper.screens(pinup)
    out, said = [], set()
    for folder in folders:
        inis = screens.table_inis(folder)
        entry = next((e for e in db.entries(inis[0].stem) if e["new"]), None) if inis else None
        if entry is None:
            continue
        why = popper.wrong_settings(entry["emu"], app_path, os.environ.get("APPDATA", ""))
        if why and why not in said:
            said.add(why)
            out.append({"table": folder.name, "kind": "popper", "text": why, "fix": "", "windows": []})
        if not entry["keep"]:
            continue
        rects = screens.window_rects(tables, folder, root)
        for window, rect in rects.items():
            over = [s["name"] for s in shown if s["num"] in entry["keep"] and popper.overlaps(s, rect)]
            if over:
                out.append({"table": folder.name, "kind": "popper", "fix": "", "windows": [window],
                            "text": f"Popper keeps its {', '.join(over)} screen on during play, which can cover the {WINDOW_SHOWN[window]}."})
    return out


def check_table(tables: Path, folder: Path, root: str = "") -> list[dict[str, Any]]:
    """``[{table, kind, text, fix}]``; ``fix`` is what ``fix()`` takes, "" when there is nothing to press."""
    out: list[dict[str, Any]] = []
    inis = screens.table_inis(folder)
    if not inis:
        return out

    def add(kind: str, text: str, fix: str = "", windows: tuple[str, ...] = ("ScoreView",)) -> None:
        out.append({"table": folder.name, "kind": kind, "text": text, "fix": fix, "windows": list(windows)})

    for ini in inis:
        keys = tableini.legacy_window_keys(ini.read_bytes().decode("utf-8", errors="surrogateescape")) if ini.is_file() else []
        if keys:
            named = tuple(w for w in screens.WINDOWS if any(k.casefold().startswith(f"[{w}]".casefold()) for k in keys))
            add("legacy", f"{ini.name} names a screen the 10.8 way, so VPX opens that window on the playfield.", "legacy", named)
            break
    moved = screens.own_embedded(tables, folder, root)
    if moved:
        add("embedded", f"Its .ini draws {' and '.join(screens.LABELS[w] for w in moved)} inside the playfield, not on your screens.",
            "embedded", tuple(moved))
    astray = screens.wrong_screen(tables, folder, root)[0]
    why = "" if astray else screens.small_window(tables, folder, root)[0]
    if astray:
        add("screen", f"{astray[0].upper()}{astray[1:]}.", "window")
    if why:
        add("window", f"{why[0].upper()}{why[1:]}: a PuP pack or MediaLoop puts the DMD in the wrong place.", "window")
    app_path = screens.global_ini(tables, root)
    if app_path is None:
        return out
    settings = screens.merged(screens.read_ini(app_path), screens.read_ini(inis[0]))
    pup = core.pup_scoreview_media(folder)
    b2s = next(iter(folder.glob("*.directb2s")), None)
    # the B2S file is only opened when it can matter: it can be large
    media = core.window_media(folder, deep=b2s is not None and bool(pup or core.scoreview_media(folder)))
    on = settings.get("plugin.medialoop", {}).get("enable") == "1"
    empty = _nothing_to_show(folder)
    blank_backglass = any(n == 2 for _, n, _ in empty)
    for window in screens.WINDOWS:
        if settings.get(window.casefold(), {}).get((window + "Output").casefold()) != "1":
            continue
        have = _content(folder, window, media, on)
        own = core.own_scoreview(folder) if window == "ScoreView" else ""
        if own:
            # the table's own screen (a VPMU game's LCD, from its .nix, drawn by Nixie) is what the DMD screen is for:
            # a PuP pack's FullDMD (often one made for the 128x32 DMD of an older version of the table, with the DMD in
            # a slot; Priority.PUP = 40 from the migration) or the B2S must not draw over it. MediaLoop 2027.01.01.9
            # leaves such a window to the .nix by itself
            table_pup = bool(screens.read_ini(inis[0]).get("scoreview", {}).get("priority.pup"))
            rivals = [k for k in ("pup", "b2s") if (k in have or (k == "pup" and table_pup))
                      and _rank(settings, window, k) >= _rank(settings, window, "nixie")]
            if rivals:
                who = " and ".join(SHOWN[k] for k in rivals)
                add("priority", f"{who[0].upper()}{who[1:]} draws on the DMD screen instead of the table's own screen "
                    f"({own}).", "nixie:ScoreView", (window,))
            continue
        if "pup" in have:
            above = [k for k in have if k != "pup" and _rank(settings, window, k) > _rank(settings, window, "pup")]
            # a PuP screen with nothing to show: whatever draws over it is what you want to see
            if above and not (window == "Backglass" and blank_backglass and set(above) <= {"b2s", "medialoop"}):
                who = " and ".join(SHOWN[k] for k in above)
                add("priority", f"{who[0].upper()}{who[1:]} draws on the {WINDOW_SHOWN[window]} instead of the PuP pack.",
                    f"pup:{window}", (window,))
        for i, a in enumerate(have):
            for b in have[i + 1:]:
                if _rank(settings, window, a) == _rank(settings, window, b):
                    add("tie", f"{SHOWN[a]} and {SHOWN[b]} have the same priority on the {WINDOW_SHOWN[window]}: which one shows "
                        "is chance. Choose in VPX (F12, Plugins).", windows=(window,))
    if b2s is not None and not pup and _rank(settings, "ScoreView", "b2s") > _rank(settings, "ScoreView", "nixie"):
        art = b2s_art.backglass(folder)
        if art is not None and b2s_art.entry(art.read_bytes()) is None:
            add("art", "The backglass draws its FullDMD art on the DMD screen with no place for the DMD in it. Scan it under "
                "DMD Position and Apply.")
    for pack, n, missing in empty:
        if n != 2:
            add("media", f"PuP pack {pack} has nothing to show on the DMD screen: {missing} is not there.")
            continue
        here = settings.get("backglass", {}).get("backglassoutput") == "1"
        if not here or (b2s is not None and _rank(settings, "Backglass", "b2s") >= _rank(settings, "Backglass", "pup")):
            continue  # no backglass screen, or the B2S backglass draws it anyway
        if b2s is None and on and media.get("Backglass") and "MediaLoop media" in media["Backglass"]:
            if _rank(settings, "Backglass", "medialoop") < _rank(settings, "Backglass", "pup"):
                add("media", f"PuP pack {pack} takes the backglass and has nothing to show there ({missing} is not there), which "
                    "hides the table's backglass video in medias. Fix shows that video instead.", "ml:Backglass", ("Backglass",))
        elif b2s is None:
            add("media", f"PuP pack {pack} has nothing to show on the backglass: {missing} is not there.", windows=("Backglass",))
        else:
            add("media", f"PuP pack {pack} takes the backglass and has nothing to show there ({missing} is not there), which "
                "hides your B2S backglass. Fix shows the B2S instead; videos the pack plays on the backglass later are then "
                "not seen.", "b2s:Backglass", ("Backglass",))
    return out


# the size of the game's screen, by VPMU ROM set: Stern SPIKE 2 (VPMU's list of games), Spooky's (spooky.c), and the
# kits VPMU's README names
SPIKE2 = ("aero_", "aiq_", "beastie_", "beatles_", "bksor_", "bm66_", "dnd_", "dpool_", "ehoh_", "ff_", "godzilla_", "gotg_", "iron_",
          "jaws_", "jb007_", "jb60_", "jpark_", "jw_", "kkong_", "lz_", "mando_", "mtlr_", "munsters_", "rush_", "stle_", "stp_",
          "swars_", "tmnt_", "uxm_", "venom_")
LCD = {**{k: (1360, 768) for k in SPIKE2},
       **{k: (1280, 720) for k in ("evildead_", "scooby_", "halloween_", "ultraman_", "beetlejuice_", "tcm_", "looney_")},
       "whirltc_": (1280, 390), "fh2_": (1280, 390), "totanr_": (1920, 445)}


def lcd_size(folder: Path) -> tuple[int, int] | None:
    """The screen size of the VPMU game in this folder, from its ROM set; None when it is not known."""
    roms = folder / "pinmame" / "roms"
    names = [p.stem.casefold() for p in roms.iterdir() if p.suffix.casefold() in (".zip", ".7z") or p.is_dir()] if roms.is_dir() else []
    return next((size for name in names for k, size in LCD.items() if name.startswith(k)), None)


def _shows(path: Path, size: tuple[int, int]) -> bool:
    result = nix.check_text(path.read_text(encoding="utf-8", errors="replace"))
    return result["ok"] and any(v["type"] == "Screen" and v.get("size") and size[0] * v["size"][1] == v["size"][0] * size[1]
                                for layout in result["layouts"] if layout["target"] == "ScoreView" for v in layout["visuals"])


def check_lcd(tables: Path, folder: Path, root: str = "") -> list[dict[str, Any]]:
    """A VPMU game whose screen stays blank: its .nix is for another size, or it needs one and has none."""
    size = lcd_size(folder)
    app_path = screens.global_ini(tables, root)
    inis = screens.table_inis(folder)
    if size is None or app_path is None or not inis:
        return []
    settings = screens.merged(screens.read_ini(app_path), screens.read_ini(inis[0]))
    if settings.get("scoreview", {}).get("scoreviewoutput") == "0":
        return []
    found = next((p for p in (inis[0].with_suffix(".nix"), folder / f"{folder.name}.nix") if p.is_file()), None)
    if (found is not None and _shows(found, size)) or (found is None and size[0] * 9 == size[1] * 16):
        return []
    why = (f"{found.name} is for another size than the game's screen ({size[0]}x{size[1]}), so no DMD is shown." if found
           else f"The game's screen is {size[0]}x{size[1]}, which needs a .nix: without it no DMD is shown.")
    return [{"table": folder.name, "kind": "nix", "text": why, "fix": "lcd", "windows": ["ScoreView"]}]


def fix_lcd(tables: Path, folder: Path, root: str = "") -> str:
    """Write ``<table>.nix`` with the game's screen filling the DMD screen; the old one is kept."""
    size = lcd_size(folder)
    if size is None or not check_lcd(tables, folder, root):
        raise ValueError("There is nothing to repair there any more.")
    w, h = size
    text = "".join(line + "\r\n" for line in (
        "- ScoreView", f"\tWidth: {w}", f"\tHeight: {h}", "\tFit: Contain", "\tVisuals:", "\t\t- Screen:",
        f"\t\t\tRect: [0, 0, {w}, {h}]", f"\t\t\tSize: [{w}, {h}]", "\t\t\tStyle: LCD", "\t\t\tSrc: ctrl://VPMU/display?id=0"))
    target = screens.table_inis(folder)[0].with_suffix(".nix")
    keep = None
    if target.is_file():
        keep = folder / screens.BACKUP_DIR / f"screens-{datetime.now().strftime('%Y%m%d-%H%M%S')}" / target.name
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_bytes(target.read_bytes())
    ini_file.write(target, text.encode("utf-8"))
    ini_file.record(folder, "Game screen layout (.nix) written", {}, made=[] if keep else [target], replaced=[(target, keep)] if keep else [])
    return f"{folder.name}: wrote {target.name} for a {w}x{h} screen."


def check_own_screen(tables: Path, folder: Path, root: str = "") -> list[dict[str, Any]]:
    """A DMD position for MediaLoop (``ScoreView.DMD`` in the table's .ini, written by this app's Apply before it knew)
    on a table that shows its own ScoreView screen (its .nix): MediaLoop 2027.01.01.9 and later leave that window to
    the .nix, so the position is not used, and an older MediaLoop draws the FullDMD video over the table's screen."""
    own = core.own_scoreview(folder)
    hit = core.read_ini_dmd(folder) if own else None
    if not hit:
        return []
    return [{"table": folder.name, "kind": "nix", "fix": "own-dmd", "windows": ["ScoreView"],
             "text": f"{hit[0].name} places a DMD on the FullDMD video ({hit[1]}), but the table shows its own screen "
                     f"({own}). MediaLoop 2027.01.01.9 or newer leaves the ScoreView to it; an older one draws the video "
                     "over it. Fix takes the position out (it can be undone)."}]


def fix_own_screen(tables: Path, folder: Path) -> str:
    hit = core.read_ini_dmd(folder) if core.own_scoreview(folder) else None
    if not hit:
        raise ValueError("There is nothing to repair there any more.")
    ini = hit[0]
    was = ini_file.snapshot([ini])
    ini_file.edit(ini, {"Plugin.MediaLoop": {"ScoreView.DMD": None, "DMD": None}})
    data = ini.read_bytes()
    for eol in (b"\r\n", b"\n"):  # this app's own note above the line it wrote goes with it
        data = data.replace(b"; DMD position in the FullDMD video's box (VPX DMD Fitter)" + eol, b"")
    ini_file.write(ini, data)
    ini_file.record(folder, "DMD position taken out: the table shows its own screen", was)
    return f"{folder.name}: took the DMD position out of {ini.name}; the table's {core.own_scoreview(folder)} shows its screen."


class _OneFolder:
    """A Tables folder holding only one table, for a quick look at that table's layouts."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def is_dir(self) -> bool:
        return True

    def iterdir(self) -> Any:
        return iter([self.folder])


def check_nix(tables: Path, root: str = "", only: str = "") -> list[dict[str, Any]]:
    """What VPX will not load, or only partly, of the .nix layouts, and B2S art squeezed into a small DMD window."""
    out = []
    for it in nix.review(_OneFolder(tables / only) if only else tables, screens.global_ini(tables, root))["items"]:
        if it["status"] == "ok" and not it["fix"]:
            continue
        name = Path(it["file"]).name
        text = " ".join(it["problems"] + it["notes"]) or it["fix_text"]
        out.append({"table": it["table"], "kind": "nix", "text": f"{name}: {text}", "fix": f"nix:{it['id']}" if it["fix"] else "",
                    "windows": ["ScoreView"]})
    return out


def check(tables: Path, root: str = "", only: str = "", pinup: Path | None = None, progress: Any = None) -> list[dict[str, Any]]:
    """Every table's screen checks.  ``progress(n, total, name)`` is called before each table (it may raise to stop)."""
    if not tables.is_dir():
        raise ValueError("Set the Tables folder first.")
    out: list[dict[str, Any]] = []
    folders = [p for p in core.table_folders(tables, []) if not only or p.name == only]
    for n, folder in enumerate(folders, 1):
        if progress is not None:
            progress(n, len(folders), folder.name)
        try:
            out += check_table(tables, folder, root) + check_lcd(tables, folder, root) + check_own_screen(tables, folder, root)
        except (OSError, ValueError) as exc:  # one broken table does not stop the list
            out.append({"table": folder.name, "kind": "media", "text": f"Could not be checked: {exc}", "fix": ""})
    try:
        out += check_nix(tables, root, only)
    except (OSError, ValueError) as exc:
        out.append({"table": "(all)", "kind": "nix", "text": f"The .nix layouts could not be checked: {exc}", "fix": ""})
    try:
        out += check_popper(tables, [p for p in core.table_folders(tables, []) if not only or p.name == only], root, pinup)
    except (OSError, ValueError) as exc:
        out.append({"table": "(all)", "kind": "popper", "text": f"PinUP Popper could not be checked: {exc}", "fix": "", "windows": []})
    return sorted(out, key=lambda i: i["table"].casefold())


def fix_nix(tables: Path, folder: Path, ident: str, root: str = "") -> str:
    item = next((i for i in nix.review(tables, screens.global_ini(tables, root))["items"] if i["id"] == ident and i["table"] == folder.name), None)
    if item is None or not item["fix"]:
        raise ValueError("There is nothing to repair there any more.")
    source = Path(item["file"])
    if item["fix"] == "copy-name":
        dest = sorted(folder.glob("*.vpx"))[0].with_suffix(".nix")
        if dest.exists():
            raise ValueError(f"{dest.name} is already there.")
        dest.write_bytes(source.read_bytes())
        ini_file.record(folder, f"{source.name} copied as {dest.name}", {}, made=[dest])
        return f"{folder.name}: copied {source.name} as {dest.name}."
    inis = screens.table_inis(folder)
    was = ini_file.snapshot(inis)
    for ini in inis:
        screens.edit_ini(ini, {"ScoreView": {"ScoreViewFullScreen": "1"}}, {}, datetime.now().strftime("%Y%m%d-%H%M%S"))
    ini_file.record(folder, "Backglass DMD art made full screen", was)
    return f"{folder.name}: the DMD window is full screen for this table."


def fix(tables: Path, folder: Path, what: str, root: str = "") -> str:
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
    inis = screens.table_inis(folder)
    if not inis:
        raise ValueError(f"No .vpx file in {folder.name}.")
    if what == "embedded":
        return screens.unembed(tables, folder, root)
    if what == "window":
        return screens.fix_window(tables, folder, root)
    if what == "lcd":
        return fix_lcd(tables, folder, root)
    if what == "own-dmd":
        return fix_own_screen(tables, folder)
    if what.startswith("nix:"):
        return fix_nix(tables, folder, what[4:], root)
    was = ini_file.snapshot(inis)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if what == "legacy":
        for ini in inis:
            if not ini.is_file():
                continue
            old = ini.read_bytes().decode("utf-8", errors="surrogateescape")
            new, removed = tableini.strip_legacy_windows(old)
            if removed:
                screens.backup(ini, stamp)
                ini_file.write(ini, new.encode("utf-8", errors="surrogateescape"))
        label, said = "10.8 window settings removed", "its windows are placed by your screen defaults again."
    elif what in ("b2s:Backglass", "ml:Backglass"):
        app_path = screens.global_ini(tables, root)
        if app_path is None:
            raise ValueError("VPinballX.ini was not found.")
        settings = screens.merged(screens.read_ini(app_path), screens.read_ini(inis[0]))
        for ini in inis:
            key = "Priority.B2S" if what.startswith("b2s") else "Priority.MediaLoop"
            screens.edit_ini(ini, {"Backglass": {key: str(max(40, _rank(settings, "Backglass", "pup") + 5))}}, {}, stamp)
        name = "B2S backglass" if what.startswith("b2s") else "backglass video"
        label, said = f"{name[0].upper()}{name[1:]} put first", f"the {name} is shown (started from VPX's own table list, VPX may not follow this)."
    elif what == "nixie:ScoreView":
        app_path = screens.global_ini(tables, root)
        if app_path is None:
            raise ValueError("VPinballX.ini was not found.")
        settings = screens.merged(screens.read_ini(app_path), screens.read_ini(inis[0]))
        top = max(_rank(settings, "ScoreView", k) for k in DEFAULTS if k != "nixie")
        for ini in inis:
            screens.edit_ini(ini, {"ScoreView": {"Priority.Nixie": str(max(50, top + 5))}}, {}, stamp)
        label, said = "Table's own screen put first", "its own screen (.nix) fills the DMD screen."
    else:
        m = re.fullmatch(r"pup:(Backglass|ScoreView|Topper)", what)
        app_path = screens.global_ini(tables, root)
        if not m or app_path is None:
            raise ValueError("Unknown fix.")
        window = m.group(1)
        settings = screens.merged(screens.read_ini(app_path), screens.read_ini(inis[0]))
        top = max(_rank(settings, window, k) for k in DEFAULTS if k != "pup")
        for ini in inis:
            screens.edit_ini(ini, {window: {"Priority.PUP": str(max(40, top + 5))}}, {}, stamp)
        label, said = "PuP pack put first", f"the PuP pack draws the {WINDOW_SHOWN[window]} (started from VPX's own table list, VPX may not follow this)."
    ini_file.record(folder, label, was)
    return f"{folder.name}: {said}"


def changes(tables: Path) -> list[dict[str, str]]:
    """The last change of every table that has one to undo, newest first."""
    out = []
    for folder in core.table_folders(tables, []) if tables.is_dir() else []:
        entries = ini_file.history(folder)
        if entries:
            out.append({"table": folder.name, "what": entries[-1].get("what", ""), "at": entries[-1].get("at", "")})
    return sorted(out, key=lambda c: c["at"], reverse=True)


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "VPX"
        tables, pref = root / "Tables", root / "Settings" / "10.9"
        folder = tables / "T"
        pack = folder / "pupvideos" / "rom"
        (pack / "loop").mkdir(parents=True)
        pref.mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        (folder / "T.vpx").write_bytes(b"x")
        (folder / "T.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
        (pack / "screens.pup").write_text("ScreenNum,ScreenDes,PlayList,PlayFile,Loopit,Active,Priority,CustomPos\n"
                                          "2,BackGlass,loop,a.mp4,1,ForceBack,0,\n", encoding="utf-8")
        (pref / "VPinballX.ini").write_text("[Backglass]\nBackglassOutput = 1\nBackglassDisplay = B [2560, 0]\n"
                                            "Priority.B2S = 50\n", encoding="utf-8")
        (folder / "T.ini").write_bytes(b"[Backglass]\r\nBackglassDisplay = 1\r\nBackglassWndX = 0\r\n")
        got = {i["kind"]: i for i in check(tables)}
        assert drawn(tables, folder)["Backglass"]["winner"].startswith("the B2S backglass (50)"), drawn(tables, folder)
        assert "PuP pack" in drawn(tables, folder)["Backglass"]["others"]
        assert set(got) == {"legacy"} and got["legacy"]["windows"] == ["Backglass"], got
        (folder / "pinmame" / "roms").mkdir(parents=True)
        (folder / "pinmame" / "roms" / "evildead_261030.zip").write_bytes(b"x")
        assert not check_lcd(tables, folder)  # 16:9 without a .nix: VPX's own layout does it
        wrong = "- ScoreView\n\tWidth: 1360\n\tHeight: 768\n\tVisuals:\n\t\t- Screen:\n\t\t\tRect: [0,0,1360,768]\n\t\t\tStyle: LCD\n\t\t\tSize: [1360, 768]\n\t\t\tSrc: ctrl://VPMU/display?id=0\n"
        (folder / "T.nix").write_text(wrong, encoding="utf-8")
        assert "another size" in check_lcd(tables, folder)[0]["text"], check_lcd(tables, folder)
        fix(tables, folder, "lcd")
        assert not check_lcd(tables, folder) and "Size: [1280, 720]" in (folder / "T.nix").read_text()
        ini_file.undo(folder)
        assert (folder / "T.nix").read_text() == wrong
        # Batman 66 SLE: its own screen (.nix) and a PuP pack with a FullDMD screen, Priority.PUP = 40 from the
        # migration: the pack must not be "put first" on the DMD screen, the table's own screen must
        (folder / "T.nix").write_text("- ScoreView\n\tWidth: 1360\n\tHeight: 768\n", encoding="utf-8")
        (pack / "screens.pup").write_text("ScreenNum,ScreenDes,PlayList,PlayFile,Loopit,Active,Priority,CustomPos\n"
                                          "2,BackGlass,loop,a.mp4,1,ForceBack,0,\n5,FullDMD,loop,a.mp4,1,ForceBack,0,\n", encoding="utf-8")
        keep_ini, keep_app = (folder / "T.ini").read_bytes(), (pref / "VPinballX.ini").read_bytes()
        (pref / "VPinballX.ini").write_bytes(keep_app + b"[ScoreView]\nScoreViewOutput = 1\nPriority.Nixie = 30\nPriority.PUP = 45\n")
        (folder / "T.ini").write_bytes(keep_ini + b"\r\n; Prioritize PuP-Pack videos on ScoreView\r\n[ScoreView]\r\nPriority.PUP = 40\r\n")
        items = [i for i in check(tables) if "ScoreView" in i["windows"]]
        assert not [i for i in items if i["fix"] == "pup:ScoreView"], items  # never "put the PuP pack first" there
        mine = [i for i in items if i["fix"] == "nixie:ScoreView"]
        assert len(mine) == 1 and "own screen (T.nix)" in mine[0]["text"] and "PuP pack" in mine[0]["text"], items
        fix(tables, folder, "nixie:ScoreView")
        assert b"Priority.Nixie = 50" in (folder / "T.ini").read_bytes(), (folder / "T.ini").read_bytes()
        assert not [i for i in check(tables) if i["fix"] == "nixie:ScoreView"]
        ini_file.undo(folder)
        assert b"Priority.Nixie" not in (folder / "T.ini").read_bytes()
        (folder / "T.ini").write_bytes(keep_ini)
        (pref / "VPinballX.ini").write_bytes(keep_app)
        (pack / "screens.pup").write_text("ScreenNum,ScreenDes,PlayList,PlayFile,Loopit,Active,Priority,CustomPos\n"
                                          "2,BackGlass,loop,a.mp4,1,ForceBack,0,\n", encoding="utf-8")
        (folder / "T.nix").unlink()
        # a DMD position that Apply wrote before the table had its own screen: found, taken out, and undone
        (folder / "T.nix").write_text("- ScoreView\n\tWidth: 1280\n\tHeight: 720\n", encoding="utf-8")
        before = (folder / "T.ini").read_bytes()
        (folder / "T.ini").write_bytes(before + b"\r\n; DMD position in the FullDMD video's box (VPX DMD Fitter)\r\n"
                                       b"[Plugin.MediaLoop]\r\nScoreView.DMD = 78,318,1770,444\r\n")
        own = check_own_screen(tables, folder)
        assert len(own) == 1 and "78,318,1770,444" in own[0]["text"] and own[0]["fix"] == "own-dmd", own
        assert any(i["fix"] == "own-dmd" for i in check(tables))
        fix(tables, folder, "own-dmd")
        after = (folder / "T.ini").read_bytes()
        assert b"ScoreView.DMD" not in after and b"VPX DMD Fitter" not in after and b"BackglassWndX = 0" in after, after
        assert not check_own_screen(tables, folder)
        ini_file.undo(folder)
        assert b"ScoreView.DMD = 78,318,1770,444" in (folder / "T.ini").read_bytes()
        (folder / "T.ini").write_bytes(before)
        (folder / "T.nix").unlink()  # the B2S draws: the empty PuP screen does not matter
        fix(tables, folder, "legacy")
        assert b"BackglassDisplay" not in (folder / "T.ini").read_bytes()
        (pref / "VPinballX.ini").write_text("[Backglass]\nBackglassOutput = 1\nBackglassDisplay = B [2560, 0]\n"
                                            "Priority.PUP = 30\nPriority.B2S = 20\n", encoding="utf-8")
        got = {i["kind"]: i for i in check(tables)}
        assert set(got) == {"media"} and got["media"]["fix"] == "b2s:Backglass", got  # now it hides the B2S
        fix(tables, folder, "b2s:Backglass")
        assert b"Priority.B2S = 40" in (folder / "T.ini").read_bytes() and not check(tables), check(tables)
        assert changes(tables)[0]["what"] == "B2S backglass put first"
        ini_file.undo(folder)
        (pack / "loop" / "other.mp4").write_bytes(b"x")  # one named file missing beside others: the pack has something to show
        assert not check(tables), check(tables)
        (pack / "loop" / "other.mp4").unlink()
        (folder / "T.directb2s").unlink()
        assert [i["fix"] for i in check(tables)] == [""], check(tables)
        (folder / "medias").mkdir()
        (folder / "medias" / "(Backglass) T.mp4").write_bytes(b"x")
        with (pref / "VPinballX.ini").open("a", encoding="utf-8") as f:
            f.write("[Plugin.MediaLoop]\nEnable = 1\n")
        assert [i["fix"] for i in check(tables)] == ["ml:Backglass"], check(tables)
        fix(tables, folder, "ml:Backglass")
        assert b"Priority.MediaLoop = 40" in (folder / "T.ini").read_bytes() and not check(tables), check(tables)
        ini_file.undo(folder)
        (folder / "medias" / "(Backglass) T.mp4").unlink()
        # the picture from a screen stacked on the backglass screen counts
        (pack / "top").mkdir()
        (pack / "top" / "a.png").write_bytes(b"x")
        screens_pup = (pack / "screens.pup").read_text(encoding="utf-8")
        (pack / "screens.pup").write_text(screens_pup + '7,Over,top,,1,ForceOn,0,"2,0,0,100,100"\n', encoding="utf-8")
        assert not check(tables), check(tables)
        (pack / "screens.pup").write_text(screens_pup, encoding="utf-8")
        (folder / "T.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
        (pref / "VPinballX.ini").write_text("[Backglass]\nBackglassOutput = 1\nBackglassDisplay = B [2560, 0]\n"
                                            "Priority.B2S = 50\n", encoding="utf-8")
        assert not check(tables), check(tables)
        (pack / "loop" / "a.mp4").write_bytes(b"x")  # now the pack has something to show, and the B2S covers it
        got = {i["kind"]: i for i in check(tables)}
        assert set(got) == {"priority"} and got["priority"]["windows"] == ["Backglass"], got
        fix(tables, folder, got["priority"]["fix"])
        assert b"Priority.PUP = 55" in (folder / "T.ini").read_bytes()
        assert not check(tables), check(tables)
        ini_file.undo(folder)
        ini_file.undo(folder)
        assert (folder / "T.ini").read_bytes() == b"[Backglass]\r\nBackglassDisplay = 1\r\nBackglassWndX = 0\r\n", (folder / "T.ini").read_bytes()
        (folder / "other.nix").write_text("- ScoreView\n\tWidth: 10\n\tHeight: 10\n", encoding="utf-8")
        bad = next(i for i in check(tables) if i["kind"] == "nix" and i["fix"])
        fix(tables, folder, bad["fix"])
        assert (folder / "T.nix").is_file()
        ini_file.undo(folder)
        assert not (folder / "T.nix").exists() and (folder / "other.nix").is_file()
        assert (folder / "T.ini").read_bytes() == b"[Backglass]\r\nBackglassDisplay = 1\r\nBackglassWndX = 0\r\n", (folder / "T.ini").read_bytes()
    print("fitter_health self-test passed")
