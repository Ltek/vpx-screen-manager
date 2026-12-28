#!/usr/bin/env python3
"""VPX Screen Manager: what VPX did the last time it ran a table, read from ``vpinball.log``.

Only what the log says: which monitor each window opened on, what MediaLoop reports about who drew a window, the
files a PuP pack could not find, and the plugins' own errors.  Standard library only.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

TAIL = 8 * 1024 * 1024
_START = re.compile(r"\[VPApp::InitInstance@\d+\] Settings file was loaded from ")
_TABLE = re.compile(r"\\Tables\\([^\\'\"]+)\\", re.I)
_WINDOW = re.compile(r"Window #(\d+) \((\d+)x(\d+)\) was created on display (.+? \[-?\d+, -?\d+\])")
_LOOP = re.compile(r"\[MediaLoop:\w+@\d+\] (Backglass|ScoreView|Topper) \| [^|]* \| (.+)$")
_EMPTY = re.compile(r"Playlist folder .*\\([^\\]+) is empty")
_PLAYFILE = re.compile(r"PlayFile not found(?: for playlist ([^:]+): (.+)|: screen=\{screenNum=\d+, screenDes=([^,]+),.*?folder=([^,]*),)")
_ERROR = re.compile(r" ERROR +\[[^\]]*\] \[((?:PUP|B2S|MediaLoop|VPMU|Nixie|DOF)[^\]]*)\] (.+)$")


def read_log(path: Path) -> str:
    try:
        with open(path, "rb") as f:
            f.seek(max(0, f.seek(0, 2) - TAIL))
            return f.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


def sessions(text: str) -> list[list[str]]:
    out: list[list[str]] = []
    for line in text.splitlines():
        if _START.search(line):
            out.append([])
        if out:
            out[-1].append(line)
    return out


def last_run(text: str, table: str) -> dict[str, Any] | None:
    """The newest session that ran a table from the folder ``table``; None when the log holds none."""
    for lines in reversed(sessions(text)):
        named = next((m.group(1) for line in lines if (m := _TABLE.search(line))), "")
        if named.casefold() != table.casefold():
            continue
        windows, drew, missing, empty, errors = [], {}, [], [], []
        sound = False
        for line in lines:
            if m := _WINDOW.search(line):
                windows.append({"width": int(m[2]), "height": int(m[3]), "display": m[4]})
            elif m := _LOOP.search(line):
                said = m[2].strip()
                if "not used" in said:
                    drew[m[1]] = "something with a higher priority than MediaLoop"
                elif "drawing this window" in said or said.startswith("shown by MediaLoop"):
                    drew[m[1]] = "MediaLoop"
            elif m := _PLAYFILE.search(line):
                item = f"{m[1]}: {m[2]}" if m[1] else f"{m[3]} screen, folder {m[4]}"
                if item not in missing:
                    missing.append(item)
            elif m := _EMPTY.search(line):
                empty.append(m[1])
            elif m := _ERROR.search(line):
                item = f"{m[1].split(':')[0]}: {m[2].strip()[:160]}"
                if item not in errors:
                    errors.append(item)
            if "sound device was not found" in line:
                sound = True
        return {"when": lines[0][:19], "windows": windows, "drew": drew, "missing": missing[:8], "missing_count": len(missing),
                "empty": empty[:8], "empty_count": len(empty), "errors": errors[:6], "sound": sound}
    return None


def self_test() -> None:
    head = "2026-12-27 15:00:0{} INFO  [Main] [VPApp::InitInstance@355] Settings file was loaded from C:\\v\\VPinballX.ini\n"
    text = (head.format(1) + "x [Settings::Load@184] Settings file was loaded from 'C:\\v\\Tables\\Batman\\Batman.ini'\n"
            "x [W] Window #1 (1920x1080) was created on display B HDMI [2560, 0] [1920x1080 60Hz]\n"
            "x INFO  [Main] [MediaLoop:StopAll@734] Backglass | Batman | not used: another renderer (higher Priority) drew this window\n"
            "x INFO  [12] [MediaLoop:OnRender@969] ScoreView | Batman | MediaLoop is now drawing this window\n"
            "x WARN  [Main] [PUP:PUP::PUPPlaylist::CreateFromCSV@117] Playlist folder C:\\v\\Tables\\Batman\\pupvideos\\b\\Idle is empty\n"
            "x ERROR [Main] [PUP:PUP::PUPTrigger::CreateFromCSV@204] PlayFile not found for playlist bats: a.m4v\n"
            "x ERROR [Main] [Texture::GetRawBitmap@1250] Corrupted file\n"
            + head.format(2) + "x 'C:\\v\\Tables\\Other\\Other.ini'\n")
    run = last_run(text, "batman")
    assert run and run["windows"] == [{"width": 1920, "height": 1080, "display": "B HDMI [2560, 0]"}], run
    assert run["drew"]["ScoreView"] == "MediaLoop" and "higher" in run["drew"]["Backglass"], run
    assert run["missing"] == ["bats: a.m4v"] and run["empty"] == ["Idle"] and not run["errors"], run
    assert last_run(text, "Nothing") is None
    print("fitter_lastrun self-test passed")
