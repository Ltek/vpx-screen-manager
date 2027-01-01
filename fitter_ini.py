#!/usr/bin/env python3
"""VPX .ini files: read them, change single lines, and remember each change so it alone can be undone.

A change to a table is recorded in ``<table folder>\\vpxwiz-backup\\screen-manager.json`` as the keys it touched
(old and new value).  Undo puts back only those, and only where the value is still the one written, so a later change
by you, by VPX or by another part of the app stays.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

BACKUP_DIR = "vpxwiz-backup"
JOURNAL = "screen-manager.json"
_BOM = b"\xef\xbb\xbf"


def parse(data: bytes) -> dict[str, dict[str, tuple[str, str, str]]]:
    """``{section (lower): {key (lower): (Section, Key, value)}}``; keys with an empty value are kept."""
    out: dict[str, dict[str, tuple[str, str, str]]] = {}
    section = ""
    for line in data.decode("utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("["):
            section = line.strip("[]")
        elif "=" in line and not line.startswith((";", "#")):
            k, v = line.split("=", 1)
            out.setdefault(section.casefold(), {})[k.strip().casefold()] = (section, k.strip(), v.strip())
    return out


def write(path: Path, data: bytes) -> None:
    """Write a new file and move it over the old one, so a hardlinked 10.8 copy is replaced, not edited."""
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".new")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def edit(path: Path, changes: dict[str, dict[str, str | None]]) -> None:
    """Set (or with None, remove) keys; every other line, the line endings and a BOM stay as they are."""
    old = path.read_bytes() if path.is_file() else b""
    bom = old.startswith(_BOM)
    old = old[3:] if bom else old
    eol = b"\n" if old and b"\r\n" not in old else b"\r\n"
    lines = old.split(eol) if old else []
    if lines and not lines[-1]:
        lines.pop()

    def bounds(section: str) -> tuple[int, int] | None:
        head = f"[{section}]".lower().encode()
        start = next((i for i, x in enumerate(lines) if x.strip().lower() == head), None)
        if start is None:
            return None
        return start, next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith(b"[")), len(lines))

    def name(line: bytes) -> bytes:
        return line.split(b"=")[0].strip().lower()

    for section, values in changes.items():
        for key, value in values.items():
            b = bounds(section)
            at = None if b is None else next((i for i in range(b[0] + 1, b[1]) if name(lines[i]) == key.lower().encode()), None)
            if value is None:
                if at is not None:
                    del lines[at]
                continue
            line = f"{key} = {value}".encode()
            if at is not None:
                lines[at] = line
                continue
            if b is None:
                lines += ([b""] if lines else []) + [f"[{section}]".encode()]
                b = (len(lines) - 1, len(lines))
            start, end = b
            while end - 1 > start and not lines[end - 1].strip():
                end -= 1  # keep the blank line before the next section where it is
            lines.insert(end, line)
    write(path, (_BOM if bom else b"") + (eol.join(lines) + eol if lines else b""))


def empty(path: Path) -> bool:
    """Nothing in it but section headers, comments and blank lines."""
    return not parse(path.read_bytes())


# --------------------------------------------------------------------------- the journal

def history(folder: Path) -> list[dict[str, Any]]:
    try:
        data = json.loads((folder / BACKUP_DIR / JOURNAL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


def _save(folder: Path, entries: list[dict[str, Any]]) -> None:
    (folder / BACKUP_DIR).mkdir(exist_ok=True)
    (folder / BACKUP_DIR / JOURNAL).write_text(json.dumps(entries[-30:], indent=1), encoding="utf-8")


def snapshot(files: list[Path]) -> dict[Path, bytes | None]:
    return {p: p.read_bytes() if p.is_file() else None for p in files}


def _rel(folder: Path, path: Path) -> str:
    """A path as the journal keeps it: relative to the table's folder, or the whole path for a file elsewhere (Popper's media)."""
    try:
        return path.relative_to(folder).as_posix()
    except ValueError:
        return path.as_posix()


def record(folder: Path, what: str, before: dict[Path, bytes | None],
           pups: list[tuple[Path, list[int], list[int]]] = (), made: list[Path] = (), replaced: list[tuple[Path, Path]] = ()) -> bool:
    """Write down what differs from ``before`` (a ``snapshot``); False when nothing did."""
    files = []
    for path, old in before.items():
        a, b = parse(old or b""), parse(path.read_bytes() if path.is_file() else b"")
        keys = []
        for sec in sorted(set(a) | set(b)):
            for key in sorted(set(a.get(sec, {})) | set(b.get(sec, {}))):
                was, now = a.get(sec, {}).get(key), b.get(sec, {}).get(key)
                if (was and was[2]) != (now and now[2]) or (was is None) != (now is None):
                    shown = now or was
                    keys.append([shown[0], shown[1], None if was is None else was[2], None if now is None else now[2]])
        if keys:
            files.append({"file": path.relative_to(folder).as_posix(), "created": old is None, "keys": keys})
    moved = [{"file": p.relative_to(folder).as_posix(), "old": o, "new": n} for p, o, n in pups if o != n]
    new = [{"file": _rel(folder, p), "size": p.stat().st_size} for p in made if p.is_file()]
    swapped = [{"file": _rel(folder, p), "backup": _rel(folder, b), "size": p.stat().st_size} for p, b in replaced]
    if not files and not moved and not new and not swapped:
        return False
    _save(folder, history(folder) + [{"at": datetime.now().strftime("%Y-%m-%d %H:%M"), "what": what, "files": files, "pups": moved, "made": new, "replaced": swapped}])
    return True


def undo(folder: Path, read_pup: Callable[[Path], list[int] | None] | None = None,
         set_pup: Callable[[bytes, list[int]], bytes] | None = None) -> str:
    """Undo the table's last recorded change; says what was done."""
    entries = history(folder)
    if not entries:
        raise ValueError("There is nothing to undo for this table.")
    entry = entries.pop()
    kept = []
    for f in entry["files"]:
        path = folder / f["file"]
        now = parse(path.read_bytes() if path.is_file() else b"")
        back: dict[str, dict[str, str | None]] = {}
        for section, key, was, new in f["keys"]:
            have = now.get(section.casefold(), {}).get(key.casefold())
            if (None if have is None else have[2]) != new:
                kept.append(key)
                continue
            back.setdefault(section, {})[key] = was
        if back:
            edit(path, back)
        if f["created"] and path.is_file() and empty(path):
            path.unlink()
    for p in entry.get("pups", []):
        path = folder / p["file"]
        if read_pup and set_pup and path.is_file():
            if read_pup(path) == p["new"]:
                write(path, set_pup(path.read_bytes(), p["old"]))
            else:
                kept.append(path.name)
    for r in entry.get("replaced", []):
        path, backup = folder / r["file"], folder / r["backup"]
        if backup.is_file() and (not path.is_file() or path.stat().st_size == r["size"]):
            write(path, backup.read_bytes())
        else:
            kept.append(path.name)
    for m in entry.get("made", []):
        path = folder / m["file"]
        if path.is_file() and path.stat().st_size == m["size"]:
            path.unlink()
        elif path.is_file():
            kept.append(path.name)
    _save(folder, entries)
    text = f"Undone: {entry['what']} ({entry['at']})."
    return text + (f" Changed since, so left as it is: {', '.join(sorted(set(kept)))}." if kept else "")


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        ini = d / "t.ini"
        ini.write_bytes(_BOM + b"[Player]\r\nx = 1\r\n\r\n[Backglass]\r\nBackglassDisplay = 1\r\n")
        before = snapshot([ini, d / "new.ini"])
        edit(ini, {"Backglass": {"BackglassDisplay": "B [0, 0]", "BackglassOutput": "1"}, "Player": {"x": None}})
        edit(d / "new.ini", {"ScoreView": {"ScoreViewOutput": "1"}})
        assert ini.read_bytes() == _BOM + b"[Player]\r\n\r\n[Backglass]\r\nBackglassDisplay = B [0, 0]\r\nBackglassOutput = 1\r\n", ini.read_bytes()
        assert record(d, "test", before) and not record(d, "nothing", snapshot([ini]))
        edit(ini, {"Backglass": {"BackglassOutput": "0"}, "Other": {"y": "2"}})  # changed after the app wrote it
        said = undo(d)
        text = ini.read_bytes()
        assert b"BackglassDisplay = 1\r\n" in text and b"x = 1" in text and b"BackglassOutput = 0" in text and b"y = 2" in text, text
        assert "BackglassOutput" in said and not (d / "new.ini").exists() and not history(d), said
        try:
            undo(d)
        except ValueError:
            pass
        else:
            raise AssertionError("undid nothing")
    print("fitter_ini self-test passed")
