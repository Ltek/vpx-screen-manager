#!/usr/bin/env python3
"""VPX DMD Fitter: the MediaLoop plugin (Ltek/vpx-medialoop), which draws the DMD where the fitter says.

Installed version, the newest one on its ``release-files`` branch, install / update (the old copy is kept in
``<VPX>\\_previous``), and the two ``VPinballX.ini`` settings without which the fitted positions are ignored.
The install is the VPX Migration Wizard's, so both do the same.  Standard library only (Python 3.9+).
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

REPO = "Ltek/vpx-medialoop"
FILES_API = f"https://api.github.com/repos/{REPO}/contents/?ref=release-files"
RAW = f"https://raw.githubusercontent.com/{REPO}/release-files/"
_ZIP_RE = re.compile(r"^vpx-medialoop-(\d{4}\.\d{2}\.\d{2}\.\d+)\.zip$", re.I)
_DLL_VER = re.compile(rb"VPX MediaLoop (\d{4}\.\d{2}\.\d{2}\.\d+) loaded")
PRIORITY = 35  # above Nixie (30), below a PuP pack
NIXIE = 30


def _key(version: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", version or "")]


def _find(folder: Path, name: str) -> Path | None:
    """The entry in the folder with this name, in any letter case."""
    try:
        return next((p for p in folder.iterdir() if p.name.casefold() == name.casefold()), None)
    except OSError:
        return None


def vpx_root(tables: Path, given: str = "") -> Path | None:
    """The VPX 10.9 program folder: the one given, else the folder above Tables; None without a VPX program there."""
    root = Path(given) if given else tables.parent
    try:
        return root if any(root.glob("VPinballX*.exe")) else None
    except OSError:
        return None


def app_ini(root: Path) -> Path | None:
    """The settings file VPX reads: a Unified install's, else the one in %APPDATA%."""
    for ini in (root / "Settings" / "10.9" / "VPinballX.ini",
                Path(os.environ.get("APPDATA", "")) / "VPinballX" / "10.9" / "VPinballX.ini"):
        if ini.is_file():
            return ini
    return None


def plugin_info(root: Path) -> dict[str, Any]:
    """``{installed, version}`` of MediaLoop in VPX's plugins folder; the version built into the DLL wins."""
    plugins = _find(root, "plugins")
    folder = _find(plugins, "medialoop") if plugins else None
    dll = _find(folder, "plugin-medialoop64.dll") if folder else None
    cfg = _find(folder, "plugin.cfg") if folder else None
    if dll is None or cfg is None:
        return {"installed": False, "version": ""}
    built = _DLL_VER.search(dll.read_bytes())
    said = re.search(r'^\s*version\s*=\s*"?([^"\r\n]+)', cfg.read_text(encoding="utf-8", errors="replace"), re.M)
    return {"installed": True, "version": built.group(1).decode() if built else (said.group(1).strip() if said else "")}


def _get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "vpx-dmd-fitter"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed https GitHub URLs
        return resp.read()


def newest_online(get: Callable[[str], bytes] = _get) -> dict[str, str]:
    """``{name, version, url}`` of the newest plugin ZIP."""
    items = json.loads(get(FILES_API).decode("utf-8"))
    zips = [(m.group(1), it["name"]) for it in items if isinstance(it, dict) and (m := _ZIP_RE.match(str(it.get("name", ""))))]
    if not zips:
        raise ValueError(f"No MediaLoop ZIP found on {REPO}.")
    version, name = max(zips, key=lambda z: _key(z[0]))
    return {"name": name, "version": version, "url": RAW + name}


