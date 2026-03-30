"""Tests for pose_normalizer – hierarchical bone-length normalization."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from ai.apps.serve_pose.pipeline.pose_normalizer import (
    LANDMARK_COUNT,
    ProportionNormalizationConfig,
    _compute_median_segment_lengths,
    _compute_segment_ratios,
    _frames_to_tensor,
    _normalize_frame,
    _virtual_pos,
    normalize_reference_to_user,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_frame(landmarks: list[tuple[float, float, float]], frame_idx: int = 0) -> dict[str, Any]:
    """Build a frame dict from a list of (x, y, z) tuples."""
    lms = [{"x": x, "y": y, "z": z} for x, y, z in landmarks]
    return {"frame": frame_idx, "landmarks": lms}


def _default_landmarks() -> list[tuple[float, float, float]]:
    """A basic set of 33 landmarks with known positions for testing.

    Arranged so that body proportions are easy to reason about:
    - Hip center at (0.5, 0.6, 0)
    - Shoulder center at (0.5, 0.4, 0)
    - Symmetric left/right
    """
    lm = [(0.5, 0.3, 0.0)] * LANDMARK_COUNT  # default all to nose-ish area

    # Shoulders (11=left, 12=right)
    lm[11] = (0.4, 0.4, 0.0)
    lm[12] = (0.6, 0.4, 0.0)
    # Elbows (13=left, 14=right)
    lm[13] = (0.35, 0.5, 0.0)
    lm[14] = (0.65, 0.5, 0.0)
    # Wrists (15=left, 16=right)
    lm[15] = (0.30, 0.6, 0.0)
    lm[16] = (0.70, 0.6, 0.0)
    # Hips (23=left, 24=right)
    lm[23] = (0.45, 0.6, 0.0)
    lm[24] = (0.55, 0.6, 0.0)
    # Knees (25=left, 26=right)
    lm[25] = (0.45, 0.75, 0.0)
    lm[26] = (0.55, 0.75, 0.0)
    # Ankles (27=left, 28=right)
    lm[27] = (0.45, 0.9, 0.0)
    lm[28] = (0.55, 0.9, 0.0)
    # Heels (29=left, 30=right)
    lm[29] = (0.44, 0.92, 0.0)
    lm[30] = (0.56, 0.92, 0.0)
    # Foot index (31=left, 32=right)
    lm[31] = (0.43, 0.93, 0.0)
    lm[32] = (0.57, 0.93, 0.0)
    # Hand landmarks (17-22) – near wrists
    lm[17] = (0.28, 0.62, 0.0)
    lm[18] = (0.72, 0.62, 0.0)
    lm[19] = (0.29, 0.63, 0.0)
    lm[20] = (0.71, 0.63, 0.0)
    lm[21] = (0.30, 0.61, 0.0)
    lm[22] = (0.70, 0.61, 0.0)
    return lm


def _scaled_landmarks(
    base: list[tuple[float, float, float]], scale: float
) -> list[tuple[float, float, float]]:
    """Scale all landmarks relative to hip center (0.5, 0.6)."""
    hip_cx, hip_cy = 0.5, 0.6
    result = []
    for x, y, z in base:
        result.append((hip_cx + (x - hip_cx) * scale, hip_cy + (y - hip_cy) * scale, z * scale))
    return result


def _angle_at(tensor_frame: np.ndarray, a: int, b: int, c: int) -> float:
    """Compute angle ABC in degrees at joint B."""
    va = tensor_frame[a] - tensor_frame[b]
    vc = tensor_frame[c] - tensor_frame[b]
    cos_val = np.dot(va, vc) / (np.linalg.norm(va) * np.linalg.norm(vc) + 1e-12)
    return float(np.degrees(np.arccos(np.clip(cos_val, -1.0, 1.0))))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestFrameConversion:
    def test_round_trip(self) -> None:
        lm = _default_landmarks()
        frames = [_make_frame(lm, 0), _make_frame(lm, 1)]
        tensor = _frames_to_tensor(frames)
        assert tensor.shape == (2, LANDMARK_COUNT, 3)
        assert tensor[0, 11, 0] == pytest.approx(0.4)

    def test_virtual_positions(self) -> None:
        tensor = _frames_to_tensor([_make_frame(_default_landmarks())])
        hip_center = _virtual_pos(tensor[0], "hip_center")
        assert hip_center[0] == pytest.approx(0.5)
        assert hip_center[1] == pytest.approx(0.6)
        shoulder_center = _virtual_pos(tensor[0], "shoulder_center")
        assert shoulder_center[0] == pytest.approx(0.5)
        assert shoulder_center[1] == pytest.approx(0.4)


class TestMedianSegmentLengths:
    def test_consistent_frames_return_stable_median(self) -> None:
        lm = _default_landmarks()
        frames = [_make_frame(lm, i) for i in range(5)]
        tensor = _frames_to_tensor(frames)
        lengths = _compute_median_segment_lengths(tensor)
        # torso = distance(hip_center, shoulder_center) = 0.2
        assert lengths["torso"] == pytest.approx(0.2, abs=1e-6)


class TestSegmentRatios:
    def test_identical_proportions_give_ratio_one(self) -> None:
        config = ProportionNormalizationConfig()
        lengths = {"torso": 0.2, "left_upper_leg": 0.15}
        ratios = _compute_segment_ratios(lengths, lengths, config)
        assert ratios["torso"] == pytest.approx(1.0)
        assert ratios["left_upper_leg"] == pytest.approx(1.0)

    def test_ratio_is_clamped(self) -> None:
        config = ProportionNormalizationConfig(ratio_min=0.5, ratio_max=2.0)
        ref_lengths = {"torso": 0.1}
        user_lengths = {"torso": 0.5}  # ratio would be 5.0
        ratios = _compute_segment_ratios(ref_lengths, user_lengths, config)
        assert ratios["torso"] == pytest.approx(2.0)

    def test_zero_length_gives_ratio_one(self) -> None:
        config = ProportionNormalizationConfig()
        ratios = _compute_segment_ratios({"torso": 0.0}, {"torso": 0.2}, config)
        assert ratios["torso"] == pytest.approx(1.0)


class TestNormalizeFrame:
    def test_identical_skeletons_only_translates_to_user_hip(self) -> None:
        """When ref and user have the same body, result should be user's hip center position."""
        lm = _default_landmarks()
        ref_tensor = _frames_to_tensor([_make_frame(lm)])
        user_tensor = _frames_to_tensor([_make_frame(lm)])
        ratios = {
            name: 1.0
            for name, _, _ in [
                (n, p, c)
                for n, p, c in __import__(
                    "ai.apps.serve_pose.pipeline.pose_normalizer", fromlist=["SKELETON_SEGMENTS"]
                ).SKELETON_SEGMENTS
            ]
        }
        _normalize_frame(ref_tensor[0], user_tensor[0], ratios)
        # Should be identical since same hip center and ratio=1
        np.testing.assert_allclose(ref_tensor[0], user_tensor[0], atol=1e-10)

    def test_angle_preservation(self) -> None:
        """Scaling bone lengths must NOT change joint angles."""
        user_lm = _default_landmarks()
        ref_lm = _scaled_landmarks(user_lm, 1.5)  # ref is 1.5x bigger

        ref_tensor = _frames_to_tensor([_make_frame(ref_lm)])
        user_tensor = _frames_to_tensor([_make_frame(user_lm)])

        # Pre-normalization angles
        angle_elbow_before = _angle_at(ref_tensor[0], 12, 14, 16)
        angle_knee_before = _angle_at(ref_tensor[0], 24, 26, 28)

        config = ProportionNormalizationConfig()
        ref_lengths = _compute_median_segment_lengths(ref_tensor)
        user_lengths = _compute_median_segment_lengths(user_tensor)
        ratios = _compute_segment_ratios(ref_lengths, user_lengths, config)
        _normalize_frame(ref_tensor[0], user_tensor[0], ratios)

        # Post-normalization angles should be the same
        angle_elbow_after = _angle_at(ref_tensor[0], 12, 14, 16)
        angle_knee_after = _angle_at(ref_tensor[0], 24, 26, 28)
        assert angle_elbow_after == pytest.approx(angle_elbow_before, abs=0.5)
        assert angle_knee_after == pytest.approx(angle_knee_before, abs=0.5)


