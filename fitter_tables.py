"""Inspect (the first tab): one row per table with its status, from everything the app checks, so the tables that need a fix or
a look come first.

Each table gets items of two kinds, each a **problem** (something does not work as set):

* ``screens``: the screen and layout health checks (fitter_health), most with a Fix
* ``medialoop``: MediaLoop set for a window where it would not show (a missing file, a run time it would not read,
  something else drawing the window, MediaLoop switched off)

What a table's media lacks is checked for the front end chosen on the page (fitter_guide) and shown with these rows.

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

KINDS = {"screens": "Screens and layout", "medialoop": "MediaLoop"}  # media: fitter_guide, for the front end chosen on the page
STATUSES = ("problem", "review", "healthy")
WINDOW_NAMES = {"Backglass": "Backglass", "ScoreView": "ScoreView (DMD / FullDMD)", "Topper": "Topper"}


def _id(*parts: str) -> str:
    return ":".join(parts[:-1] + (hashlib.sha1(parts[-1].encode()).hexdigest()[:10],)) if len(parts) > 2 else ":".join(parts)


def medialoop_items(tables: Path, folder: Path, root: str, popper: media.Popper | None,
                    settings: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    info = loop.read(tables, folder, root, popper)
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
    folders = [p for p in core.table_folders(tables, []) if any(p.glob("*.vpx")) and (not only or p.name == only)]
    issues: dict[str, list[dict[str, Any]]] = {}
    # two passes over the tables (the screen checks, then each row): the count shown is half of each, so it runs once
    # from 1 to the number of tables with a .vpx
    total = len(folders)
    step = None if progress is None else (lambda n, of, name: progress(min(total, (min(n, of) * total // max(of, 1) + 1) // 2), total, name))
    for h in health.check(tables, root, only, pinup, progress=step):
        issues.setdefault(h["table"], []).append(h)
    out = []
    for n, folder in enumerate(folders, 1):
        if progress is not None:
            progress((total + n) // 2, total, folder.name)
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
        assert plain["status"] == "healthy" and not plain["items"], plain  # media gaps are the front end's check, not items here
        cov = rows["Covered"]
        codes = {i["id"] for i in cov["items"] if i["level"] == "problem"}
        assert {"medialoop:Backglass:covered", "medialoop:Backglass:time"} <= codes and cov["status"] == "problem", cov
        # a problem cannot be marked fine
        assert check(tables, str(root), pinup, {"Covered": [i["id"] for i in cov["items"]]}, only="Covered")[0]["status"] == "problem"
    print("fitter_tables self-test passed")


if __name__ == "__main__":
    self_test()
