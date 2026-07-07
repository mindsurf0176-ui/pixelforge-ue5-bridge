import shutil
from pathlib import Path

import pytest

from bridge.plan import PIXEL_ART_TEXTURE_SETTINGS, build_import_plan, missing_sources

EXAMPLES = Path(__file__).parent.parent / "examples"


@pytest.fixture()
def fake_set(tmp_path):
    """examples 매니페스트로 진짜 세트 폴더 구조를 재현 (PNG는 더미)."""
    root = tmp_path / "sodeungsa_set"
    for anim in ("combat_idle", "walk"):
        d = root / anim
        d.mkdir(parents=True)
        shutil.copy(EXAMPLES / anim / "spritesheet.json", d / "spritesheet.json")
        (d / "spritesheet.png").write_bytes(b"png")
        import json
        frames = json.loads((d / "spritesheet.json").read_text())["frames"]
        for fr in frames:
            (d / f"{fr['name']}.png").write_bytes(b"png")
    return root


def test_plan_structure(fake_set):
    plan = build_import_plan(fake_set)
    assert plan.set_name == "Sodeungsa"  # '_set' 접미어 제거 + Pascal
    assert {a.anim for a in plan.anims} == {"CombatIdle", "Walk"}

    ci = next(a for a in plan.anims if a.anim == "CombatIdle")
    assert ci.dest_path == "/Game/PixelForge/Sodeungsa/CombatIdle"
    assert ci.sheet.asset_name == "T_Sodeungsa_CombatIdle_Sheet"
    assert len(ci.frames) == 9
    assert ci.frames[0].asset_name == "T_Sodeungsa_CombatIdle_00"
    assert ci.frames[0].object_path == "/Game/PixelForge/Sodeungsa/CombatIdle/T_Sodeungsa_CombatIdle_00"
    assert ci.fps == 8 and ci.loop is True


def test_plan_settings_attached(fake_set):
    plan = build_import_plan(fake_set)
    for e in plan.entries:
        assert e.settings == PIXEL_ART_TEXTURE_SETTINGS
        assert e.settings is not PIXEL_ART_TEXTURE_SETTINGS  # 공유 아닌 사본


def test_no_missing_sources(fake_set):
    plan = build_import_plan(fake_set)
    assert missing_sources(plan) == []


def test_missing_sources_detected(fake_set):
    (fake_set / "walk" / "frame_00.png").unlink()
    plan = build_import_plan(fake_set)
    missing = missing_sources(plan)
    assert len(missing) == 1 and missing[0].endswith("walk/frame_00.png")


def test_frames_only(fake_set):
    plan = build_import_plan(fake_set, import_sheet=False)
    assert all(a.sheet is None for a in plan.anims)
    assert all(e.asset_name.startswith("T_") for e in plan.entries)


def test_custom_dest_and_name(fake_set):
    plan = build_import_plan(fake_set, dest_root="/Game/Art/Sprites/", set_name="lamp_keeper")
    assert plan.set_name == "LampKeeper"
    assert plan.anims[0].dest_path.startswith("/Game/Art/Sprites/LampKeeper/")


def test_not_a_set_dir_raises(tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(ValueError, match="spritesheet.json"):
        build_import_plan(tmp_path / "empty")
    with pytest.raises(ValueError, match="폴더가 아님"):
        build_import_plan(tmp_path / "nope")
