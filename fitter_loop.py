"""What VPX MediaLoop plays on each window of one table, read from and written to the table's own ``.ini``.

The keys are MediaLoop's (2027.01.01.10): under ``[Plugin.MediaLoop]``, per window, the files (``Backglass =`` a
``|`` list or a ``*`` pattern, ``none`` for nothing, no key for MediaLoop's default ``medias\\(Backglass) *``), the
run time of each (``Backglass.Seconds``), ``.Order`` (``shuffle``), ``.Fade`` (seconds) and ``.Fit`` (``contain``).
And, to have MediaLoop win a window that a B2S backglass or a PuP pack would draw, ``Priority.MediaLoop`` in that
window's own section of the table's ``.ini`` (the user's rule: MediaLoop only covers them where it is raised).
"""

from __future__ import annotations

import fnmatch
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import fitter_health as health
import fitter_ini as ini_file
import fitter_media as media
import fitter_medialoop as ml
import fitter_screens as screens
import vpx_screen_manager as core

WINDOWS = ("Backglass", "ScoreView", "Topper")
SECTION = "Plugin.MediaLoop"
VIDEOS = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".mpg", ".mpeg", ".m4v", ".f4v", ".wmv", ".flv"}  # MediaLoop's IsVideo
PICTURES = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tga", ".webp", ".exr", ".hdr"}  # and IsImage
RIVALS = ("pup", "b2s", "nixie")
_TIMING = re.compile(r"o?(|0|e|s|l[1-9]\d*|r\d+(\.\d+)?-\d+(\.\d+)?|\d+(\.\d+)?)")


def default_spec(window: str) -> str:
    return f"medias\\({window}) *"


def timing_problem(value: str) -> str:
    """"" when MediaLoop reads this run time as written, else why not (it then plays the file as by default)."""
    v = re.sub(r"\s+", "", value).casefold()
    if not _TIMING.fullmatch(v):
        return f"'{value}' is not a run time: use seconds (7), E, S, R4-10, L3, O before any of them, or leave it empty"
    if v.lstrip("o").startswith("r"):
        lo, hi = (float(x) for x in v.lstrip("o")[1:].split("-"))
        if lo <= 0 or hi < lo:
            return f"'{value}': a random time needs a low and a higher number, as R4-10"
    if v.lstrip("o") not in ("", "0", "e", "s") and v.lstrip("o")[0].isdigit() and float(v.lstrip("o")) <= 0:
        return f"'{value}' is not a run time"
    return ""


def resolve(spec: str, folder: Path) -> list[Path]:
    """The files MediaLoop would play for ``spec``, in its order: ``|`` items in turn, a ``*`` / ``?`` pattern's
    matches sorted by name (case does not matter), videos and pictures only."""
    out: list[Path] = []
    for item in [x.strip() for x in spec.split("|")]:
        if not item:
            continue
        p = Path(item.replace("\\", "/"))
        if not p.is_absolute():
            p = folder / p
        name = p.name
        if any(c in name for c in "*?"):
            try:
                found = [f for f in p.parent.iterdir() if f.is_file() and fnmatch.fnmatch(f.name.casefold(), name.casefold())
                         and f.suffix.casefold() in VIDEOS | PICTURES]
            except OSError:
                found = []
            out += sorted(found, key=lambda f: f.name.casefold())
        elif p.is_file() and p.suffix.casefold() in VIDEOS | PICTURES:
            out.append(p)
    return out


def written(path: Path, folder: Path) -> str:
    """A file as the table's .ini names it: relative to the table's folder when it is inside it."""
    try:
        return str(path.relative_to(folder)).replace("/", "\\")
    except ValueError:
        return str(path)


def _ini(folder: Path) -> Path:
    inis = screens.table_inis(folder)
    if not inis:
        raise ValueError(f"No .vpx file in {folder.name}.")
    return inis[0]


def _settings(tables: Path, folder: Path, root: str) -> dict[str, dict[str, str]]:
    app_path = screens.global_ini(tables, root)
    return screens.merged(screens.read_ini(app_path) if app_path else {}, screens.read_ini(_ini(folder)))


