"""PixelForge 세트 → UE5 일괄 임포트 (에디터 내 실행).

사용법 — UE 5.3+ 에디터, Python Editor Script Plugin 활성화 후 Python 콘솔에서:

    import sys; sys.path.append("/path/to/pixelforge-ue5-bridge")
    from ue_scripts import import_pixelforge
    import_pixelforge.run("/path/to/sodeungsa_set", dest_root="/Game/PixelForge")

하는 일:
  1) bridge.plan이 만든 임포트 플랜대로 PNG를 텍스처로 일괄 임포트
  2) 각 텍스처에 도트 그래픽 설정 적용(Nearest 필터·밉맵 제거·UserInterface2D 압축)
  3) 임포트 결과를 네이밍 규칙으로 재검증하고 리포트 출력
"""
from __future__ import annotations

import unreal

from bridge.naming import validate_asset_name
from bridge.plan import ImportPlan, build_import_plan, missing_sources

# 플랜의 문자열 설정 → unreal enum. 순수 계층에 unreal 의존을 만들지 않기 위한 명시적 매핑.
_ENUM_SETTINGS = {
    ("filter", "TF_Nearest"): lambda: unreal.TextureFilter.TF_NEAREST,
    ("mip_gen_settings", "TMGS_NoMipmaps"): lambda: unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS,
    ("compression_settings", "TC_EditorIcon"): lambda: unreal.TextureCompressionSettings.TC_EDITOR_ICON,
    ("lod_group", "TEXTUREGROUP_Pixels2D"): lambda: unreal.TextureGroup.TEXTUREGROUP_PIXELS2D,
}


def _resolve(prop: str, value: object) -> object:
    if isinstance(value, str):
        key = (prop, value)
        if key in _ENUM_SETTINGS:
            return _ENUM_SETTINGS[key]()
        raise KeyError(f"매핑되지 않은 설정: {prop}={value!r} — _ENUM_SETTINGS에 추가 필요")
    return value


def _import_tasks(plan: ImportPlan) -> list[unreal.AssetImportTask]:
    tasks = []
    for e in plan.entries:
        task = unreal.AssetImportTask()
        task.filename = e.src
        task.destination_path = e.dest_path
        task.destination_name = e.asset_name
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
    return tasks


def _apply_settings(plan: ImportPlan) -> tuple[int, list[str]]:
    applied, errors = 0, []
    for e in plan.entries:
        tex = unreal.EditorAssetLibrary.load_asset(e.object_path)
        if tex is None:
            errors.append(f"로드 실패: {e.object_path}")
            continue
        for prop, value in e.settings.items():
            tex.set_editor_property(prop, _resolve(prop, value))
        unreal.EditorAssetLibrary.save_asset(e.object_path)
        applied += 1
    return applied, errors


def run(set_root: str, dest_root: str = "/Game/PixelForge", set_name: str | None = None) -> None:
    plan = build_import_plan(set_root, dest_root=dest_root, set_name=set_name)

    missing = missing_sources(plan)
    if missing:
        for m in missing:
            unreal.log_error(f"[pixelforge-bridge] 소스 없음: {m}")
        raise FileNotFoundError(f"소스 파일 {len(missing)}개 누락 — 위 로그 확인")

    unreal.log(f"[pixelforge-bridge] {plan.set_name}: 애니메이션 {len(plan.anims)}개, "
               f"텍스처 {len(plan.entries)}개 임포트 시작")
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(_import_tasks(plan))

    applied, errors = _apply_settings(plan)
    for err in errors:
        unreal.log_error(f"[pixelforge-bridge] {err}")

    bad_names = []
    for e in plan.entries:
        bad_names += validate_asset_name(e.asset_name, "Texture2D")
    for issue in bad_names:
        unreal.log_warning(f"[pixelforge-bridge] 네이밍: {issue}")

    for a in plan.anims:
        unreal.log(f"[pixelforge-bridge]   {a.anim}: {len(a.frames)}프레임 @ {a.fps}fps "
                   f"(loop={a.loop}) → {a.dest_path}")
    unreal.log(f"[pixelforge-bridge] 완료: 설정 적용 {applied}개, 실패 {len(errors)}개, "
               f"네이밍 경고 {len(bad_names)}건")
