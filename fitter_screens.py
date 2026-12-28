#!/usr/bin/env python3
"""VPX DMD Fitter: choose what each screen shows for one table (swap the FullDMD and the backglass, say).

Written to the table's own ``.ini`` only; VPinballX.ini is never changed.  A screen's name is taken exactly as VPX
writes it (``NAME [x, y]``), from VPinballX.ini and vpinball.log: for any other spelling VPX opens the window on the
playfield.  A screen's window settings (full screen or windowed, size, rotation) go with the screen.  The DMD
position (MediaLoop, a PuP pack's displays.pup) is in pixels of the FullDMD window, so it is scaled with it.
Standard library only (Python 3.9+).
"""

from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import fitter_ini as ini_file
import fitter_medialoop as ml
import vpx109_displays as displays
import vpx109_pupdmd as pupdmd

WINDOWS = ("Backglass", "ScoreView", "Topper")
LABELS = {"Backglass": "Backglass", "ScoreView": "FullDMD / Score View", "Topper": "Topper"}
# the settings that belong to the screen a window is on
SCREEN_KEYS = ("FullScreen", "WndX", "WndY", "Width", "Height", "FSWidth", "FSHeight", "ColorDepth", "RefreshRate",
               "Rotation")
ALL_KEYS = ("Output", "Display") + SCREEN_KEYS
BACKUP_DIR = "vpxwiz-backup"
DISPLAY_ID = re.compile(r".*\[-?\d+, -?\d+\]$")  # "NAME [x, y]"; a 10.8 ini can hold a display number instead
_LOG = re.compile(r"was created on display (?P<id>.+? \[-?\d+, -?\d+\]) \[(?P<w>\d+)x(?P<h>\d+) (?P<hz>[\d.]+)Hz")
_DMD = re.compile(r"^(\s*ScoreView\.DMD\s*=\s*)(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(.*)$", re.I)


def read_ini(path: Path | None) -> dict[str, dict[str, str]]:
    """``{section (lower case): {key (lower case): value}}``; empty values are left out."""
    out: dict[str, dict[str, str]] = {}
    if path is None or not path.is_file():
        return out
    section = ""
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("["):
            section = line.strip("[]").casefold()
        elif "=" in line and not line.startswith((";", "#")):
            k, v = line.split("=", 1)
            if v.strip():
                out.setdefault(section, {})[k.strip().casefold()] = v.strip()
    return out


def global_ini(tables: Path, root_given: str = "") -> Path | None:
    root = ml.vpx_root(tables, root_given) or (Path(root_given) if root_given else tables.parent)
    return ml.app_ini(root)


def _get(ini: dict[str, dict[str, str]], window: str, key: str) -> str:
    return ini.get(window.casefold(), {}).get((window + key).casefold(), "")


def _int(value: str, default: int = 0) -> int:
    try:
        return int(float(value))
    except ValueError:
        return default


def screens(app_ini: Path, extra: list[Path] = ()) -> list[dict[str, Any]]:
    """Every screen VPX has named: ``{id, width, height, hz, playfield}``, left to right."""
    found: dict[str, dict[str, Any]] = {}

    def add(sid: str, w: int = 0, h: int = 0, hz: str = "") -> None:
        if not DISPLAY_ID.match(sid):
            return
        s = found.setdefault(sid, {"id": sid, "width": 0, "height": 0, "hz": "", "playfield": False})
        if w and h:
            s["width"], s["height"], s["hz"] = w, h, hz or s["hz"]

    for path in [app_ini, *extra]:
        ini = read_ini(path)
        for window in WINDOWS:
            if _get(ini, window, "Display"):
                add(_get(ini, window, "Display"), _int(_get(ini, window, "FSWidth")), _int(_get(ini, window, "FSHeight")))
    log = app_ini.parent / "vpinball.log"
    if log.is_file():
        for m in _LOG.finditer(log.read_text(encoding="utf-8", errors="replace")):
            add(m["id"], int(m["w"]), int(m["h"]), m["hz"])  # what Windows really gave: wins over the ini
    playfield = read_ini(app_ini).get("player", {}).get("playfielddisplay", "")
    if playfield:
        add(playfield)
        if playfield in found:
            found[playfield]["playfield"] = True
    for s in found.values():
        if s["width"] >= 16384:
            s["width"] = s["height"] = 0
    return sorted(found.values(), key=lambda s: [int(n) for n in re.findall(r"\[(-?\d+), (-?\d+)\]", s["id"])[0]])


