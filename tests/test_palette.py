from pathlib import Path

import pytest

from bridge.palette import parse_gpl

EXAMPLES = Path(__file__).parent.parent / "examples"


def test_parse_real_sodeungsa_gpl():
    colors = parse_gpl(EXAMPLES / "sodeungsa.gpl")
    assert len(colors) == 40  # 소등사 잠긴 공통 팔레트
    for c in colors:
        assert 0 <= c.r <= 255 and 0 <= c.g <= 255 and 0 <= c.b <= 255
        assert c.hex.startswith("#") and len(c.hex) == 7


def test_linear_conversion_bounds():
    colors = parse_gpl(EXAMPLES / "sodeungsa.gpl")
    lin = colors[0].linear
    assert all(0.0 <= v <= 1.0 for v in lin)
    # 순흑/순백 경계 확인
    from bridge.palette import PaletteColor
    assert PaletteColor(0, 0, 0, "k").linear == (0.0, 0.0, 0.0)
    assert PaletteColor(255, 255, 255, "w").linear == pytest.approx((1.0, 1.0, 1.0))


def test_bad_header_raises(tmp_path):
    p = tmp_path / "bad.gpl"
    p.write_text("Not A Palette\n1 2 3 x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="헤더"):
        parse_gpl(p)


def test_out_of_range_raises(tmp_path):
    p = tmp_path / "bad.gpl"
    p.write_text("GIMP Palette\nName: t\n#\n999 0 0 red\n", encoding="utf-8")
    with pytest.raises(ValueError, match="범위"):
        parse_gpl(p)