class TestNormalizeReferenceToUser:
    def test_disabled_config_returns_original(self) -> None:
        config = ProportionNormalizationConfig(enabled=False)
        lm = _default_landmarks()
        ref = [_make_frame(lm)]
        result = normalize_reference_to_user(ref, [_make_frame(lm)], config)
        assert result is ref  # same object, not copied

    def test_empty_frames_returns_original(self) -> None:
        config = ProportionNormalizationConfig()
        result = normalize_reference_to_user([], [_make_frame(_default_landmarks())], config)
        assert result == []

    def test_single_frame_normalization(self) -> None:
        user_lm = _default_landmarks()
        ref_lm = _scaled_landmarks(user_lm, 2.0)
        config = ProportionNormalizationConfig()

        result = normalize_reference_to_user(
            [_make_frame(ref_lm)],
            [_make_frame(user_lm)],
            config,
        )
        assert len(result) == 1
        # After normalization, ref hip center should be at user hip center
        ref_hip_x = (result[0]["landmarks"][23]["x"] + result[0]["landmarks"][24]["x"]) / 2
        ref_hip_y = (result[0]["landmarks"][23]["y"] + result[0]["landmarks"][24]["y"]) / 2
        assert ref_hip_x == pytest.approx(0.5, abs=0.01)
        assert ref_hip_y == pytest.approx(0.6, abs=0.01)

    def test_segment_lengths_match_after_normalization(self) -> None:
        """After normalization, ref bone lengths should approximate user's."""
        user_lm = _default_landmarks()
        ref_lm = _scaled_landmarks(user_lm, 1.8)
        config = ProportionNormalizationConfig()

        result = normalize_reference_to_user(
            [_make_frame(ref_lm)],
            [_make_frame(user_lm)],
            config,
        )
        result_tensor = _frames_to_tensor(result)
        user_tensor = _frames_to_tensor([_make_frame(user_lm)])

        result_lengths = _compute_median_segment_lengths(result_tensor)
        user_lengths = _compute_median_segment_lengths(user_tensor)

        for seg_name in ["torso", "left_upper_leg", "right_upper_arm", "left_lower_arm"]:
            if user_lengths[seg_name] > 0.01:
                ratio = result_lengths[seg_name] / user_lengths[seg_name]
                assert ratio == pytest.approx(1.0, abs=0.1), (
                    f"{seg_name}: result={result_lengths[seg_name]:.4f} "
                    f"user={user_lengths[seg_name]:.4f} ratio={ratio:.4f}"
                )

    def test_multi_frame_uses_median(self) -> None:
        """Multiple frames should use median bone lengths, not per-frame."""
        user_lm = _default_landmarks()
        ref_lm = _scaled_landmarks(user_lm, 1.5)
        config = ProportionNormalizationConfig()

        ref_frames = [_make_frame(ref_lm, i) for i in range(5)]
        user_frames = [_make_frame(user_lm, i) for i in range(5)]

        result = normalize_reference_to_user(ref_frames, user_frames, config)
        assert len(result) == 5
        # All frames should have consistent hip center alignment
        for frame in result:
            hip_x = (frame["landmarks"][23]["x"] + frame["landmarks"][24]["x"]) / 2
            assert hip_x == pytest.approx(0.5, abs=0.01)

    def test_preserves_frame_index(self) -> None:
        lm = _default_landmarks()
        ref = [_make_frame(lm, 42)]
        result = normalize_reference_to_user(
            ref, [_make_frame(lm)], ProportionNormalizationConfig()
        )
        assert result[0]["frame"] == 42
