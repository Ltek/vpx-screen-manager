#!/usr/bin/env python3
"""VPX Screen Manager: a backglass's own FullDMD art (``<DMDImage>`` in the ``.directb2s``) as a place for the DMD.

VPX 10.9's B2S plugin draws that picture over the whole DMD screen and puts the live DMD where the file has a
``<DMD Target="ScoreView">`` entry (build 7447 or newer).  The picture is measured like any FullDMD media; Apply writes
the entry and puts B2S first on the DMD screen in the table's ``.ini``.  Standard library only.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re
from pathlib import Path

import vpx109_b2sart as b2sart

CACHE = Path(__file__).resolve().parent / "dmd-fitter-b2s"  # the pictures taken out of backglass files
_IMG = re.compile(rb'<DMDImage\b[^>]*\bValue\s*=\s*"([^"]*)"', re.IGNORECASE)
_ENTITY = re.compile(rb"&#x?[0-9A-Fa-f]+;")  # line breaks inside the value
_RECT = {k: re.compile(rb'\b%s\s*=\s*["\'](-?\d+)' % k.encode()) for k in ("X", "Y", "W", "H")}


def backglass(folder: Path) -> Path | None:
    """The table's .directb2s (named like its .vpx) when it has FullDMD art with an empty DMD window."""
    for vpx in sorted(folder.glob("*.vpx")):
        b2s = vpx.with_suffix(".directb2s")
        if b2s.is_file() and b2sart.inspect(b2s)["frame"]:
            return b2s
    return None


def file(folder: Path) -> Path | None:
    """The table's ``.directb2s`` (named like its ``.vpx``), whatever it holds."""
    for vpx in sorted(folder.glob("*.vpx")):
        b2s = vpx.with_suffix(".directb2s")
        if b2s.is_file():
            return b2s
    return None


_BG = re.compile(rb'<(BackglassOnImage|BackglassImage|BackglassOffImage)\b[^>]*?\bValue\s*=\s*"([^"]*)"', re.IGNORECASE)
_BG_ORDER = ("backglassonimage", "backglassimage", "backglassoffimage")  # the lit picture first
_MAGIC = ((bytes([0x89]) + b"PNG", ".png"), (bytes([0xFF, 0xD8, 0xFF]), ".jpg"), (b"GIF8", ".gif"), (b"BM", ".bmp"))


_MADE: dict[tuple[str, int, int, str], Path | None] = {}  # (file, size, time, cache) -> the picture taken out of it


def backglass_picture(folder: Path, cache: Path = CACHE) -> Path | None:
    """The backglass picture inside the table's ``.directb2s`` as a file (lit picture first), or None."""
    b2s = file(folder)
    if b2s is None:
        return None
    st = b2s.stat()
    key = (str(b2s), st.st_size, st.st_mtime_ns, str(cache))
    if key in _MADE and (_MADE[key] is None or _MADE[key].is_file()):
        return _MADE[key]
    _MADE[key] = _backglass_picture(folder, b2s, cache)
    return _MADE[key]


def _backglass_picture(folder: Path, b2s: Path, cache: Path) -> Path | None:
    found: dict[str, bytes] = {}
    for m in _BG.finditer(b2s.read_bytes()):
        found.setdefault(m.group(1).decode("ascii").casefold(), m.group(2))
    for name in _BG_ORDER:
        if name not in found:
            continue
        try:
            data = base64.b64decode(re.sub(rb"[^A-Za-z0-9+/=]", b"", _ENTITY.sub(b"", found[name])))
        except (ValueError, binascii.Error):
            continue
        ext = next((e for magic, e in _MAGIC if data.startswith(magic)), "")
        if not ext:
            continue
        tag = hashlib.sha1(str(folder).encode("utf-8", errors="replace")).hexdigest()[:8]
        out = cache / f"{folder.name} [{tag}] backglass{ext}"
        if not out.is_file() or out.read_bytes() != data:
            cache.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
        return out
    return None


def picture(folder: Path, cache: Path = CACHE) -> Path | None:
    """The art as a picture file; written again only when the picture itself changed (not when the DMD entry did)."""
    b2s = backglass(folder)
    if b2s is None:
        return None
    m = _IMG.search(b2s.read_bytes())
    if not m:
        return None
    try:
        data = base64.b64decode(re.sub(rb"[^A-Za-z0-9+/=]", b"", _ENTITY.sub(b"", m.group(1))))
    except (ValueError, binascii.Error):
        return None
    tag = hashlib.sha1(str(folder).encode("utf-8", errors="replace")).hexdigest()[:8]
    out = cache / f"{folder.name} [{tag}]{'.png' if data[:4] == bytes([0x89]) + b'PNG' else '.jpg'}"
    if not out.is_file() or out.read_bytes() != data:
        cache.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return out


