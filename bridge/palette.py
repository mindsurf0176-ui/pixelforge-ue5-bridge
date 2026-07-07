"""GIMP 팔레트(.gpl) 파서 — PixelForge가 내보내는 잠긴 공통 팔레트를 읽는다.

UE 쪽에서 머티리얼 파라미터나 컬러 에셋으로 옮길 때의 입력으로 쓴다.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PaletteColor:
    r: int
    g: int
    b: int
    name: str

    @property
    def hex(self) -> str:
        return f"#{self.r:02x}{self.g:02x}{self.b:02x}"

    @property
    def linear(self) -> tuple[float, float, float]:
        """sRGB 8bit → 선형 float. UE LinearColor 생성용."""
        def conv(c: int) -> float:
            v = c / 255.0
            return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        return (conv(self.r), conv(self.g), conv(self.b))


def parse_gpl(path: str | Path) -> list[PaletteColor]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "GIMP Palette":
        raise ValueError(f"{path}: GIMP Palette 헤더 없음")

    colors: list[PaletteColor] = []
    for line in lines[1:]:
        line = line.strip()
        if not line or line.startswith("#") or ":" in line.split()[0]:
            continue
        parts = line.split(None, 3)
        if len(parts) < 3:
            continue
        try:
            r, g, b = int(parts[0]), int(parts[1]), int(parts[2])
        except ValueError:
            continue
        if not all(0 <= c <= 255 for c in (r, g, b)):
            raise ValueError(f"{path}: 범위 밖 색상값 {line!r}")
        name = parts[3] if len(parts) > 3 else f"color_{len(colors):02d}"
        colors.append(PaletteColor(r, g, b, name))
    if not colors:
        raise ValueError(f"{path}: 색상 항목이 없음")
    return colors