def _rivals(tables: Path, folder: Path, window: str, settings: dict[str, dict[str, str]],
            found: dict[str, list[str]] | None = None) -> list[tuple[str, int]]:
    """``[(what, priority)]`` that would draw this window if MediaLoop did not win it, highest first."""
    have = [k for k in health._content(folder, window, found if found is not None else core.window_media(folder), True) if k in RIVALS]
    return sorted(((health.DRAWS[k], health._rank(settings, window, k)) for k in have), key=lambda x: -x[1])


def choices(folder: Path, popper: media.Popper | None) -> list[dict[str, str]]:
    """Everything the table could play: its ``medias`` folder, then Popper's media for the game."""
    out: list[dict[str, str]] = []
    med = next((p for p in folder.iterdir() if p.is_dir() and p.name.casefold() == "medias"), None) if folder.is_dir() else None
    for f in sorted(med.iterdir() if med else [], key=lambda f: f.name.casefold()):
        if f.is_file() and f.suffix.casefold() in VIDEOS | PICTURES:
            out.append({"value": written(f, folder), "label": f"medias\\{f.name}", "from": "medias"})
    if popper is not None:
        stem = next(iter(sorted(folder.glob("*.vpx"))), Path(folder.name)).stem
        for sub, files in sorted(popper.files(stem, folder.name).items()):
            for f in files:
                if f.suffix.casefold() in VIDEOS | PICTURES:
                    out.append({"value": str(f), "label": f"Popper {sub}: {f.name}", "from": "popper"})
    return out


POPPER_KIND = {"Backglass": "Backglass", "ScoreView": "ScoreView", "Topper": "Topper"}  # fitter_media's types


def overview(tables: Path, root: str = "", popper: media.Popper | None = None) -> dict[str, Any]:
    """Every table: the windows MediaLoop draws (``using``), and the windows where it would fill a screen that is blank
    now, or shows only the plain DMD, from media the table or Popper has (``recommend``). A window another renderer
    draws (a B2S backglass, a PuP pack, the table's own screen) is not recommended: that was chosen. Switched-off
    windows (a topper that is not there) are left out."""
    app_path = screens.global_ini(tables, root)
    app = screens.read_ini(app_path) if app_path else {}
    on_global = app.get(SECTION.casefold(), {}).get("enable") == "1"
    using: list[dict[str, Any]] = []
    recommend: list[dict[str, Any]] = []
    for folder in [p for p in core.table_folders(tables, []) if any(p.glob("*.vpx"))]:
        try:
            ini = _ini(folder)
            own = ini_file.parse(ini.read_bytes()) if ini.is_file() else {}
            settings = screens.merged(app, screens.read_ini(ini))
        except (OSError, ValueError):
            continue
        sec = own.get(SECTION.casefold(), {})
        off_here = sec.get("enable", ("", "", ""))[2].casefold() in ("0", "false")
        found = core.window_media(folder, deep=False)
        nix = core.own_scoreview(folder)
        pfiles = popper.files(next(iter(sorted(folder.glob("*.vpx")))).stem, folder.name) if popper is not None else {}
        uses, could = [], []
        for window in WINDOWS:
            if settings.get(window.casefold(), {}).get(f"{window}Output".casefold()) != "1":
                continue
            mine = sec.get(window.casefold())
            spec = mine[2] if mine else (settings.get(SECTION.casefold(), {}).get(window.casefold()) or default_spec(window))
            files = [] if spec.casefold() in ("", "none", "off") else resolve(spec, folder)
            rivals = _rivals(tables, folder, window, settings, found)
            rank = health._rank(settings, window, "medialoop")
            left = bool(window == "ScoreView" and nix and not mine)
            how = "your choice" if mine else "default"
            if files and not left and on_global and not off_here and all(rank > r for _, r in rivals):
                uses.append({"window": window, "files": len(files), "first": files[0].name, "how": how,
                             "raised": bool(own.get(window.casefold(), {}).get("priority.medialoop"))})
                continue
            if left or rivals or (mine and spec.casefold() in ("none", "off")):
                continue  # something the table brings draws it, or MediaLoop was told to play nothing there
            sub, pop = media.popper_pick(pfiles, POPPER_KIND[window])
            if files:
                why = "MediaLoop is switched off" if not on_global or off_here else "MediaLoop's priority is too low here"
                could.append({"window": window, "why": why, "from": "medias", "files": len(files), "first": files[0].name})
            elif pop:
                shown = "only the plain DMD is shown there" if window == "ScoreView" else "nothing is shown there"
                could.append({"window": window, "why": f"{shown}; Popper has {len(pop)} file(s) for it",
                              "from": f"Popper {sub}", "files": len(pop), "first": pop[0].name})
        if uses:
            using.append({"table": folder.name, "windows": uses})
        if could:
            recommend.append({"table": folder.name, "windows": could})
    return {"enabled": on_global, "using": using, "recommend": recommend}