def settings_needed(ini: Path) -> dict[str, dict[str, str]]:
    """What is missing for MediaLoop to draw the DMD screen; empty when it is set up."""
    values: dict[str, dict[str, str]] = {}
    section = ""
    for line in ini.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("["):
            section = line.strip("[]").casefold()
        elif "=" in line and not line.startswith((";", "#")):
            k, v = line.split("=", 1)
            values.setdefault(section, {})[k.strip().casefold()] = v.strip()

    def number(key: str, default: int) -> int:
        try:
            return int(float(values.get("scoreview", {}).get(key, "")))
        except ValueError:
            return default

    out: dict[str, dict[str, str]] = {}
    if values.get("plugin.medialoop", {}).get("enable") != "1":
        out["Plugin.MediaLoop"] = {"Enable": "1"}
    nixie = number("priority.nixie", NIXIE)
    if number("priority.medialoop", 0) <= nixie:
        out["ScoreView"] = {"Priority.MediaLoop": str(max(PRIORITY, nixie + 5))}
    return out


def set_ini(path: Path, changes: dict[str, dict[str, str]]) -> str:
    """Set these keys, leaving every other line as it is; returns the backup's name."""
    old = path.read_bytes()
    saved = path.with_name(f"{path.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(path, saved)
    eol = b"\r\n" if b"\r\n" in old else b"\n"
    lines = old.split(eol)
    if lines and not lines[-1]:
        lines.pop()
    for section, values in changes.items():
        head = f"[{section}]".lower().encode()
        start = next((i for i, l in enumerate(lines) if l.strip().lstrip(b"\xef\xbb\xbf").lower() == head), None)
        if start is None:
            lines += [b"", f"[{section}]".encode()]
            start = len(lines) - 1
        end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith(b"[")), len(lines))
        while end - 1 > start and not lines[end - 1].strip():
            end -= 1  # keep the blank line before the next section where it is
        for key, value in values.items():
            line = f"{key} = {value}".encode()
            at = next((i for i in range(start + 1, end) if lines[i].split(b"=")[0].strip().lower() == key.lower().encode()), None)
            if at is None:
                lines.insert(end, line)
                end += 1
            else:
                lines[at] = line
    path.write_bytes(eol.join(lines) + eol)
    return saved.name


def vpx_running() -> bool:
    if os.name != "nt":
        return False
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=30,
                             check=False, creationflags=0x08000000).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return any(line.lower().startswith('"vpinballx') for line in out.splitlines())


def status(tables: Path, given: str = "", get: Callable[[str], bytes] = _get) -> dict[str, Any]:
    """For the page: installed and newest version, and whether VPX is set to use it. Never raises."""
    out: dict[str, Any] = {"found": False, "installed": False, "version": "", "newest": "", "newer": False,
                           "setup": False, "text": ""}
    root = vpx_root(tables, given)
    if root is None:
        out["text"] = "MediaLoop: the VPX 10.9 folder was not found above the Tables folder."
        return out
    try:
        out.update(found=True, **plugin_info(root))
        ini = app_ini(root)
        out["setup"] = bool(out["installed"] and ini and settings_needed(ini))
        out["newest"] = newest_online(get)["version"]
    except Exception as exc:  # noqa: BLE001 - offline, rate limit: said, not fatal
        out["text"] = f"MediaLoop: could not look for a newer version ({exc})."
        return out
    out["newer"] = not out["installed"] or _key(out["newest"]) > _key(out["version"])
    out["text"] = (f"MediaLoop {out['newest']} is available (installed: {out['version']})." if out["installed"] and out["newer"]
                   else "MediaLoop is not installed." if not out["installed"]
                   else f"MediaLoop {out['version']} is the newest.")
    return out