def merged(app: dict[str, dict[str, str]], table: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    out = {k: dict(v) for k, v in app.items()}
    for section, values in table.items():
        out.setdefault(section, {}).update(values)
    return out


def assignment(ini: dict[str, dict[str, str]]) -> dict[str, str]:
    """``{window: screen id}`` of the windows that are switched on."""
    return {w: _get(ini, w, "Display") for w in WINDOWS if _get(ini, w, "Output") == "1" and _get(ini, w, "Display")}


def embedded(ini: dict[str, dict[str, str]]) -> list[str]:
    """The windows drawn inside the playfield instead of on a screen of their own (``...Output = 2``)."""
    return [w for w in WINDOWS if _get(ini, w, "Output") == "2"]


def own_embedded(tables: Path, folder: Path, root_given: str = "") -> list[str]:
    """Windows this table's ``.ini`` moves into the playfield, though your screen default gives them their own screen."""
    app_path = global_ini(tables, root_given)
    inis = table_inis(folder)
    if app_path is None or not inis:
        return []
    app, table = read_ini(app_path), read_ini(inis[0])
    normal = assignment(app)
    return [w for w in embedded(table) if w in normal]


def unembed(tables: Path, folder: Path, root_given: str = "") -> str:
    """Take the table's own lines for those windows out, so the screen default applies again."""
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
    moved = own_embedded(tables, folder, root_given)
    if not moved:
        return "Nothing is drawn inside the playfield."
    was = ini_file.snapshot(table_inis(folder))
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for ini in table_inis(folder):
        edit_ini(ini, {}, {w: [w + k for k in ALL_KEYS] for w in moved}, stamp)
    ini_file.record(folder, "Windows moved back out of the playfield", was)
    return f"{folder.name}: {' and '.join(LABELS[w] for w in moved)} back on your screens."


def window_size(ini: dict[str, dict[str, str]], window: str, found: list[dict[str, Any]]) -> tuple[int, int]:
    windowed = _get(ini, window, "FullScreen") == "0"
    w, h = (_int(_get(ini, window, k)) for k in (("Width", "Height") if windowed else ("FSWidth", "FSHeight")))
    if 0 < w < 16384 and 0 < h < 16384:
        return w, h
    screen = next((s for s in found if s["id"] == _get(ini, window, "Display")), None)
    return (screen["width"], screen["height"]) if screen else (0, 0)


def screen_settings(app: dict[str, dict[str, str]], screen: dict[str, Any]) -> dict[str, str]:
    """How VPinballX.ini uses this screen (the window on it there); full screen at its size when nothing does."""
    owner = next((w for w in WINDOWS if _get(app, w, "Output") == "1" and _get(app, w, "Display") == screen["id"]), None)
    out = {k: _get(app, owner, k) if owner else "" for k in SCREEN_KEYS}
    w, h = str(screen["width"] or ""), str(screen["height"] or "")
    defaults = {"FullScreen": "1", "WndX": "0", "WndY": "0", "Width": w, "Height": h, "FSWidth": w, "FSHeight": h,
                "ColorDepth": "32", "RefreshRate": screen["hz"], "Rotation": "0"}
    return {k: out[k] if out[k] and out[k] != "16384" else defaults[k] for k in SCREEN_KEYS}


def full_size(ini: dict[str, dict[str, str]], window: str, found: list[dict[str, Any]]) -> tuple[int, int]:
    """The window's size when it covers its whole screen, else (0, 0): a DMD-sized window is not a swapped screen."""
    size = window_size(ini, window, found)
    if _get(ini, window, "FullScreen") != "0":
        return size
    screen = next((s for s in found if s["id"] == _get(ini, window, "Display")), None)
    if screen and screen["width"]:
        return size if size == (screen["width"], screen["height"]) else (0, 0)
    at_corner = _int(_get(ini, window, "WndX")) == 0 and _int(_get(ini, window, "WndY")) == 0
    return size if at_corner else (0, 0)


def table_inis(folder: Path) -> list[Path]:
    """The ``.ini`` of each ``.vpx`` in the folder (VPX reads ``<table>.ini``)."""
    return [p.with_suffix(".ini") for p in sorted(folder.glob("*.vpx"))]


def dmd_scale(tables: Path, folder: Path, screen: tuple[int, int], root_given: str = "") -> tuple[float, float]:
    """How much bigger this table's FullDMD window is than the DMD screen the fitter measures for; (1, 1) unless the
    table's own ``.ini`` puts its FullDMD somewhere else."""
    for ini in table_inis(folder):
        table = read_ini(ini)
        if not _get(table, "ScoreView", "Display"):
            continue
        app_path = global_ini(tables, root_given)
        if app_path is None:
            break
        w, h = full_size(merged(read_ini(app_path), table), "ScoreView", screens(app_path, [ini]))
        if w and h:
            return w / screen[0], h / screen[1]
    return 1.0, 1.0


def scale(rect: list[int], factor: tuple[float, float]) -> list[int]:
    fx, fy = factor
    return [round(rect[0] * fx), round(rect[1] * fy), round(rect[2] * fx), round(rect[3] * fy)]


def window_mode(ini: dict[str, dict[str, str]], window: str) -> str:
    """How the window sits on its screen."""
    turned = _int(_get(ini, window, "Rotation"))
    rot = f", turned {turned}" if turned else ""
    if _get(ini, window, "FullScreen") != "0":
        return "full screen" + rot
    w, h = _get(ini, window, "Width"), _get(ini, window, "Height")
    if not w or not h:
        return "window" + rot
    return f"window {w}x{h} at {_get(ini, window, 'WndX') or 0}, {_get(ini, window, 'WndY') or 0}{rot}"


def normal_state(tables: Path, root_given: str = "") -> dict[str, Any]:
    """The screens and what they show in VPinballX.ini, with no table chosen."""
    app_path = global_ini(tables, root_given)
    if app_path is None:
        raise ValueError("VPinballX.ini was not found: start VPX 10.9 once and quit it.")
    app = read_ini(app_path)
    here = assignment(app)
    found = screens(app_path)
    known = {s["id"] for s in found}
    for sid in displays.windows_display_ids().values():  # monitors VPX has not used yet (Windows only)
        if sid not in known:
            found.append({"id": sid, "width": 0, "height": 0, "hz": "", "playfield": False})
    found.sort(key=lambda s: [int(n) for n in re.findall(r"\[(-?\d+), (-?\d+)\]", s["id"])[0]])
    return {"undo": (ini_file.history(app_path.parent) or [{}])[-1].get("what", ""), "screens": found, "windows": [{"id": w, "name": LABELS[w]} for w in WINDOWS], "normal": here,
            "modes": {w: window_mode(app, w) for w in here}}


def window_rects(tables: Path, folder: Path | None, root_given: str = "") -> dict[str, tuple[int, int, int, int]]:
    """``{window: (x, y, width, height)}`` on the desktop, for a table (or, without one, your screen defaults)."""
    app_path = global_ini(tables, root_given)
    if app_path is None:
        return {}
    inis = table_inis(folder) if folder else []
    eff = merged(read_ini(app_path), read_ini(inis[0]) if inis else {})
    found = screens(app_path, inis)
    out = {}
    for window, sid in assignment(eff).items():
        m = re.search(r"\[(-?\d+), (-?\d+)\]$", sid)
        w, h = window_size(eff, window, found)
        if not m or not w:
            continue
        dx, dy = (_int(_get(eff, window, "WndX")), _int(_get(eff, window, "WndY"))) if _get(eff, window, "FullScreen") == "0" else (0, 0)
        out[window] = (int(m[1]) + dx, int(m[2]) + dy, w, h)
    return out


def state(tables: Path, folder: Path, root_given: str = "") -> dict[str, Any]:
    """For the page: the screens, and what each shows for this table now and normally."""
    app_path = global_ini(tables, root_given)
    if app_path is None:
        raise ValueError("VPinballX.ini was not found: start VPX 10.9 once and quit it.")
    inis = table_inis(folder)
    if not inis:
        raise ValueError(f"No .vpx file in {folder.name}.")
    app = read_ini(app_path)
    found = screens(app_path, inis)
    here = assignment(merged(app, read_ini(inis[0])))
    normal = assignment(app)
    return {"table": folder.name, "screens": found, "windows": [{"id": w, "name": LABELS[w]} for w in WINDOWS],
            "now": here, "normal": normal, "changed": here != normal,
            "modes": {w: window_mode(merged(app, read_ini(inis[0])), w) for w in here},
            "embedded": embedded(merged(app, read_ini(inis[0]))),
            "undo": (ini_file.history(folder) or [{}])[-1].get("what", "")}


def backup(path: Path, stamp: str) -> None:
    """Keep the file as it is in the table's backup folder."""
    if path.is_file() and path.stat().st_size:
        folder = path.parent / BACKUP_DIR / f"screens-{stamp}"
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, folder / path.name)


