#!/usr/bin/env python3
"""VPX Screen Manager: serving a media file to the page for a preview, and a still frame of a video the browser cannot play.

The page asks ``/media?t=<token>&p=<path>``.  Only a picture, video or sound file that lies under the Tables folder, Popper's media
folders, or the app's own picture folders is served; the path is resolved first, so ``..`` and links that lead elsewhere are
refused.  A ``Range`` request is answered with the bytes asked for, so a video can seek.  Standard library only.
"""

from __future__ import annotations

import hashlib
import subprocess
import threading
from pathlib import Path
from typing import Any, Iterator

import fitter_media as media

TYPES = {".png": "image/png", ".apng": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
         ".bmp": "image/bmp", ".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime",
         ".mkv": "video/x-matroska", ".avi": "video/x-msvideo", ".mpg": "video/mpeg", ".mpeg": "video/mpeg", ".wmv": "video/x-ms-wmv",
         ".flv": "video/x-flv", ".f4v": "video/mp4", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".wav": "audio/wav", ".flac": "audio/flac",
         ".m4a": "audio/mp4", ".wma": "audio/x-ms-wma"}
# what a browser plays itself: the page shows anything else as a still frame
BROWSER = {"image": {".png", ".apng", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}, "video": {".mp4", ".m4v", ".webm", ".mov"},
           "audio": {".mp3", ".ogg", ".wav", ".flac", ".m4a"}}
CHUNK = 256 * 1024
NO_WINDOW = 0x08000000


def kind(path: Path) -> str:
    """``image``, ``video`` or ``audio`` by the file's extension ("" for anything else)."""
    ext = path.suffix.casefold()
    return "image" if ext in media.IMAGES else "video" if ext in media.VIDEOS else "audio" if ext in media.AUDIO else ""


def resolve(text: str, roots: list[Path]) -> Path:
    """The file a path names, when it is a media file under one of ``roots``; else a ``ValueError`` the page shows."""
    if not text or "\0" in text:
        raise ValueError("No file.")
    try:
        path = Path(text).resolve()
        ok = path.is_file() and kind(path) != "" and any(r.resolve() in path.parents for r in roots if r)
    except (OSError, ValueError):
        ok = False
    if not ok:
        raise ValueError("That file cannot be shown here.")
    return path


def parse_range(header: str, size: int) -> tuple[int, int] | None | str:
    """``(first, last)`` of a single ``bytes=`` range, None when there is no usable header (send it all), ``"bad"`` when unsatisfiable."""
    h = (header or "").strip().casefold()
    if not h.startswith("bytes=") or "," in h:
        return None
    first, _, last = h[6:].partition("-")
    try:
        if first == "":  # the last N bytes
            n = int(last)
            if n <= 0:
                return "bad"
            return max(0, size - n), size - 1
        a = int(first)
        b = int(last) if last else size - 1
    except ValueError:
        return None
    if a >= size or a < 0 or b < a:
        return "bad"
    return a, min(b, size - 1)


def chunks(path: Path, first: int, last: int) -> Iterator[bytes]:
    with path.open("rb") as f:
        f.seek(first)
        left = last - first + 1
        while left > 0:
            data = f.read(min(CHUNK, left))
            if not data:
                break
            left -= len(data)
            yield data


def poster(src: Path, ffmpeg: str, cache: Path, width: int = 1280) -> Path:
    """A still frame of a video as a PNG in ``cache`` (made once per file and change); says what is missing when it cannot."""
    if not ffmpeg:
        raise ValueError("ffmpeg was not found, so this file cannot be previewed: set it under Setup.")
    st = src.stat()
    out = cache / (hashlib.sha1(f"{src}|{st.st_size}|{st.st_mtime_ns}|{width}".encode("utf-8", errors="replace")).hexdigest()[:20] + ".png")
    if out.is_file() and out.stat().st_size:
        return out
    cache.mkdir(parents=True, exist_ok=True)
    for seek in ("0",) if kind(src) == "image" else ("1", "0"):  # a clip shorter than a second has no frame at 1 s
        tmp = out.with_name(f"{out.stem}.{threading.get_ident()}.part.png")  # two requests for one file may run at once
        try:
            subprocess.run([ffmpeg, "-y", "-v", "error", "-ss", seek, "-i", str(src), "-frames:v", "1", "-vf", f"scale='min({width},iw)':-2", str(tmp)],
                           capture_output=True, stdin=subprocess.DEVNULL, timeout=60, creationflags=NO_WINDOW if hasattr(subprocess, "STARTUPINFO") else 0, check=False)
        except (OSError, subprocess.SubprocessError):
            break
        if tmp.is_file() and tmp.stat().st_size:
            tmp.replace(out)
            return out
        tmp.unlink(missing_ok=True)
    raise ValueError("ffmpeg could not make a picture from this file.")


def self_test() -> None:
    import os
    import tempfile

    assert parse_range("bytes=0-99", 1000) == (0, 99) and parse_range("bytes=900-", 1000) == (900, 999)
    assert parse_range("bytes=-100", 1000) == (900, 999) and parse_range("bytes=990-5000", 1000) == (990, 999)
    assert parse_range("bytes=1000-", 1000) == "bad" and parse_range("bytes=5-2", 1000) == "bad" and parse_range("bytes=-0", 1000) == "bad"
    assert parse_range("", 1000) is None and parse_range("bytes=0-1,5-6", 1000) is None and parse_range("bytes=a-b", 1000) is None
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "Tables"
        (root / "T" / "medias").mkdir(parents=True)
        other = Path(td) / "elsewhere"
        other.mkdir()
        good = root / "T" / "medias" / "(Wheel) T.png"
        good.write_bytes(b"0123456789")
        (root / "T" / "T.vpx").write_bytes(b"x")
        (other / "secret.png").write_bytes(b"s")
        (other / "notes.txt").write_bytes(b"s")
        assert resolve(str(good), [root]) == good.resolve()
        for bad in ("", str(root / "T" / "T.vpx"), str(other / "secret.png"), str(root / "T" / ".." / ".." / "elsewhere" / "secret.png"),
                    str(root / "missing.png"), str(root), str(other / "notes.txt")):
            try:
                resolve(bad, [root])
            except ValueError:
                continue
            raise AssertionError(bad)
        try:  # a link inside the folder that leads out of it
            os.symlink(other / "secret.png", root / "T" / "link.png")
        except (OSError, NotImplementedError):
            pass
        else:
            try:
                resolve(str(root / "T" / "link.png"), [root])
            except ValueError:
                pass
            else:
                raise AssertionError("link")
        assert b"".join(chunks(good, 2, 5)) == b"2345" and b"".join(chunks(good, 0, 9)) == b"0123456789"
        assert kind(good) == "image" and kind(Path("a.MP4")) == "video" and kind(Path("a.flac")) == "audio" and kind(Path("a.txt")) == ""
        # a poster: made once, then reused; a missing ffmpeg says so
        try:
            poster(good, "", Path(td) / "c")
        except ValueError as exc:
            assert "ffmpeg was not found" in str(exc)
        else:
            raise AssertionError("no ffmpeg")
        if os.name != "nt":
            fake = Path(td) / "ffmpeg"
            fake.write_text('#!/bin/sh\nfor a; do last="$a"; done\necho frame > "$last"\n')
            fake.chmod(0o755)
            p1 = poster(good, str(fake), Path(td) / "c")
            assert p1.is_file() and p1.suffix == ".png", p1
            fake.unlink()
            assert poster(good, str(fake), Path(td) / "c") == p1  # cached: ffmpeg is not needed again
    print("fitter_serve self-test passed")


if __name__ == "__main__":
    self_test()
