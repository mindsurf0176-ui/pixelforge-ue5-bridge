from bridge.naming import (
    flipbook_asset_name,
    frame_asset_name,
    sheet_asset_name,
    suggest_name,
    to_pascal,
    validate_asset_name,
)


def test_to_pascal():
    assert to_pascal("combat_idle") == "CombatIdle"
    assert to_pascal("sodeungsa") == "Sodeungsa"
    assert to_pascal("CombatIdle") == "CombatIdle"  # 기존 내부 대문자 보존
    assert to_pascal("move idle-v2") == "MoveIdleV2"


def test_asset_names():
    assert frame_asset_name("sodeungsa", "combat_idle", 0) == "T_Sodeungsa_CombatIdle_00"
    assert frame_asset_name("sodeungsa", "walk", 12) == "T_Sodeungsa_Walk_12"
    assert sheet_asset_name("sodeungsa", "walk") == "T_Sodeungsa_Walk_Sheet"
    assert flipbook_asset_name("sodeungsa", "walk") == "PFB_Sodeungsa_Walk"


def test_validate_clean_name():
    assert validate_asset_name("T_Sodeungsa_Walk_00", "Texture2D") == []


def test_validate_missing_prefix():
    issues = validate_asset_name("Sodeungsa_Walk", "Texture2D")
    assert any("T_" in i for i in issues)


def test_validate_bad_chars():
    issues = validate_asset_name("T_소등사 walk", "Texture2D")
    assert issues  # 비ASCII·공백


def test_validate_double_underscore_and_trailing():
    assert validate_asset_name("T_Foo__Bar", "Texture2D")
    assert validate_asset_name("T_Foo_", "Texture2D")


def test_validate_unknown_class_prefix_free():
    # 접두어 표에 없는 클래스는 접두어 검사를 건너뛴다
    assert validate_asset_name("Whatever", "SomeCustomClass") == []


def test_suggest_name():
    assert suggest_name("Sodeungsa_Walk", "Texture2D") == "T_Sodeungsa_Walk"
    # 다른 클래스 접두어가 잘못 붙은 경우 교체
    assert suggest_name("BP_Sodeungsa_Walk", "Texture2D") == "T_Sodeungsa_Walk"
    assert suggest_name("T_Already_Fine", "Texture2D") == "T_Already_Fine"
