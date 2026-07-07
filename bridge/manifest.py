"""PixelForge 스프라이트시트 매니페스트(spritesheet.json) 파서.

PixelForge MCP의 build_spritesheet가 내보내는 JSON을 읽어 불변
데이터클래스로 정규화한다. 프레임 rect가 시트 범위를 벗어나거나
필수 키가 빠진 파일은 임포트 전에 여기서 걸러낸다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Frame:
    name: str
    x: int
    y: int
    w: int
    h: int


@dataclass(frozen=True)
class SpriteSet:
    image: str
    cell_w: int
    cell_h: int
    cols: int
    rows: int
    fps: float
    loop: bool
    frames: tuple[Frame, ...]

    @property
    def frame_count(self) -> int:
        return len(self.frames)

    @property
    def frame_seconds(self) -> float:
        return 1.0 / self.fps

    @property
    def sheet_w(self) -> int:
        return self.cell_w * self.cols

    @property
    def sheet_h(self) -> int:
        return self.cell_h * self.rows


def load_manifest(path: str | Path) -> SpriteSet:
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))

    for key in ("image", "frames", "animation"):
        if key not in data:
            raise ValueError(f"{path}: 필수 키 '{key}' 없음")
    if not data["frames"]:
        raise ValueError(f"{path}: frames가 비어 있음")

    cell = data.get("cell", {})
    grid = data.get("grid", {})
    anim = data["animation"]
    fps = float(anim.get("fps", 0))
    if fps <= 0:
        raise ValueError(f"{path}: animation.fps는 양수여야 함 (fps={anim.get('fps')!r})")

    frames = []
    for i, fr in enumerate(data["frames"]):
        if "name" not in fr or "cell" not in fr:
            raise ValueError(f"{path}: frames[{i}]에 name/cell 없음")
        x, y, w, h = fr["cell"]
        frames.append(Frame(name=str(fr["name"]), x=int(x), y=int(y), w=int(w), h=int(h)))

    sprite_set = SpriteSet(
        image=str(data["image"]),
        cell_w=int(cell.get("w", frames[0].w)),
        cell_h=int(cell.get("h", frames[0].h)),
        cols=int(grid.get("cols", len(frames))),
        rows=int(grid.get("rows", 1)),
        fps=fps,
        loop=bool(anim.get("loop", True)),
        frames=tuple(frames),
    )

    declared = anim.get("frame_count")
    if declared is not None and int(declared) != sprite_set.frame_count:
        raise ValueError(
            f"{path}: animation.frame_count({declared}) != 실제 프레임 수({sprite_set.frame_count})"
        )
    for fr in sprite_set.frames:
        if fr.x < 0 or fr.y < 0 or fr.x + fr.w > sprite_set.sheet_w or fr.y + fr.h > sprite_set.sheet_h:
            raise ValueError(
                f"{path}: 프레임 '{fr.name}' rect({fr.x},{fr.y},{fr.w},{fr.h})가 "
                f"시트 {sprite_set.sheet_w}x{sprite_set.sheet_h} 범위를 벗어남"
            )
    return sprite_set
