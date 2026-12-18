import json

import numpy as np
import pytest

from sign_speech.classifier import SignBank
from sign_speech.config import Config, load_labels, parse_args
from sign_speech.features import landmarks_to_vector, mirror_vector
from sign_speech.stabilizer import SpeechStabilizer

rng = np.random.default_rng(42)


def hand(seed: int) -> np.ndarray:
    """A deterministic fake hand pose: 21 points, wrist at index 0."""
    pts = np.random.default_rng(seed).uniform(-0.2, 0.2, (21, 3)).astype(np.float32)
    pts[9] = [0.0, -0.3, 0.0]
    return pts


def jitter(pts, scale=0.005):
    return pts + rng.normal(0, scale, pts.shape).astype(np.float32)


# ---------------------------------------------------------------- features
def test_vector_is_translation_and_scale_invariant():
    pts = hand(1)
    moved = pts * 2.5 + np.array([0.3, 0.1, -0.2], dtype=np.float32)
    np.testing.assert_allclose(landmarks_to_vector(pts), landmarks_to_vector(moved), atol=1e-5)


def test_vector_shape_and_wrist_origin():
    v = landmarks_to_vector(hand(1))
    assert v.shape == (63,)
    np.testing.assert_allclose(v[:3], 0)


def test_mirror_is_involution():
    v = landmarks_to_vector(hand(1))
    np.testing.assert_allclose(mirror_vector(mirror_vector(v)), v)


# -------------------------------------------------------------- classifier
@pytest.fixture
def bank():
    b = SignBank(k=5, threshold=0.6)
    for label, seed in [("نعم", 1), ("لا", 2)]:
        for _ in range(20):
            b.add(landmarks_to_vector(jitter(hand(seed))), label)
    return b


def test_predicts_correct_sign(bank):
    p = bank.predict(landmarks_to_vector(jitter(hand(1))))
    assert p.label == "نعم" and p.confidence > 0.5


def test_mirrored_hand_matches(bank):
    mirrored = hand(2).copy()
    mirrored[:, 0] *= -1
    assert bank.predict(landmarks_to_vector(mirrored)).label == "لا"


def test_unknown_pose_is_rejected(bank):
    assert not bank.predict(landmarks_to_vector(hand(99) * 4)).matched


def test_empty_bank():
    assert not SignBank().predict(np.zeros(63)).matched


def test_remove_and_counts(bank):
    bank.remove_label("لا")
    assert bank.counts() == {"نعم": 20}


def test_save_and_reload(bank, tmp_path):
    bank.path = tmp_path / "signs.json"
    bank.save()
    data = json.loads(bank.path.read_text(encoding="utf-8"))
    assert data["version"] == 2 and len(data["y"]) == 40
    again = SignBank(bank.path)
    assert again.counts() == bank.counts()


def test_loads_original_v1_format(tmp_path):
    path = tmp_path / "signs.json"
    path.write_text(json.dumps({"X": [[0.0] * 63], "y": ["مرحبا"]}, ensure_ascii=False), encoding="utf-8")
    assert SignBank(path).counts() == {"مرحبا": 1}


def test_corrupted_file_raises(tmp_path):
    path = tmp_path / "signs.json"
    path.write_text(json.dumps({"X": [[0.0] * 63], "y": []}), encoding="utf-8")
    with pytest.raises(ValueError):
        SignBank(path)


# -------------------------------------------------------------- stabilizer
def test_speaks_once_after_stable_frames():
    s = SpeechStabilizer(stable_frames=3)
    out = [s.update("نعم") for _ in range(6)]
    assert out == [None, None, "نعم", None, None, None]


def test_flicker_does_not_speak():
    s = SpeechStabilizer(stable_frames=3)
    assert all(s.update(w) is None for w in ["a", "b", "a", "b", "a"])


def test_same_sign_again_after_hand_leaves():
    s = SpeechStabilizer(stable_frames=2)
    assert [s.update(x) for x in ["a", "a", None, "a", "a"]] == [None, "a", None, None, "a"]


# ------------------------------------------------------------------ config
def test_config_validation():
    with pytest.raises(ValueError):
        Config(labels=[str(i) for i in range(10)])
    with pytest.raises(ValueError):
        Config(labels=["a", "a"])


def test_parse_args_and_label_file(tmp_path):
    f = tmp_path / "labels.txt"
    f.write_text("واحد\nاثنان\n\n", encoding="utf-8")
    cfg = parse_args(["--labels", str(f), "--camera", "0", "--windowed", "--threshold", "0.5"])
    assert cfg.labels == ["واحد", "اثنان"] and cfg.camera == 0 and not cfg.fullscreen
    j = tmp_path / "labels.json"
    j.write_text('["a", "b"]', encoding="utf-8")
    assert load_labels(j) == ["a", "b"]


# ---------------------------------------------------------------------- UI
def test_panel_renders_all_modes():
    from sign_speech.ui import Panel, PanelState

    panel = Panel(440, 720)
    for mode in ("recognize", "select", "teach"):
        img = panel.render(
            PanelState(
                mode=mode,
                labels=["مرحبا", "نعم"],
                counts={"نعم": 3},
                word="نعم",
                confidence=0.8,
                teach_label="مرحبا",
                teach_progress=10,
            )
        )
        assert img.shape == (720, 440, 3)