def entry(data: bytes) -> list[int] | None:
    """The ScoreView DMD rectangle in the file, in the picture's pixels."""
    m = b2sart._SV_DMD.search(data)
    if not m:
        return None
    values = [p.search(m.group(0)) for p in _RECT.values()]
    return [int(v.group(1)) for v in values] if all(values) else None


def to_screen(rect: list[int], size: tuple[int, int], screen: tuple[int, int]) -> list[int]:
    fx, fy = screen[0] / size[0], screen[1] / size[1]
    return [round(rect[0] * fx), round(rect[1] * fy), round(rect[2] * fx), round(rect[3] * fy)]


def to_picture(rect: list[int], size: tuple[int, int], screen: tuple[int, int]) -> list[int]:
    return to_screen(rect, screen, size)


def current(folder: Path, screen: tuple[int, int]) -> list[int] | None:
    """Where the backglass puts the DMD now, in DMD screen pixels."""
    b2s = backglass(folder)
    if b2s is None:
        return None
    rect = entry(b2s.read_bytes())
    size = b2sart.inspect(b2s)["size"]
    return to_screen(rect, size, screen) if rect and size else None


def with_dmd(data: bytes, rect: list[int], size: tuple[int, int], screen: tuple[int, int]) -> bytes:
    return b2sart.with_entry(data, tuple(to_picture(rect, size, screen)))  # type: ignore[arg-type]


def without_dmd(data: bytes) -> bytes:
    return b2sart._SV_DMD.sub(b"", data)


def self_test() -> None:
    import tempfile

    png = bytes([0x89]) + b"PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + (1920).to_bytes(4, "big") + (1080).to_bytes(4, "big") + b"x" * 40
    code = base64.b64encode(png)
    data = (b'<DirectB2SData>\r\n  <Images><DMDImage Value="' + code[:44] + b"&#xD;&#xA;" + code[44:] + b'"/></Images>\r\n</DirectB2SData>')
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "T"
        d.mkdir()
        (d / "T.vpx").write_bytes(b"x")
        (d / "T.directb2s").write_bytes(data)
        pic = picture(d, Path(td) / "cache")
        assert pic is not None and pic.read_bytes() == png and pic.suffix == ".png", pic
        assert current(d, (1280, 720)) is None
        new = with_dmd(data, [100, 400, 1080, 280], (1920, 1080), (1280, 720))
        (d / "T.directb2s").write_bytes(new)
        assert entry(new) == [150, 600, 1620, 420] and current(d, (1280, 720)) == [100, 400, 1080, 280], entry(new)
        before = pic.stat().st_mtime_ns
        assert picture(d, Path(td) / "cache").stat().st_mtime_ns == before  # the picture did not change
        assert entry(without_dmd(new)) is None
        # the backglass picture: the lit one first, in any of the formats B2S files hold
        off, on = base64.b64encode(b"\xff\xd8\xff\xe0" + b"o" * 20), base64.b64encode(png)
        (d / "T.directb2s").write_bytes(b'<DirectB2SData><Images><BackglassOffImage Value="' + off + b'"/><BackglassOnImage Value="' + on[:40]
                                        + b"&#xD;&#xA;" + on[40:] + b'"/></Images></DirectB2SData>')
        got = backglass_picture(d, Path(td) / "cache")
        assert got is not None and got.suffix == ".png" and got.read_bytes() == png and file(d) == d / "T.directb2s", got
        (d / "T.directb2s").write_bytes(b'<DirectB2SData><Images><BackglassOffImage Value="' + off + b'"/></Images></DirectB2SData>')
        assert backglass_picture(d, Path(td) / "cache").suffix == ".jpg"
        (d / "T.directb2s").write_bytes(b"<DirectB2SData></DirectB2SData>")
        assert backglass_picture(d, Path(td) / "cache") is None
        (d / "T.directb2s").unlink()
        assert file(d) is None and backglass_picture(d, Path(td) / "cache") is None
    print("fitter_b2s self-test passed")
