import base64
import re
from urllib.parse import unquote

_B64 = re.compile(r"[A-Za-z0-9+/]{16,}={0,2}")
_HEX = re.compile(r"\b(?:[0-9a-fA-F]{2}){8,}\b")
_PCT = re.compile(r"%[0-9a-fA-F]{2}")


def _readable(raw: bytes) -> str | None:
    """Return text only if bytes are valid, mostly printable UTF-8."""
    try:
        s = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if len(s) < 4:
        return None
    printable = sum(ch.isprintable() or ch.isspace() for ch in s)
    return s if printable / len(s) >= 0.95 else None


def _decode_once(text: str) -> list[str]:
    out: list[str] = []
    for m in _B64.finditer(text):
        s = m.group(0)
        s += "=" * (-len(s) % 4)
        try:
            dec = _readable(base64.b64decode(s, validate=True))
        except Exception:
            dec = None
        if dec:
            out.append(dec)
    for m in _HEX.finditer(text):
        try:
            dec = _readable(bytes.fromhex(m.group(0)))
        except ValueError:
            dec = None
        if dec:
            out.append(dec)
    if _PCT.search(text):
        dec = unquote(text)
        if dec != text:
            out.append(dec)
    return out


def find_decoded(text: str, max_depth: int = 2, max_chars: int = 10_000) -> list[str]:
    """Safely unwrap nested encodings. Never executes anything; only decodes text."""
    results: list[str] = []
    frontier = [text]
    for _ in range(max_depth):
        new: list[str] = []
        for t in frontier:
            for dec in _decode_once(t):
                if len(dec) <= max_chars and dec not in results and dec != text:
                    results.append(dec)
                    new.append(dec)
        frontier = new
        if not frontier:
            break
    return results