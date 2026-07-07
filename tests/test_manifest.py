import json
from pathlib import Path

import pytest

from bridge.manifest import load_manifest

EXAMPLES = Path(__file__).parent.parent / "examples"


def test_load_real_combat_idle():
    ss = load_manifest(EXAMPLES / "combat_idle" / "spritesheet.json")
    assert ss.image == "spritesheet.png"
    assert ss.frame_count == 9
    assert (ss.cell_w, ss.cell_h) == (122, 120)
    assert (ss.cols, ss.rows) == (9, 1)
    assert ss.fps == 8
    assert ss.loop is True
    assert ss.frames[0].name == "frame_00"
    assert ss.frames[-1].x == 122 * 8


def test_load_real_walk():
    ss = load_manifest(EXAMPLES / "walk" / "spritesheet.json")
    assert ss.frame_count >= 2
    assert ss.fps > 0


def test_frame_seconds():
    ss = load_manifest(EXAMPLES / "combat_idle" / "spritesheet.json")
    assert ss.frame_seconds == pytest.approx(1 / 8)


def _write(tmp_path, data):
    p = tmp_path / "spritesheet.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def _valid_data():
    return {
        "image": "spritesheet.png",
        "cell": {"w": 10, "h": 10},
        "grid": {"cols": 2, "rows": 1},
        "frames": [
            {"name": "frame_00", "cell": [0, 0, 10, 10]},
            {"name": "frame_01", "cell": [10, 0, 10, 10]},
        ],
        "animation": {"fps": 8, "loop": True, "frame_count": 2},
    }


def test_missing_key_raises(tmp_path):
    data = _valid_data()
    del data["animation"]
    with pytest.raises(ValueError, match="animation"):
        load_manifest(_write(tmp_path, data))


def test_empty_frames_raises(tmp_path):
    data = _valid_data()
    data["frames"] = []
    with pytest.raises(ValueError, match="frames"):
        load_manifest(_write(tmp_path, data))


def test_bad_fps_raises(tmp_path):
    data = _valid_data()
    data["animation"]["fps"] = 0
    with pytest.raises(ValueError, match="fps"):
        load_manifest(_write(tmp_path, data))


def test_frame_count_mismatch_raises(tmp_path):
    data = _valid_data()
    data["animation"]["frame_count"] = 5
    with pytest.raises(ValueError, match="frame_count"):
        load_manifest(_write(tmp_path, data))


def test_out_of_bounds_rect_raises(tmp_path):
    data = _valid_data()
    data["frames"][1]["cell"] = [15, 0, 10, 10]  # 시트 폭 20 초과
    with pytest.raises(ValueError, match="범위"):
        load_manifest(_write(tmp_path, data))
