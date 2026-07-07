"""임포트 플랜 생성 — 무엇을 어디로 어떤 설정으로 가져올지 결정한다.

플랜은 순수 데이터라서 UE 없이 테스트할 수 있고, 실행(ue_scripts)은
이 플랜을 그대로 unreal API 호출로 옮기기만 한다. 텍스처 설정 값은
문자열로 들고 있다가 에디터 쪽에서 unreal enum으로 매핑한다.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .manifest import SpriteSet, load_manifest
from .naming import frame_asset_name, sheet_asset_name, to_pascal

# 도트 그래픽용 텍스처 설정. Nearest 필터·밉맵 제거로 픽셀 뭉개짐을 막고,
# UserInterface2D(RGBA) 압축으로 DXT 블록 아티팩트를 피한다.
PIXEL_ART_TEXTURE_SETTINGS: dict[str, object] = {
    "filter": "TF_Nearest",
    "mip_gen_settings": "TMGS_NoMipmaps",
    "compression_settings": "TC_EditorIcon",  # 표시명: UserInterface2D (RGBA), UE 5.7+에서는 Uncompressed (RGBA8)
    "lod_group": "TEXTUREGROUP_Pixels2D",
    "srgb": True,
    "never_stream": True,
}


@dataclass(frozen=True)
class ImportEntry:
    src: str          # 디스크의 PNG 절대경로
    dest_path: str    # UE 콘텐츠 경로 (예: /Game/PixelForge/Sodeungsa/Walk)
    asset_name: str   # 임포트될 에셋 이름 (예: T_Sodeungsa_Walk_00)
    settings: dict[str, object] = field(default_factory=dict)

    @property
    def object_path(self) -> str:
        return f"{self.dest_path}/{self.asset_name}"


@dataclass(frozen=True)
class AnimPlan:
    anim: str
    dest_path: str
    sprite_set: SpriteSet
    sheet: ImportEntry | None
    frames: tuple[ImportEntry, ...]

    @property
    def fps(self) -> float:
        return self.sprite_set.fps

    @property
    def loop(self) -> bool:
        return self.sprite_set.loop


@dataclass(frozen=True)
class ImportPlan:
    set_name: str
    dest_root: str
    anims: tuple[AnimPlan, ...]

    @property
    def entries(self) -> tuple[ImportEntry, ...]:
        out: list[ImportEntry] = []
        for a in self.anims:
            if a.sheet:
                out.append(a.sheet)
            out.extend(a.frames)
        return tuple(out)


def build_import_plan(
    set_root: str | Path,
    dest_root: str = "/Game/PixelForge",
    set_name: str | None = None,
    import_frames: bool = True,
    import_sheet: bool = True,
    settings: dict[str, object] | None = None,
) -> ImportPlan:
    """PixelForge 세트 폴더(애니메이션별 하위 폴더 + spritesheet.json)를 스캔해 플랜을 만든다."""
    root = Path(set_root)
    if not root.is_dir():
        raise ValueError(f"세트 폴더가 아님: {root}")
    set_name = to_pascal(set_name or root.name.removesuffix("_set"))
    settings = PIXEL_ART_TEXTURE_SETTINGS if settings is None else settings

    manifests = sorted(root.glob("*/spritesheet.json"))
    if not manifests:
        raise ValueError(f"{root}: */spritesheet.json을 찾지 못함 — PixelForge 세트 폴더인지 확인")

    anims: list[AnimPlan] = []
    for mpath in manifests:
        sprite_set = load_manifest(mpath)
        anim = to_pascal(mpath.parent.name)
        dest = f"{dest_root.rstrip('/')}/{set_name}/{anim}"

        sheet = None
        if import_sheet:
            sheet = ImportEntry(
                src=str(mpath.parent / sprite_set.image),
                dest_path=dest,
                asset_name=sheet_asset_name(set_name, anim),
                settings=dict(settings),
            )
        frames: list[ImportEntry] = []
        if import_frames:
            for i, fr in enumerate(sprite_set.frames):
                frames.append(ImportEntry(
                    src=str(mpath.parent / f"{fr.name}.png"),
                    dest_path=dest,
                    asset_name=frame_asset_name(set_name, anim, i),
                    settings=dict(settings),
                ))
        anims.append(AnimPlan(
            anim=anim, dest_path=dest, sprite_set=sprite_set,
            sheet=sheet, frames=tuple(frames),
        ))
    return ImportPlan(set_name=set_name, dest_root=dest_root, anims=tuple(anims))


def missing_sources(plan: ImportPlan) -> list[str]:
    """디스크에 없는 소스 파일 목록 — 임포트 실행 전 사전 점검용."""
    return [e.src for e in plan.entries if not Path(e.src).is_file()]
