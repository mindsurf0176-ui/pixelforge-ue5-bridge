"""UE 에셋 네이밍 컨벤션 생성·검증.

기본 접두어 표는 커뮤니티 표준(ue5-style-guide 계열) 기준이며,
팀 컨벤션이 다르면 prefixes 인자로 교체한다.
"""
from __future__ import annotations

import re

DEFAULT_PREFIXES: dict[str, str] = {
    "Texture2D": "T_",
    "Material": "M_",
    "MaterialInstanceConstant": "MI_",
    "Blueprint": "BP_",
    "StaticMesh": "SM_",
    "SkeletalMesh": "SK_",
    "PaperSprite": "SPR_",
    "PaperFlipbook": "PFB_",
    "DataTable": "DT_",
    "Level": "L_",
    "World": "L_",
}

_VALID_CHARS = re.compile(r"^[A-Za-z0-9_]+$")


def to_pascal(name: str) -> str:
    """'combat_idle' → 'CombatIdle'. 이미 PascalCase인 조각은 내부 대문자를 보존한다."""
    parts = re.split(r"[^A-Za-z0-9]+", name)
    return "".join(p[:1].upper() + p[1:] for p in parts if p)


def frame_asset_name(set_name: str, anim: str, index: int) -> str:
    return f"T_{to_pascal(set_name)}_{to_pascal(anim)}_{index:02d}"


def sheet_asset_name(set_name: str, anim: str) -> str:
    return f"T_{to_pascal(set_name)}_{to_pascal(anim)}_Sheet"


def flipbook_asset_name(set_name: str, anim: str) -> str:
    return f"PFB_{to_pascal(set_name)}_{to_pascal(anim)}"


def validate_asset_name(
    name: str, asset_class: str, prefixes: dict[str, str] | None = None
) -> list[str]:
    """규칙 위반 목록을 돌려준다. 빈 리스트면 통과."""
    prefixes = DEFAULT_PREFIXES if prefixes is None else prefixes
    issues: list[str] = []

    if not _VALID_CHARS.match(name):
        issues.append(f"'{name}': 영숫자·언더스코어 외 문자 포함")
    if "__" in name:
        issues.append(f"'{name}': 연속 언더스코어")
    if name.endswith("_"):
        issues.append(f"'{name}': 언더스코어로 끝남")

    expected = prefixes.get(asset_class)
    if expected and not name.startswith(expected):
        issues.append(f"'{name}': {asset_class}는 '{expected}' 접두어 필요")
    return issues


def suggest_name(name: str, asset_class: str, prefixes: dict[str, str] | None = None) -> str:
    """접두어 누락 시 교정안을 제시한다. 다른 클래스의 접두어가 잘못 붙어 있으면 떼고 다시 붙인다."""
    prefixes = DEFAULT_PREFIXES if prefixes is None else prefixes
    expected = prefixes.get(asset_class)
    if not expected:
        return name
    stripped = name
    for p in prefixes.values():
        if stripped.startswith(p):
            stripped = stripped[len(p):]
            break
    return expected + stripped