def read(tables: Path, folder: Path, root: str = "", popper: media.Popper | None = None) -> dict[str, Any]:
    """Per window: what MediaLoop plays now and how, who would win the window, and what could be picked."""
    ini = _ini(folder)
    own = ini_file.parse(ini.read_bytes()) if ini.is_file() else {}
    sec = own.get(SECTION.casefold(), {})
    settings = _settings(tables, folder, root)
    app_ml = settings.get(SECTION.casefold(), {})

    def key(window: str, name: str) -> str:
        hit = sec.get(f"{window}.{name}".casefold()) or sec.get(name.casefold())
        return hit[2] if hit else ""

    nix = core.own_scoreview(folder)
    out: dict[str, Any] = {"table": folder.name, "ini": ini.name, "enabled": app_ml.get("enable") == "1"
                           and sec.get("enable", ("", "", "1"))[2] not in ("0", "false"), "windows": {}}
    for window in WINDOWS:
        mine = sec.get(window.casefold())
        spec = mine[2] if mine else (app_ml.get(window.casefold()) or default_spec(window))
        mode = ("default" if not mine else "none" if spec.casefold() in ("", "none", "off")
                else "pattern" if "|" not in spec and any(c in spec for c in "*?") else "list")
        files = [] if mode == "none" else resolve(spec, folder)
        seconds = [s.strip() for s in key(window, "Seconds").split(",")] if key(window, "Seconds") else []
        rivals = _rivals(tables, folder, window, settings)
        raised = own.get(window.casefold(), {}).get("priority.medialoop")
        rank = health._rank(settings, window, "medialoop")
        left = bool(window == "ScoreView" and nix and not mine)  # MediaLoop leaves it to the table's own .nix
        wins = bool(files) and not left and all(rank > r for _, r in rivals)
        out["windows"][window] = {
            "mode": mode, "spec": "" if mode in ("default", "none") else spec, "default": default_spec(window),
            "files": [{"value": written(f, folder), "name": f.name, "kind": "video" if f.suffix.casefold() in VIDEOS else "picture",
                       "seconds": seconds[i] if i < len(seconds) else ""} for i, f in enumerate(files)],
            "extra_seconds": seconds[len(files):], "order": key(window, "Order").casefold(), "fade": key(window, "Fade"),
            "fit": (key(window, "Fit") or "stretch").casefold(), "priority": rank, "raised": raised[2] if raised else "",
            "rivals": [{"what": w, "priority": p} for w, p in rivals], "own_nix": nix if window == "ScoreView" else "",
            "left_to_nix": left, "wins": wins}
    out["choices"] = choices(folder, popper)
    return out


