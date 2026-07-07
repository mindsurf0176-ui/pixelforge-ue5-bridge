"""프로젝트 에셋 네이밍·텍스처 설정 감사 (에디터 내 실행).

사용법 — UE 에디터 Python 콘솔에서:

    import sys; sys.path.append("/path/to/pixelforge-ue5-bridge")
    from ue_scripts import audit_project
    audit_project.run("/Game")                # 리포트만
    audit_project.run("/Game", fix_names=True)  # 접두어 누락 자동 리네임

TA 파이프라인에서 흔한 두 가지를 잡는다:
  1) 네이밍 컨벤션 위반 (접두어 누락·금지 문자)
  2) 도트 텍스처인데 Nearest/NoMipmaps가 아닌 것 (PixelForge 폴더 한정)
"""
from __future__ import annotations

import unreal

from bridge.naming import suggest_name, validate_asset_name

PIXELFORGE_ROOT = "/Game/PixelForge"


def _class_name(asset_data: unreal.AssetData) -> str:
    try:  # UE 5.1+
        return str(asset_data.asset_class_path.asset_name)
    except AttributeError:  # UE 5.0
        return str(asset_data.asset_class)


def run(root: str = "/Game", fix_names: bool = False) -> None:
    paths = unreal.EditorAssetLibrary.list_assets(root, recursive=True, include_folder=False)
    name_issues, tex_issues, renamed = 0, 0, 0

    for object_path in paths:
        asset_data = unreal.EditorAssetLibrary.find_asset_data(object_path)
        cls = _class_name(asset_data)
        name = str(asset_data.asset_name)

        issues = validate_asset_name(name, cls)
        if issues:
            name_issues += len(issues)
            for issue in issues:
                unreal.log_warning(f"[audit] {object_path} ({cls}): {issue}")
            better = suggest_name(name, cls)
            if fix_names and better != name:
                package_path = str(asset_data.package_path)
                if unreal.EditorAssetLibrary.rename_asset(
                    object_path, f"{package_path}/{better}"
                ):
                    renamed += 1
                    unreal.log(f"[audit] 리네임: {name} → {better}")

        if cls == "Texture2D" and str(object_path).startswith(PIXELFORGE_ROOT):
            tex = unreal.EditorAssetLibrary.load_asset(object_path)
            if tex is None:
                continue
            if tex.get_editor_property("filter") != unreal.TextureFilter.TF_NEAREST:
                tex_issues += 1
                unreal.log_warning(f"[audit] {object_path}: 필터가 Nearest가 아님 — 도트가 뭉개짐")
            if tex.get_editor_property("mip_gen_settings") != unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS:
                tex_issues += 1
                unreal.log_warning(f"[audit] {object_path}: 밉맵 생성 켜짐 — 도트 텍스처에 불필요")

    unreal.log(f"[audit] 검사 {len(paths)}개: 네이밍 위반 {name_issues}건"
               f"{f' (리네임 {renamed}건)' if fix_names else ''}, 텍스처 설정 위반 {tex_issues}건")