def edit_ini(path: Path, set_keys: dict[str, dict[str, str]], remove: dict[str, list[str]], stamp: str) -> None:
    """Set and remove keys, every other line as it is; the old file is kept in the table's backup folder."""
    backup(path, stamp)
    changes: dict[str, dict[str, str | None]] = {s: {k: None for k in keys} for s, keys in remove.items()}
    for section, values in set_keys.items():
        changes.setdefault(section, {}).update(values)
    ini_file.edit(path, changes)


def _scale_dmd(folder: Path, ini: Path, factor: tuple[float, float], stamp: str, set_pup: Any, pups: list[tuple[Path, list[int]]]) -> int:
    changed = 0
    if ini.is_file():
        data = ini.read_bytes()
        eol = b"\r\n" if b"\r\n" in data else b"\n"
        lines = data.split(eol)
        for i, line in enumerate(lines):
            m = _DMD.match(line.decode("utf-8", errors="surrogateescape"))
            if m:
                rect = scale([int(m[n]) for n in (2, 3, 4, 5)], factor)
                lines[i] = (m[1] + ",".join(map(str, rect)) + m[6]).encode("utf-8", errors="surrogateescape")
                changed += 1
        ini_file.write(ini, eol.join(lines))
    for path, rect in pups:
        backup = folder / BACKUP_DIR / f"screens-{stamp}"
        backup.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup / f"{path.parent.name}__{path.name}")
        ini_file.write(path, set_pup(path.read_bytes(), scale(rect, factor)))
        changed += 1
    return changed