def install(root: Path, data: bytes) -> str:
    """Put a plugin ZIP into ``<VPX>\\plugins\\medialoop``; an existing copy is moved to ``<VPX>\\_previous`` (not
    inside plugins, where VPX would load it a second time)."""
    files: dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            parts = info.filename.replace("\\", "/").split("/")
            if not info.is_dir() and len(parts) == 2 and parts[0].casefold() == "medialoop" and parts[1] not in ("", ".", ".."):
                files[parts[1]] = z.read(info)
    cfg, dll = files.get("plugin.cfg"), files.get("plugin-medialoop64.dll")
    if not cfg or b'id = "MediaLoop"' not in cfg or not dll or dll[:2] != b"MZ":
        raise ValueError("The download is not a MediaLoop plugin; nothing was changed.")
    plugins = _find(root, "plugins")
    if plugins is None:
        raise ValueError(f"No plugins folder in {root}.")
    dest = _find(plugins, "medialoop") or plugins / "medialoop"
    moved = ""
    if dest.exists():
        previous = root / "_previous"
        previous.mkdir(exist_ok=True)
        moved = str(previous / f"medialoop-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        shutil.move(str(dest), moved)
    dest.mkdir(parents=True)
    for name, blob in files.items():
        (dest / name).write_bytes(blob)
    return f"MediaLoop {plugin_info(root)['version']} installed." + (f" The old copy is in {moved}." if moved else "")


def update(tables: Path, given: str = "", get: Callable[[str], bytes] = _get) -> str:
    root = vpx_root(tables, given)
    if root is None:
        raise ValueError("The VPX 10.9 folder was not found above the Tables folder.")
    if vpx_running():
        raise ValueError("Close Visual Pinball X first.")
    info = newest_online(get)
    message = install(root, get(info["url"]))
    ini = app_ini(root)
    if ini and settings_needed(ini):
        message += " Press Set up MediaLoop to switch it on."
    return message


def setup(tables: Path, given: str = "") -> str:
    """Switch the plugin on and rank it above Nixie in VPinballX.ini (backed up first)."""
    root = vpx_root(tables, given)
    ini = app_ini(root) if root else None
    if ini is None:
        raise ValueError("VPinballX.ini was not found: start VPX 10.9 once and quit it.")
    if vpx_running():
        raise ValueError("Close Visual Pinball X first: it writes its settings when it quits.")
    changes = settings_needed(ini)
    if not changes:
        return "MediaLoop is already set up."
    saved = set_ini(ini, changes)
    return "Set " + "; ".join(f"[{s}] " + ", ".join(f"{k} = {v}" for k, v in kv.items()) for s, kv in changes.items()) + \
        f" in {ini.name} (backup {saved})."


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "VPX"
        (root / "plugins").mkdir(parents=True)
        (root / "Tables").mkdir()
        (root / "Settings" / "10.9").mkdir(parents=True)
        (root / "VPinballX_BGFX64.exe").write_bytes(b"x")
        ini = root / "Settings" / "10.9" / "VPinballX.ini"
        ini.write_bytes(b"[ScoreView]\r\nPriority.Nixie = 30\r\nScoreViewWidth = 1280\r\n")

        def release(version: str) -> Callable[[str], bytes]:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("medialoop/plugin.cfg", f'id = "MediaLoop"\nversion = "{version}"\n')
                z.writestr("medialoop/plugin-medialoop64.dll", f"MZ VPX MediaLoop {version} loaded")
            listing = json.dumps([{"name": f"vpx-medialoop-{version}.zip"}, {"name": "vpx-medialoop-latest.zip"}]).encode()
            return lambda url: listing if url == FILES_API else buf.getvalue()

        tables = root / "Tables"
        first = status(tables, get=release("2026.12.23.7"))
        assert first["newer"] and not first["installed"], first
        update(tables, get=release("2026.12.23.7"))
        newer = status(tables, get=release("2026.12.26.8"))
        assert newer["newer"] and newer["setup"] and newer["version"] == "2026.12.23.7", newer
        assert "2026.12.26.8 installed" in update(tables, get=release("2026.12.26.8"))
        assert len(list((root / "_previous").iterdir())) == 1
        assert "Priority.MediaLoop = 35" in setup(tables)
        text = ini.read_bytes()
        assert b"Enable = 1" in text and b"ScoreViewWidth = 1280\r\n" in text, text
        done = status(tables, get=release("2026.12.26.8"))
        assert not done["newer"] and not done["setup"], done
        offline = status(tables, get=lambda url: (_ for _ in ()).throw(OSError("offline")))
        assert "could not look" in offline["text"] and offline["installed"], offline
    print("fitter_medialoop self-test passed")
