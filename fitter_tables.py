"""Inspect (the first tab): one row per table with its status, from everything the app checks, so the tables that need a fix or
a look come first.

Each table gets items of three kinds, each a **problem** (something does not work as set) or a **review** (it works,
but could be better):

* ``screens``: the screen and layout health checks (fitter_health): all problems, most with a Fix
* ``medialoop``: MediaLoop set for a window where it would not show (a missing file, a run time it would not read,
  something else drawing the window, MediaLoop switched off): problems; a window that is blank or shows only the plain
  DMD, where the table's ``medias`` or Popper has something MediaLoop could play: review
* ``medias``: a file VPX and MediaLoop use that the table's ``medias`` lacks and Popper has (Copy): review

A review item the user marked as fine is not counted. The status is ``problem`` with any problem, else ``review``
with any review item not marked fine, else ``healthy``.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import fitter_health as health
import fitter_loop as loop
import fitter_media as media
import fitter_screens as screens
import vpx_screen_manager as core

KINDS = {"screens": "Screens and layout", "medialoop": "MediaLoop", "medias": "Medias"}
STATUSES = ("problem", "review", "healthy")
WINDOW_NAMES = {"Backglass": "Backglass", "ScoreView": "ScoreView (DMD / FullDMD)", "Topper": "Topper"}


def _id(*parts: str) -> str:
    return ":".join(parts[:-1] + (hashlib.sha1(parts[-1].encode()).hexdigest()[:10],)) if len(parts) > 2 else ":".join(parts)


def medialoop_items(tables: Path, folder: Path, root: str, popper: media.Popper | None,
                    settings: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    info = loop.read(tables, folder, root, popper)
    choices = info["choices"]
    out: list[dict[str, Any]] = []
    for window, x in info["windows"].items():
        if settings.get(window.casefold(), {}).get(f"{window}Output".casefold()) != "1":
            continue  # a monitor the cabinet does not have
        name = WINDOW_NAMES[window]

        def add(level: str, code: str, text: str) -> None:
            out.append({"kind": "medialoop", "level": level, "id": f"medialoop:{window}:{code}", "window": window, "text": text})

        if x["mode"] in ("pattern", "list"):  # the table's own choice
            if not info["enabled"]:
                add("problem", "off", f"Set for the {name} window, but switched off "
                                      "(VPinballX.ini, or Enable = 0 in the table's .ini): it plays nothing.")
            if not x["files"]:
                add("problem", "nofile", f"Set to play {x['spec']} on the {name} window, and no such video "
                                         "or picture is found.")
            bad = [f["seconds"] for f in x["files"] if loop.timing_problem(f["seconds"])]
            if bad:
                add("problem", "time", f"A run time on the {name} window is not one MediaLoop reads ({bad[0]}): that file "
                                       "plays as by default.")
            top = x["rivals"][0] if x["rivals"] else None
            if x["files"] and top and top["priority"] >= x["priority"]:
                add("problem", "covered", f"Set for the {name} window, but {top['what']} ({top['priority']}) draws it: "
                                          "tick Show this instead in the Editor, or choose MediaLoop's default.")
            continue
        if x["mode"] == "none" or x["wins"] or x["left_to_nix"] or x["rivals"]:
            continue  # off by choice, drawn by MediaLoop, or drawn by what the table brings
        shown = "only the plain DMD is shown there" if window == "ScoreView" else "nothing is shown there"
        if x["files"]:
            why = "MediaLoop is switched off" if not info["enabled"] else "MediaLoop's priority is too low there"
            add("review", "could", f"The {name} window: {shown}, and the table's medias has {x['files'][0]['name']}"
                                   f"{' (+' + str(len(x['files']) - 1) + ')' if len(x['files']) > 1 else ''}, but {why}.")
            continue
        kind = {"ScoreView": "fulldmd", "Backglass": "backglass", "Topper": "topper"}[window]
        pop = [c for c in choices if c["from"] == "popper" and kind in c["label"].casefold()]
        if pop:
            add("review", "popper", f"The {name} window: {shown}; Popper has {pop[0]['label'].replace('Popper ', '')}"
                                    f"{' (+' + str(len(pop) - 1) + ')' if len(pop) > 1 else ''} for MediaLoop to play "
                                    "(pick it in the Editor).")
    return out


def medias_items(folder: Path, popper: media.Popper | None, topper_on: bool) -> list[dict[str, Any]]:
    """Every media type, 10.9 against Popper: a Review line for each that one side has and the other lacks (with the copy that fixes
    it), and one line for the types neither has."""
    if popper is None or popper.root is None:
        return []
    m = media.matrix(folder, popper, [v for v, _ in media.PAIRS])
    out: list[dict[str, Any]] = []
    neither: list[str] = []

    def more(names: list[str]) -> str:
        return names[0] + (f" (+{len(names) - 1} more)" if len(names) > 1 else "")

    for c in m["cells"]:
        mine = c["vpx_files"] or (["the table's .directb2s"] if c["b2s"] else [])
        theirs = c["popper_files"]
        if theirs and not mine:
            out.append({"kind": "medias", "level": "review", "id": f"medias:{c['key']}:vpx", "type": c["key"],
                        "text": f"{c['key']}: 10.9 has none; Popper has {c['popper_folder']}\\{more(theirs)}.", "copy": c["key"], "copy_to": "vpx"})
        elif mine and not theirs and m["known"]:  # a table Popper does not list has no Popper media to compare with
            out.append({"kind": "medias", "level": "review", "id": f"medias:{c['key']}:popper", "type": c["key"],
                        "text": f"{c['key']}: Popper has none; 10.9 has {more(mine)}.", "copy": c["key"], "copy_to": "popper"})
        elif not mine and not theirs:
            neither.append(c["key"])
    if neither and m["known"]:
        out.append({"kind": "medias", "level": "review", "id": _id("medias", "none", "|".join(neither)), "type": "",
                    "text": f"Missing on both sides: {', '.join(neither)}.", "editor": True})
    return out


def row(tables: Path, folder: Path, root: str, popper: media.Popper | None, health_items: list[dict[str, Any]],
        fine: list[str], app: dict[str, dict[str, str]], topper_on: bool) -> dict[str, Any]:
    inis = screens.table_inis(folder)
    settings = screens.merged(app, screens.read_ini(inis[0]) if inis else {})
    items = [{"kind": "screens", "level": "problem", "id": _id("screens", h["kind"], h["text"]), **h, "hkind": h["kind"]}
             for h in health_items]
    for h in items:
        h["kind"] = "screens"
    try:
        items += medialoop_items(tables, folder, root, popper, settings)
    except (OSError, ValueError) as exc:
        items.append({"kind": "medialoop", "level": "problem", "id": "medialoop:error", "text": f"MediaLoop's settings could not be read: {exc}"})
    items += medias_items(folder, popper, topper_on)
    for it in items:
        it["fine"] = it["level"] == "review" and it["id"] in fine
    live = [it for it in items if not it["fine"]]
    status = ("problem" if any(it["level"] == "problem" for it in live)
              else "review" if any(it["level"] == "review" for it in live) else "healthy")
    count = {k: sum(1 for it in live if it["kind"] == k) for k in KINDS}

    def said(k: str) -> str:
        p = sum(1 for it in live if it["kind"] == k and it["level"] == "problem")
        r = count[k] - p
        return f"{KINDS[k]}: " + ", ".join(x for x in (f"{p} problem{'s' if p > 1 else ''}" if p else "", f"{r} to review" if r else "") if x)
    summary = " · ".join(said(k) for k, n in count.items() if n) or "All is fine."
    return {"table": folder.name, "status": status, "kinds": [k for k, n in count.items() if n], "summary": summary,
            "problems": sum(1 for it in live if it["level"] == "problem"), "reviews": sum(1 for it in live if it["level"] == "review"),
            "items": items}


def check(tables: Path, root: str, pinup: Path | None, marks: dict[str, list[str]], only: str = "",
          progress: Any = None) -> list[dict[str, Any]]:
    """The rows for every table (or ``only`` one), in name order."""
    app_path = screens.global_ini(tables, root)
    app = screens.read_ini(app_path) if app_path else {}
    topper_on = app.get("topper", {}).get("topperoutput") == "1"
    popper = media.Popper(pinup) if pinup is not None else None
    issues: dict[str, list[dict[str, Any]]] = {}
    for h in health.check(tables, root, only, pinup):
        issues.setdefault(h["table"], []).append(h)
    folders = [p for p in core.table_folders(tables, []) if any(p.glob("*.vpx")) and (not only or p.name == only)]
    out = []
    for n, folder in enumerate(folders, 1):
        if progress is not None:
            progress(n, len(folders), folder.name)
        out.append(row(tables, folder, root, popper, issues.get(folder.name, []), list(marks.get(folder.name, [])), app, topper_on))
    return out


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "VPX"
        tables, pref = root / "Tables", root / "Settings" / "10.9"
        pref.mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        (pref / "VPinballX.ini").write_text("[Plugin.MediaLoop]\nEnable = 1\n[Backglass]\nBackglassOutput = 1\nPriority.B2S = 20\n"
                                            "[ScoreView]\nScoreViewOutput = 1\nPriority.Nixie = 30\nPriority.MediaLoop = 35\n"
                                            "[Topper]\nTopperOutput = 0\n", encoding="utf-8")
        pinup = Path(td) / "PinUPSystem"
        (pinup / "POPMedia" / "Visual Pinball X" / "FullDMD").mkdir(parents=True)

        def table(name: str, ini: str = "", medias: tuple[str, ...] = (), b2s: bool = False) -> Path:
            f = tables / name
            (f / "medias").mkdir(parents=True)
            (f / f"{name}.vpx").write_bytes(b"x")
            (f / f"{name}.ini").write_text(ini, encoding="utf-8")
            for m in medias:
                (f / "medias" / m).write_bytes(b"x")
            if b2s:
                (f / f"{name}.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
            return f

        table("Fine", medias=("(ScoreView) Fine.mp4", "(Backglass) Fine.mp4", "(Playfield) Fine.mp4", "(Wheel) Fine.png"))
        table("Plain", medias=("(Playfield) Plain.mp4", "(Wheel) Plain.png"), b2s=True)
        (pinup / "POPMedia" / "Visual Pinball X" / "FullDMD" / "Plain.mp4").write_bytes(b"x")
        table("Covered", "[Plugin.MediaLoop]\nBackglass = medias\\(Backglass) Covered.mp4\nBackglass.Seconds = X\n",
              medias=("(Backglass) Covered.mp4", "(ScoreView) Covered.mp4", "(Playfield) Covered.mp4", "(Wheel) Covered.png"), b2s=True)
        rows = {r["table"]: r for r in check(tables, str(root), pinup, {})}
        assert rows["Fine"]["status"] == "healthy", rows["Fine"]
        plain = rows["Plain"]
        assert plain["status"] == "review" and {i["id"] for i in plain["items"]} >= {"medialoop:ScoreView:popper", "medias:ScoreView:vpx"}, plain
        assert [i for i in plain["items"] if i["id"] == "medias:ScoreView:vpx"][0]["copy_to"] == "vpx", plain
        assert not [i for i in plain["items"] if i["id"].startswith("medias:none:")], plain  # not in Popper's database: nothing to compare with
        assert not [i for i in plain["items"] if i.get("window") == "Backglass"], plain  # its B2S draws the backglass
        cov = rows["Covered"]
        codes = {i["id"] for i in cov["items"] if i["level"] == "problem"}
        assert {"medialoop:Backglass:covered", "medialoop:Backglass:time"} <= codes and cov["status"] == "problem", cov
        # a table Popper lists: every type compared, one line for each that only one side has, one for what neither has
        import sqlite3

        con = sqlite3.connect(pinup / "PUPDatabase.db")
        con.execute("CREATE TABLE Emulators (EMUID INTEGER, EmuName TEXT, DirMedia TEXT)")
        con.execute("CREATE TABLE Games (GameFileName TEXT, GameName TEXT, EMUID INTEGER)")
        con.execute("INSERT INTO Emulators VALUES (1, 'Visual Pinball X 10.9', ?)", (str(pinup / "POPMedia" / "Visual Pinball X"),))
        con.execute("INSERT INTO Games VALUES ('Listed\\\\Listed.vpx', 'Listed Game', 1)")
        con.commit()
        con.close()
        table("Listed", medias=("(Wheel) Listed.png", "(Playfield) Listed.mp4"))
        (pinup / "POPMedia" / "Visual Pinball X" / "Menu").mkdir(parents=True, exist_ok=True)
        (pinup / "POPMedia" / "Visual Pinball X" / "Menu" / "Listed Game.mp4").write_bytes(b"x")
        (pinup / "POPMedia" / "Visual Pinball X" / "PlayField").mkdir(parents=True, exist_ok=True)
        (pinup / "POPMedia" / "Visual Pinball X" / "PlayField" / "Listed Game.mp4").write_bytes(b"x")
        listed = {i["id"]: i for i in check(tables, str(root), pinup, {}, only="Listed")[0]["items"] if i["kind"] == "medias"}
        assert listed["medias:ScoreView:vpx"]["copy_to"] == "vpx" and listed["medias:ScoreView:vpx"]["text"].startswith("ScoreView: 10.9 has none; Popper has Menu"), listed
        assert listed["medias:Wheel:popper"]["copy_to"] == "popper" and "Popper has none; 10.9 has (Wheel) Listed.png" in listed["medias:Wheel:popper"]["text"], listed
        assert "medias:Playfield:vpx" not in listed and "medias:Playfield:popper" not in listed, listed  # both sides have it
        none = [i for i in listed.values() if i["id"].startswith("medias:none:")]
        assert len(none) == 1 and none[0]["editor"] and "Topper" in none[0]["text"] and "Wheel" not in none[0]["text"], listed
        # marked fine: the review items no longer count, and the row is healthy
        marks = {"Plain": [i["id"] for i in plain["items"]]}
        again = check(tables, str(root), pinup, marks, only="Plain")
        assert len(again) == 1 and again[0]["status"] == "healthy" and all(i["fine"] for i in again[0]["items"]), again
        # a problem cannot be marked fine
        assert check(tables, str(root), pinup, {"Covered": [i["id"] for i in cov["items"]]}, only="Covered")[0]["status"] == "problem"
    print("fitter_tables self-test passed")


if __name__ == "__main__":
    self_test()
