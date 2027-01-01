import re
import unicodedata
from dataclasses import dataclass, field

# Invisible characters attackers use to split words: zero-width, joiners, BOM
_ZERO_WIDTH = {ord(c): None for c in "\u200b\u200c\u200d\u2060\ufeff"}
# Bidirectional text controls (can hide or reorder text)
_BIDI = {c: None for c in list(range(0x202A, 0x202F)) + list(range(0x2066, 0x206A))}
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass
class NormalizedText:
    original: str                 # untouched, kept as evidence
    normalized: str               # cleaned copy used by detectors
    flags: list[str] = field(default_factory=list)   # what we had to fix


def normalize(text: str) -> NormalizedText:
    flags: list[str] = []
    t = unicodedata.normalize("NFKC", text)           # e.g. fullwidth 'Ａ' -> 'A'
    if t != text:
        flags.append("unicode_compat_mapped")

    u = t.translate(_ZERO_WIDTH)
    if u != t:
        flags.append("zero_width_found")
    t = u

    u = t.translate(_BIDI)
    if u != t:
        flags.append("bidi_control_found")
    t = u

    u = _CONTROL.sub("", t)
    if u != t:
        flags.append("control_chars_found")
    t = u

    t = re.sub(r"\s+", " ", t).strip().casefold()     # one space, lowercase
    return NormalizedText(original=text, normalized=t, flags=flags)