def apply(tables: Path, folder: Path, want: dict[str, Any], root: str = "") -> str:
    """Write what the page set for each window into the table's .ini (backed up, and undone by Undo)."""
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
    ini = _ini(folder)
    settings = _settings(tables, folder, root)
    plugin: dict[str, str | None] = {}
    priority: dict[str, dict[str, str | None]] = {}
    problems: list[str] = []
    said: list[str] = []
    for window in WINDOWS:
        w = want.get(window)
        if not isinstance(w, dict):
            continue
        mode = str(w.get("mode") or "default")
        files = [str(f) for f in w.get("files") or [] if str(f).strip()]
        if mode == "none":
            plugin[window] = "none"
        elif mode == "pattern":
            pattern = str(w.get("pattern") or "").strip()
            if not pattern or not any(c in pattern for c in "*?"):
                problems.append(f"{window}: a pattern needs a * (for example medias\\(ScoreView)*)")
            plugin[window] = pattern
        elif mode == "list":
            if not files:
                problems.append(f"{window}: pick at least one file, or choose MediaLoop's default")
            bad = [f for f in files if "|" in f]
            if bad:
                problems.append(f"{window}: a file name cannot hold |: {bad[0]}")
            plugin[window] = "|".join(files)
        else:
            plugin[window] = None
        seconds = [re.sub(r"\s+", "", str(s)) for s in w.get("seconds") or []]
        for s in seconds:
            if timing_problem(s):
                problems.append(f"{window}: {timing_problem(s)}")
        while seconds and not seconds[-1]:
            seconds.pop()
        plugin[f"{window}.Seconds"] = ", ".join(seconds) if seconds and mode != "none" else None
        plugin[f"{window}.Order"] = "shuffle" if w.get("shuffle") and mode != "none" else None
        try:
            fade = float(str(w.get("fade") or "0").strip() or 0)
        except ValueError:
            fade = -1
        if not 0 <= fade <= 10:
            problems.append(f"{window}: the fade is seconds between 0 and 10")
        plugin[f"{window}.Fade"] = (f"{fade:g}" if fade > 0 else None) if mode != "none" else None
        plugin[f"{window}.Fit"] = "contain" if str(w.get("fit") or "") == "contain" and mode != "none" else None
        if w.get("cover") and mode != "none":
            top = max((r for _, r in _rivals(tables, folder, window, settings)), default=-1)
            raise_to = max(top + 1, health._rank(settings, window, "medialoop"))
            priority.setdefault(window, {})["Priority.MediaLoop"] = str(raise_to)
            said.append(f"MediaLoop is put first on the {health.WINDOW_SHOWN[window]} ({raise_to})")
        else:
            priority.setdefault(window, {})["Priority.MediaLoop"] = None
    if problems:
        raise ValueError(" ".join(problems))
    was = ini_file.snapshot([ini])
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    screens.backup(ini, stamp)
    ini_file.edit(ini, {SECTION: plugin, **priority})
    if not ini_file.record(folder, "MediaLoop media set", was):
        return f"{folder.name}: nothing changed."
    return f"{folder.name}: MediaLoop's media saved in {ini.name}" + (f"; {'; '.join(said)}" if said else "") + "."


def raise_priority(tables: Path, folder: Path, window: str, root: str = "") -> str:
    """Put MediaLoop first on one window of this table (its ``.ini``, backed up, undone by Undo), so the files it has play there."""
    if window not in WINDOWS:
        raise ValueError("Choose a window.")
    if ml.vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes the table's settings when it quits.")
    ini = _ini(folder)
    settings = _settings(tables, folder, root)
    top = max((r for _, r in _rivals(tables, folder, window, settings)), default=-1)
    raise_to = max(top + 1, health._rank(settings, window, "medialoop"))
    was = ini_file.snapshot([ini])
    screens.backup(ini, datetime.now().strftime("%Y%m%d-%H%M%S"))
    ini_file.edit(ini, {window: {"Priority.MediaLoop": str(raise_to)}})
    ini_file.record(folder, f"MediaLoop put first on the {health.WINDOW_SHOWN[window]}", was)
    return f"{folder.name}: MediaLoop is put first on the {health.WINDOW_SHOWN[window]} ({raise_to}) in {ini.name}."


