"""Katman türü algılama ve dosya yükleme."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from .excellon import ExcellonFile, looks_like_excellon, parse_excellon
from .gerber import GerberLayer, looks_like_gerber, parse_gerber

# Katman türleri (çizim sırası: alttan üste)
LAYER_ORDER = [
    "silk_bot", "paste_bot", "mask_bot", "cu_bot", "cu_in", "cu_top",
    "mask_top", "paste_top", "silk_top", "outline", "drill", "other",
]

DEFAULT_COLORS = {
    "cu_top": "#E5534B",
    "cu_bot": "#4C8DF6",
    "cu_in": "#D29922",
    "mask_top": "#B07CE8",
    "mask_bot": "#2FB8A6",
    "silk_top": "#F5F5F5",
    "silk_bot": "#E8C547",
    "paste_top": "#9A9A9A",
    "paste_bot": "#6B6B6B",
    "outline": "#C6F135",
    "drill": "#FFFFFF",
    "other": "#8B949E",
}

DEFAULT_OPACITY = {
    "cu_top": 0.85, "cu_bot": 0.80, "cu_in": 0.6, "mask_top": 0.35, "mask_bot": 0.35,
    "silk_top": 0.95, "silk_bot": 0.9, "paste_top": 0.6, "paste_bot": 0.6,
    "outline": 1.0, "drill": 1.0, "other": 0.7,
}

# KiCad dosya adı son ekleri ve Protel uzantıları
_NAME_RULES: list[tuple[str, str]] = [
    (r"[-_.]F[_.]Cu\b", "cu_top"), (r"[-_.]B[_.]Cu\b", "cu_bot"), (r"[-_.]In\d+[_.]Cu\b", "cu_in"),
    (r"[-_.]F[_.]Mask\b", "mask_top"), (r"[-_.]B[_.]Mask\b", "mask_bot"),
    (r"[-_.]F[_.]Silk(?:S|screen)\b", "silk_top"), (r"[-_.]B[_.]Silk(?:S|screen)\b", "silk_bot"),
    (r"[-_.]F[_.]Paste\b", "paste_top"), (r"[-_.]B[_.]Paste\b", "paste_bot"),
    (r"[-_.]Edge[_.]Cuts\b", "outline"),
]
_EXT_RULES = {
    ".gtl": "cu_top", ".gbl": "cu_bot", ".gts": "mask_top", ".gbs": "mask_bot",
    ".gto": "silk_top", ".gbo": "silk_bot", ".gtp": "paste_top", ".gbp": "paste_bot",
    ".gm1": "outline", ".gko": "outline", ".gml": "outline", ".drl": "drill", ".xln": "drill",
    ".exc": "drill", ".drd": "drill",
}
GERBER_EXTS = {".gbr", ".ger", ".pho", ".art", ".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo",
               ".gtp", ".gbp", ".gm1", ".gko", ".gml"} | {f".g{i}" for i in range(1, 31)}
DRILL_EXTS = {".drl", ".xln", ".exc", ".drd", ".txt", ".nc"}


def classify_by_function(ff: str) -> str | None:
    """%TF.FileFunction değerinden katman türü."""
    if not ff:
        return None
    parts = [p.strip().lower() for p in ff.split(",")]
    kind = parts[0]
    side = parts[-1] if len(parts) > 1 else ""
    if kind == "copper":
        if "top" in parts:
            return "cu_top"
        if "bot" in parts:
            return "cu_bot"
        return "cu_in"
    if kind == "soldermask":
        return "mask_top" if side == "top" else "mask_bot"
    if kind == "legend":
        return "silk_top" if side == "top" else "silk_bot"
    if kind == "paste":
        return "paste_top" if side == "top" else "paste_bot"
    if kind == "profile":
        return "outline"
    if kind in ("plated", "nonplated"):
        return "drill"
    return None


def classify_by_name(filename: str) -> str | None:
    base = os.path.basename(filename)
    stem, ext = os.path.splitext(base)
    for pat, kind in _NAME_RULES:
        if re.search(pat, stem, re.I) or re.search(pat, base, re.I):
            return kind
    low = ext.lower()
    if low in _EXT_RULES:
        return _EXT_RULES[low]
    if re.fullmatch(r"\.g\d+", low):
        return "cu_in"
    if re.search(r"(PTH|NPTH|drill)", stem, re.I) and low in DRILL_EXTS:
        return "drill"
    return None


@dataclass
class LoadedLayer:
    path: str
    kind: str
    gerber: GerberLayer | None = None
    drill: ExcellonFile | None = None
    color: str = "#FFFFFF"
    opacity: float = 0.8
    visible: bool = True
    errors: list[str] = field(default_factory=list)

    @property
    def filename(self) -> str:
        return os.path.basename(self.path)

    @property
    def sort_key(self) -> int:
        return LAYER_ORDER.index(self.kind) if self.kind in LAYER_ORDER else len(LAYER_ORDER)


def load_text(path: str, text: str) -> LoadedLayer | None:
    """Tek bir dosyanın metnini ayrıştırıp türünü belirler. Tanınmayan dosya: None."""
    ext = os.path.splitext(path)[1].lower()
    name_kind = classify_by_name(path)
    is_drill = name_kind == "drill" or (ext in DRILL_EXTS and looks_like_excellon(text))
    if not is_drill and looks_like_excellon(text) and not looks_like_gerber(text):
        is_drill = True
    if is_drill:
        try:
            ex = parse_excellon(text, os.path.basename(path))
        except Exception as e:  # noqa: BLE001 - kullanıcı dosyası, hata gösterilir
            return LoadedLayer(path, "drill", errors=[str(e)])
        kind = "drill"
        return LoadedLayer(path, kind, drill=ex, color=DEFAULT_COLORS[kind], opacity=DEFAULT_OPACITY[kind])
    if not (ext in GERBER_EXTS or looks_like_gerber(text)):
        return None
    try:
        g = parse_gerber(text, os.path.basename(path))
    except Exception as e:  # noqa: BLE001
        return LoadedLayer(path, name_kind or "other", errors=[str(e)])
    kind = classify_by_function(g.file_function) or name_kind or "other"
    return LoadedLayer(path, kind, gerber=g, color=DEFAULT_COLORS[kind], opacity=DEFAULT_OPACITY[kind])


def load_files(paths: list[str]) -> list[LoadedLayer]:
    out: list[LoadedLayer] = []
    for p in paths:
        try:
            with open(p, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        layer = load_text(p, text)
        if layer is not None:
            out.append(layer)
    out.sort(key=lambda layer: layer.sort_key)
    return out


def load_folder(folder: str) -> list[LoadedLayer]:
    paths = []
    for name in sorted(os.listdir(folder)):
        p = os.path.join(folder, name)
        if not os.path.isfile(p):
            continue
        ext = os.path.splitext(name)[1].lower()
        if ext in GERBER_EXTS or ext in DRILL_EXTS or classify_by_name(name):
            paths.append(p)
    return load_files(paths)