def apply(tables: Path, folder: Path, want: dict[str, str] | None, set_pup: Any, pups: list[tuple[Path, list[int]]],
          root_given: str = "") -> str:
    """``want``: ``{window: screen id or ""}``; None puts this table back on VPinballX.ini's screens."""
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
    now = state(tables, folder, root_given)
    app_path = global_ini(tables, root_given)
    assert app_path is not None
    app = read_ini(app_path)
    by_id = {s["id"]: s for s in now["screens"]}
    if want is not None:
        chosen = [v for v in want.values() if v]
        if len(chosen) != len(set(chosen)):
            raise ValueError("Each screen can show one thing only.")
        for window, sid in want.items():
            if window not in WINDOWS or (sid and (sid not in by_id or by_id[sid]["playfield"])):
                raise ValueError("That screen or window is not one of the list.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    scaled = 0
    was = ini_file.snapshot(table_inis(folder))
    moved: list[tuple[Path, list[int], list[int]]] = []
    for ini in table_inis(folder):
        table = read_ini(ini)
        before = full_size(merged(app, table), "ScoreView", now["screens"])
        remove: dict[str, list[str]] = {}
        set_keys: dict[str, dict[str, str]] = {}
        if want is None:
            remove = {w: [w + k for k in ALL_KEYS] for w in WINDOWS}
        else:
            current = assignment(merged(app, table))
            for window in WINDOWS:
                sid = want.get(window, "")
                if sid == current.get(window, ""):
                    continue
                if not sid:
                    set_keys[window] = {window + "Output": "0"}
                    continue
                values = screen_settings(app, by_id[sid])
                set_keys[window] = {window + "Output": "1", window + "Display": sid,
                                    **{window + k: v for k, v in values.items() if v}}
        if not set_keys and not (remove and ini.is_file()):
            continue
        edit_ini(ini, set_keys, remove, stamp)
        after = full_size(merged(app, read_ini(ini)), "ScoreView", now["screens"])
        if all(before) and all(after) and before != after:
            factor = (after[0] / before[0], after[1] / before[1])
            mine = pups if ini == table_inis(folder)[0] else []
            scaled += _scale_dmd(folder, ini, factor, stamp, set_pup, mine)
            moved += [(path, rect, scale(rect, factor)) for path, rect in mine]
    ini_file.record(folder, "Use screen defaults" if want is None else "Screens changed", was, moved)
    note = " The DMD position was resized to the new screen." if scaled else ""
    if want is None:
        return f"{folder.name} uses your screen defaults again.{note}"
    return f"Saved the screens for {folder.name}.{note} Press Launch to check them."


def wrong_screen(tables: Path, folder: Path, root_given: str = "") -> tuple[str, dict[str, str | None]]:
    """``(why, [ScoreView] changes)`` when this table's own ``.ini`` puts the FullDMD on the backglass or playfield
    screen.  A swap (the backglass moved to the FullDMD's screen) is on purpose and is not reported.  The changes remove
    the table's screen settings for the FullDMD, so your screen default applies again."""
    app_path = global_ini(tables, root_given)
    inis = table_inis(folder)
    if app_path is None or not inis:
        return "", {}
    app, table = read_ini(app_path), read_ini(inis[0])
    eff = merged(app, table)
    own, default = _get(table, "ScoreView", "Display"), _get(app, "ScoreView", "Display")
    if not DISPLAY_ID.match(own) or not DISPLAY_ID.match(default) or own == default or _get(eff, "ScoreView", "Output") != "1":
        return "", {}
    if own == eff.get("player", {}).get("playfielddisplay", ""):
        other = "playfield"
    elif _get(eff, "Backglass", "Output") == "1" and _get(eff, "Backglass", "Display") == own:
        other = "backglass"
    else:
        return "", {}
    name = own.split(" [")[0]
    why = f"its .ini puts the FullDMD on your {other} screen ({name}), not on your FullDMD screen ({default.split(' [')[0]})"
    keys = [("ScoreView" + k).casefold() for k in ("Display", *SCREEN_KEYS)]
    return why, {("ScoreView" + k): None for k in ("Display", *SCREEN_KEYS) if ("ScoreView" + k).casefold() in table.get("scoreview", {}) and ("ScoreView" + k).casefold() in keys}


def small_window(tables: Path, folder: Path, root_given: str = "") -> tuple[str, dict[str, str | None]]:
    """``(why, [ScoreView] changes)`` when this table's DMD window is smaller than its screen: MediaLoop and PuP place
    the DMD inside the window, so positions measured for the whole screen land in the wrong place.  A FullDMD on the wrong
    screen is reported instead of its size: filling that screen would be the wrong cure."""
    wrong = wrong_screen(tables, folder, root_given)
    if wrong[0]:
        return wrong
    app_path = global_ini(tables, root_given)
    inis = table_inis(folder)
    if app_path is None or not inis:
        return "", {}
    app, table = read_ini(app_path), read_ini(inis[0])
    eff = merged(app, table).get("scoreview", {})
    if eff.get("scoreviewoutput") != "1" or eff.get("scoreviewfullscreen") != "0":
        return "", {}
    monitors = []
    for s in screens(app_path, inis):
        x, y = (int(n) for n in re.findall(r"\[(-?\d+), (-?\d+)\]", s["id"])[0])
        monitors.append({"left": x, "top": y, "width": s["width"], "height": s["height"]})
    screen = pupdmd.scoreview_screen(eff, monitors)
    if screen is None or not any(m["width"] and (m["left"], m["top"]) == screen[0] for m in monitors):
        return "", {}  # the screen's real size is unknown: nothing is claimed
    why, updates = pupdmd.whole_screen(table.get("scoreview", {}), app.get("scoreview", {}) if not table.get("scoreview", {}).get("scoreviewdisplay") else eff, screen)
    return why, {k: (None if v == "\0" else v) for k, v in updates.items()}


def fix_window(tables: Path, folder: Path, root_given: str = "") -> str:
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
    why, changes = small_window(tables, folder, root_given)
    moved = bool(wrong_screen(tables, folder, root_given)[0])
    if not why:
        return "The DMD window already covers its screen."
    was = ini_file.snapshot(table_inis(folder))
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for ini in table_inis(folder):
        edit_ini(ini, {"ScoreView": {k: v for k, v in changes.items() if v is not None}},
                 {"ScoreView": [k for k, v in changes.items() if v is None]}, stamp)
    ini_file.record(folder, "FullDMD put back on your FullDMD screen" if moved else "DMD window made the whole screen", was)
    return f"{folder.name}: " + ("the FullDMD is back on your FullDMD screen." if moved else "the DMD window now covers its whole screen.")


def apply_normal(tables: Path, want: dict[str, str], root_given: str = "") -> str:
    """What each screen shows in VPinballX.ini, for every table without screens of its own."""
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes its settings when it quits.")
    app_path = global_ini(tables, root_given)
    if app_path is None:
        raise ValueError("VPinballX.ini was not found: start VPX 10.9 once and quit it.")
    now = normal_state(tables, root_given)
    by_id = {s["id"]: s for s in now["screens"]}
    chosen = [v for v in want.values() if v]
    if len(chosen) != len(set(chosen)):
        raise ValueError("Each screen can show one thing only.")
    app = read_ini(app_path)
    changes: dict[str, dict[str, str | None]] = {}
    for window, sid in want.items():
        if window not in WINDOWS or (sid and (sid not in by_id or by_id[sid]["playfield"])):
            raise ValueError("That screen or window is not one of the list.")
        if sid == now["normal"].get(window, ""):
            continue
        if not sid:
            changes[window] = {window + "Output": "0"}
            continue
        values = screen_settings(app, by_id[sid])
        changes[window] = {window + "Output": "1", window + "Display": sid, **{window + k: v for k, v in values.items() if v}}
    if not changes:
        return "Nothing to change."
    was = ini_file.snapshot([app_path])
    shutil.copy2(app_path, app_path.with_name(f"{app_path.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}"))
    ini_file.edit(app_path, changes)
    ini_file.record(app_path.parent, "Screen defaults changed", was)
    return "Saved your screen defaults. If the FullDMD moved, check DMD Position again."


def undo_normal(tables: Path, root_given: str = "") -> str:
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes its settings when it quits.")
    app_path = global_ini(tables, root_given)
    if app_path is None:
        raise ValueError("VPinballX.ini was not found.")
    return ini_file.undo(app_path.parent)


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:  # a table that draws its windows inside the playfield
        root = Path(td) / "VPX"
        folder = root / "Tables" / "E"
        folder.mkdir(parents=True)
        (root / "Settings" / "10.9").mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        (folder / "E.vpx").write_bytes(b"x")
        (root / "Settings" / "10.9" / "VPinballX.ini").write_text("[Backglass]\nBackglassOutput = 1\nBackglassDisplay = B [2560, 0]\n", encoding="utf-8")
        (folder / "E.ini").write_bytes(b"[Backglass]\r\nBackglassOutput = 2\r\nBackglassWndX = 1810\r\n[Plugin.B2S]\r\nEnable = 1\r\n")
        assert state(root / "Tables", folder)["embedded"] == ["Backglass"] and own_embedded(root / "Tables", folder) == ["Backglass"]
        unembed(root / "Tables", folder)
        assert (folder / "E.ini").read_bytes() == b"[Backglass]\r\n[Plugin.B2S]\r\nEnable = 1\r\n"
        assert state(root / "Tables", folder)["now"] == {"Backglass": "B [2560, 0]"} and not own_embedded(root / "Tables", folder)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "VPX"
        tables, pref = root / "Tables", root / "Settings" / "10.9"
        folder = tables / "Avengers"
        folder.mkdir(parents=True)
        pref.mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        (folder / "Avengers.vpx").write_bytes(b"x")
        big, small, pf = "K3A8F HDMI [2560, 0]", "HETECH [4480, 0]", "Sceptre Y32 [0, 0]"
        (pref / "VPinballX.ini").write_text(
            f"[Player]\nPlayfieldDisplay = {pf}\n[Backglass]\nBackglassOutput = 1\nBackglassDisplay = {big}\n"
            "BackglassFullScreen = 1\nBackglassFSWidth = 1920\nBackglassFSHeight = 1080\nBackglassWidth = \n"
            f"[ScoreView]\nScoreViewOutput = 1\nScoreViewDisplay = {small}\nScoreViewFullScreen = 0\nScoreViewWndX = 0\n"
            "ScoreViewWndY = 0\nScoreViewWidth = 1280\nScoreViewHeight = 720\n[Topper]\nTopperOutput = 0\n", encoding="utf-8")
        ini = folder / "Avengers.ini"
        ini.write_bytes(b"[Player]\r\nSimulatedPlumb = 1\r\n\r\n[Plugin.MediaLoop]\r\nScoreView.DMD = 36,384,1204,308 ; mine\r\n")
        st = state(tables, folder)
        assert [s["id"] for s in st["screens"]] == [pf, big, small] and st["screens"][0]["playfield"], st
        assert st["now"] == {"Backglass": big, "ScoreView": small} and not st["changed"], st
        set_pup = lambda data, rect: data  # noqa: E731
        original = (pref / "VPinballX.ini").read_bytes()
        apply_normal(tables, {"Backglass": small, "ScoreView": big, "Topper": ""})
        assert normal_state(tables)["normal"] == {"Backglass": small, "ScoreView": big} and normal_state(tables)["undo"]
        undo_normal(tables)
        assert normal_state(tables)["normal"] == {"Backglass": big, "ScoreView": small} and not normal_state(tables)["undo"], original
        apply(tables, folder, {"Backglass": small, "ScoreView": big, "Topper": ""}, set_pup, [])
        text = ini.read_bytes()
        for line in (b"SimulatedPlumb = 1\r\n", b"BackglassDisplay = HETECH [4480, 0]", b"ScoreViewDisplay = K3A8F HDMI [2560, 0]",
                     b"BackglassWidth = 1280", b"ScoreViewFSWidth = 1920", b"ScoreView.DMD = 54,576,1806,462 ; mine"):
            assert line in text, (line, text)
        assert dmd_scale(tables, folder, (1280, 720)) == (1.5, 1.5)
        assert state(tables, folder)["changed"]
        apply(tables, folder, None, set_pup, [])
        text = ini.read_bytes()
        assert b"Display" not in text and b"ScoreView.DMD = 36,384,1204,308 ; mine" in text, text
        assert dmd_scale(tables, folder, (1280, 720)) == (1.0, 1.0)
        assert list((folder / BACKUP_DIR).glob("screens-*/Avengers.ini"))
        # each change can be undone on its own: the reset first, then the swap
        ini_file.undo(folder)
        assert state(tables, folder)["now"]["Backglass"] == small and b"54,576,1806,462" in ini.read_bytes()
        ini_file.undo(folder)
        assert not state(tables, folder)["changed"] and b"36,384,1204,308 ; mine" in ini.read_bytes(), ini.read_bytes()
        # a 10.8 ini naming a display by number is not a screen
        ini.write_bytes(b"[Backglass]\r\nBackglassDisplay = 1\r\n")
        assert [s["id"] for s in state(tables, folder)["screens"]] == [pf, big, small]
        # a DMD-sized window is reported, made whole, and put back by Undo
        small_ini = (b"[ScoreView]\r\nScoreViewFullScreen = 0\r\nScoreViewWndX = 19\r\nScoreViewWndY = 314\r\n"
                     b"ScoreViewWidth = 985\r\nScoreViewHeight = 265\r\n")
        ini.write_bytes(small_ini)
        app_text = (pref / "VPinballX.ini").read_text()
        (pref / "VPinballX.ini").write_text(app_text.replace("BackglassOutput = 1", "BackglassOutput = 1"))
        (pref / "vpinball.log").write_text(f"was created on display {small} [1280x720 60.0Hz\n")
        assert "smaller than the screen" in small_window(tables, folder)[0], small_window(tables, folder)
        fix_window(tables, folder)
        assert not small_window(tables, folder)[0] and b"ScoreViewWidth = 1280" in ini.read_bytes()
        ini_file.undo(folder)
        assert ini.read_bytes() == small_ini
        # the FullDMD on the backglass screen: said so, and the fix takes the table's screen lines out
        astray = (b"[ScoreView]\r\nScoreViewOutput = 1\r\nScoreViewDisplay = " + big.encode() + b"\r\nScoreViewFullScreen = 0\r\n"
                  b"ScoreViewWndX = 0\r\nScoreViewWndY = 0\r\nScoreViewWidth = 1280\r\nScoreViewHeight = 720\r\n")
        ini.write_bytes(astray)
        assert "backglass screen" in wrong_screen(tables, folder)[0] and "backglass screen" in small_window(tables, folder)[0]
        fix_window(tables, folder)
        assert b"Display" not in ini.read_bytes() and b"ScoreViewOutput = 1" in ini.read_bytes() and not small_window(tables, folder)[0]
        ini_file.undo(folder)
        ini.write_bytes(astray + b"[Backglass]\r\nBackglassDisplay = " + small.encode() + b"\r\n")  # a swap, on purpose
        assert not wrong_screen(tables, folder)[0]
        ini.write_bytes(small_ini)
        (pref / "vpinball.log").unlink()
        ini.write_bytes(b"[ScoreView]\r\nScoreViewDisplay = " + small.encode() + b"\r\nScoreViewFullScreen = 0\r\n"
                        b"ScoreViewWndX = 19\r\nScoreViewWndY = 314\r\nScoreViewWidth = 985\r\nScoreViewHeight = 265\r\n")
        assert dmd_scale(tables, folder, (1280, 720)) == (1.0, 1.0), "a DMD-sized window was read as another screen"
        try:
            apply(tables, folder, {"Backglass": pf}, set_pup, [])
        except ValueError:
            pass
        else:
            raise AssertionError("the playfield was taken")
    print("fitter_screens self-test passed")