def self_test() -> None:
    import tempfile

    assert all(not timing_problem(v) for v in ("7", "2.5", "", "0", "E", " s ", "R4-10", "r2.5-3", "L3", "O", "O5", "OE", "OR3-6", "ol2", "OS"))
    assert all(timing_problem(v) for v in ("X", "-3", "R10-4", "R0-4", "L0", "L1.5", "OO", "5s", "R4"))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "VPX"
        tables, pref = root / "Tables", root / "Settings" / "10.9"
        folder = tables / "Black Knight"
        (folder / "medias").mkdir(parents=True)
        pref.mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        (pref / "VPinballX.ini").write_text("[Plugin.MediaLoop]\nEnable = 1\n[Backglass]\nBackglassOutput = 1\nPriority.B2S = 20\n"
                                            "[ScoreView]\nScoreViewOutput = 1\nPriority.Nixie = 30\nPriority.MediaLoop = 35\n", encoding="utf-8")
        (folder / "Black Knight.vpx").write_bytes(b"x")
        (folder / "Black Knight.ini").write_bytes(b"[Player]\r\nFoo = 1\r\n")
        for n in ("(ScoreView) b.mp4", "(ScoreView) A.png", "(ScoreView) c.txt", "(Backglass) x.mp4"):
            (folder / "medias" / n).write_bytes(b"x")
        got = read(tables, folder)
        sv = got["windows"]["ScoreView"]
        assert sv["mode"] == "default" and [f["name"] for f in sv["files"]] == ["(ScoreView) A.png", "(ScoreView) b.mp4"], sv
        assert sv["files"][0]["kind"] == "picture" and sv["wins"], sv
        assert len(got["choices"]) == 3 and got["choices"][0]["value"] == "medias\\(Backglass) x.mp4", got["choices"]
        # the user's Black Knight: the FullDMD screen (VPX's Backglass window after the swap) gets the FullDMD video
        apply(tables, folder, {"Backglass": {"mode": "pattern", "pattern": "medias\\(ScoreView)*", "seconds": ["OE", " 8 ", "", ""],
                                             "shuffle": True, "fade": "0.5", "fit": "contain"}})
        text = (folder / "Black Knight.ini").read_text(encoding="utf-8")
        for line in ("[Plugin.MediaLoop]", "Backglass = medias\\(ScoreView)*", "Backglass.Seconds = OE, 8", "Backglass.Order = shuffle",
                     "Backglass.Fade = 0.5", "Backglass.Fit = contain", "Foo = 1"):
            assert line in text, (line, text)
        bg = read(tables, folder)["windows"]["Backglass"]
        assert bg["mode"] == "pattern" and [f["seconds"] for f in bg["files"]] == ["OE", "8"] and bg["fade"] == "0.5", bg
        assert bg["wins"] and not bg["rivals"]  # no B2S yet: MediaLoop draws the window
        # a B2S backglass wins there (20 over MediaLoop's 0) until the table puts MediaLoop first
        (folder / "Black Knight.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
        bg = read(tables, folder)["windows"]["Backglass"]
        assert not bg["wins"] and bg["rivals"] == [{"what": "the B2S backglass", "priority": 20}], bg
        msg = apply(tables, folder, {"Backglass": {"mode": "list", "files": ["medias\\(ScoreView) b.mp4", "medias\\(Backglass) x.mp4"],
                                                   "seconds": ["R4-10", "S"], "cover": True}})
        assert "put first on the backglass (21)" in msg, msg
        text = (folder / "Black Knight.ini").read_text(encoding="utf-8")
        assert "Backglass = medias\\(ScoreView) b.mp4|medias\\(Backglass) x.mp4" in text and "Backglass.Order" not in text, text
        assert re.search(r"\[Backglass\][^\[]*Priority\.MediaLoop = 21", text), text
        assert read(tables, folder)["windows"]["Backglass"]["wins"]
        # unticked: the table's own priority goes, so the B2S shows again
        apply(tables, folder, {"Backglass": {"mode": "list", "files": ["medias\\(ScoreView) b.mp4"], "cover": False}})
        assert "Priority.MediaLoop" not in (folder / "Black Knight.ini").read_text(encoding="utf-8")
        # Undo goes back one save at a time
        ini_file.undo(folder)
        assert "Priority.MediaLoop = 21" in (folder / "Black Knight.ini").read_text(encoding="utf-8")
        # a table's own ScoreView .nix keeps the DMD screen unless files are named for it
        (folder / "Black Knight.nix").write_text("- ScoreView\n\tWidth: 1360\n", encoding="utf-8")
        sv = read(tables, folder)["windows"]["ScoreView"]
        assert sv["left_to_nix"] and not sv["wins"] and sv["own_nix"] == "Black Knight.nix", sv
        # what cannot be read is refused, and nothing is written
        before = (folder / "Black Knight.ini").read_bytes()
        for bad in ({"ScoreView": {"mode": "list", "files": []}}, {"ScoreView": {"mode": "pattern", "pattern": "medias\\x.mp4"}},
                    {"ScoreView": {"mode": "default", "seconds": ["R10-4"]}}, {"ScoreView": {"mode": "default", "fade": "11"}}):
            try:
                apply(tables, folder, bad)
                raise AssertionError(bad)
            except ValueError:
                pass
        assert (folder / "Black Knight.ini").read_bytes() == before
        # the overview: Black Knight uses MediaLoop on the ScoreView (its own list) and the Backglass; a plain table
        # with a FullDMD video in Popper only is recommended; one whose B2S draws the backglass is not
        (pref / "VPinballX.ini").write_text((pref / "VPinballX.ini").read_text() + "[Topper]\nTopperOutput = 0\n", encoding="utf-8")
        plain = tables / "Plain"
        plain.mkdir()
        (plain / "Plain.vpx").write_bytes(b"x")
        pinup = Path(td) / "PinUPSystem"
        (pinup / "POPMedia" / "Visual Pinball X" / "FullDMD").mkdir(parents=True)
        (pinup / "POPMedia" / "Visual Pinball X" / "FullDMD" / "Plain.mp4").write_bytes(b"x")
        apply(tables, folder, {"ScoreView": {"mode": "list", "files": ["medias\\(ScoreView) b.mp4"]}})
        ov = overview(tables, "", media.Popper(pinup))
        use = {u["table"]: {w["window"]: w for w in u["windows"]} for u in ov["using"]}
        rec = {r["table"]: {w["window"]: w for w in r["windows"]} for r in ov["recommend"]}
        assert set(use["Black Knight"]) == {"ScoreView", "Backglass"}, use
        assert use["Black Knight"]["ScoreView"]["how"] == "your choice" and use["Black Knight"]["Backglass"]["raised"], use
        assert "Plain" not in use and rec["Plain"]["ScoreView"]["from"] == "Popper fulldmd", rec
        assert "Backglass" not in rec.get("Plain", {}) and "Topper" not in rec.get("Plain", {}), rec  # nothing for them
        (plain / "Plain.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
        (pinup / "POPMedia" / "Visual Pinball X" / "Backglass").mkdir()
        (pinup / "POPMedia" / "Visual Pinball X" / "Backglass" / "Plain.mp4").write_bytes(b"x")
        assert "Backglass" not in {w["window"] for r in overview(tables, "", media.Popper(pinup))["recommend"] if r["table"] == "Plain" for w in r["windows"]}
        # back to MediaLoop's default: the keys go
        apply(tables, folder, {"Backglass": {"mode": "default"}, "ScoreView": {"mode": "none"}})
        text = (folder / "Black Knight.ini").read_text(encoding="utf-8")
        assert "Backglass =" not in text and "ScoreView = none" in text and "Backglass.Seconds" not in text, text
    _raise_test()
    print("fitter_loop self-test passed")



def _raise_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "VPX"
        tables, pref = root / "Tables", root / "Settings" / "10.9"
        pref.mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        (pref / "VPinballX.ini").write_text("[Backglass]\nBackglassOutput = 1\nPriority.B2S = 20\nPriority.MediaLoop = 10\n", encoding="utf-8")
        folder = tables / "T"
        folder.mkdir(parents=True)
        (folder / "T.vpx").write_bytes(b"x")
        (folder / "T.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
        msg = raise_priority(tables, folder, "Backglass", str(root))
        assert "(21)" in msg and "Priority.MediaLoop = 21" in (folder / "T.ini").read_text(), (msg, (folder / "T.ini").read_text())
        ini_file.undo(folder)
        assert "Priority.MediaLoop" not in ((folder / "T.ini").read_text() if (folder / "T.ini").exists() else "")


if __name__ == "__main__":
    self_test()
