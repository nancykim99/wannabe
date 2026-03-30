"""Reference skeleton body-proportion normalizer.

Scales the reference skeleton's bone lengths to match the user's body
proportions while preserving joint angles.  The algorithm walks a
hierarchical skeleton tree outward from hip-center, scaling each segment
by the ratio of user / reference median bone length.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

LANDMARK_COUNT = 33
_MIN_SEGMENT_LENGTH = 1e-4

# ---------------------------------------------------------------------------
# Skeleton tree – segments ordered for a root-to-leaf BFS walk.
# Each entry: (segment_name, parent_landmark_or_virtual, child_landmark_or_virtual)
# Virtual nodes: "hip_center" (midpoint 23+24), "shoulder_center" (midpoint 11+12)
# ---------------------------------------------------------------------------
SKELETON_SEGMENTS: list[tuple[str, int | str, int | str]] = [
    # torso (hip_center → shoulder_center)
    ("torso", "hip_center", "shoulder_center"),
    # hip offsets
    ("left_hip_offset", "hip_center", 23),
    ("right_hip_offset", "hip_center", 24),
    # left leg
    ("left_upper_leg", 23, 25),
    ("left_lower_leg", 25, 27),
    ("left_ankle_to_heel", 27, 29),
    ("left_ankle_to_foot", 27, 31),
    # right leg
    ("right_upper_leg", 24, 26),
    ("right_lower_leg", 26, 28),
    ("right_ankle_to_heel", 28, 30),
    ("right_ankle_to_foot", 28, 32),
    # shoulder offsets
    ("left_shoulder_offset", "shoulder_center", 11),
    ("right_shoulder_offset", "shoulder_center", 12),
    # left arm
    ("left_upper_arm", 11, 13),
    ("left_lower_arm", 13, 15),
    ("left_wrist_to_pinky", 15, 17),
    ("left_wrist_to_index", 15, 19),
    ("left_wrist_to_thumb", 15, 21),
    # right arm
    ("right_upper_arm", 12, 14),
    ("right_lower_arm", 14, 16),
    ("right_wrist_to_pinky", 16, 18),
    ("right_wrist_to_index", 16, 20),
    ("right_wrist_to_thumb", 16, 22),
]

# Face landmark indices (0-10) – scaled from shoulder_center using torso ratio
_FACE_LANDMARK_IDS = list(range(11))

# Segment names whose parent/child are used to compute median lengths
_SEGMENT_NAMES = [name for name, _, _ in SKELETON_SEGMENTS]


@dataclass(frozen=True, slots=True)
class ProportionNormalizationConfig:
    enabled: bool = True
    ratio_min: float = 0.5
    ratio_max: float = 2.0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def normalize_reference_to_user(
    ref_frames: list[dict[str, Any]],
    user_frames: list[dict[str, Any]],
    config: ProportionNormalizationConfig,
) -> list[dict[str, Any]]:
    """Return *ref_frames* rescaled so bone lengths match *user_frames*.

    The input/output format matches the stabilizer output::

        [{"frame": int, "landmarks": [{"x": float, "y": float, "z": float}, ...]}, ...]
    """
    if not config.enabled or not ref_frames or not user_frames:
        return ref_frames

    ref_tensor = _frames_to_tensor(ref_frames)
    user_tensor = _frames_to_tensor(user_frames)

    if ref_tensor.shape[0] == 0 or user_tensor.shape[0] == 0:
        return ref_frames

    # Phase A – median segment lengths
    ref_lengths = _compute_median_segment_lengths(ref_tensor)
    user_lengths = _compute_median_segment_lengths(user_tensor)

    # Phase B – per-segment ratios
    ratios = _compute_segment_ratios(ref_lengths, user_lengths, config)

    # Phase C – per-frame hierarchical repositioning
    for frame_idx in range(ref_tensor.shape[0]):
        user_frame = user_tensor[min(frame_idx, user_tensor.shape[0] - 1)]
        _normalize_frame(ref_tensor[frame_idx], user_frame, ratios)

    return _tensor_to_frames(ref_tensor, ref_frames)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _frames_to_tensor(frames: list[dict[str, Any]]) -> np.ndarray:
    """Convert list-of-dicts to ``(N, 33, 3)`` float32 array."""
    n = len(frames)
    tensor = np.zeros((n, LANDMARK_COUNT, 3), dtype=np.float64)
    for i, frame in enumerate(frames):
        landmarks = frame.get("landmarks", [])
        for j, lm in enumerate(landmarks):
            if j >= LANDMARK_COUNT:
                break
            tensor[i, j, 0] = float(lm.get("x", 0.0))
            tensor[i, j, 1] = float(lm.get("y", 0.0))
            tensor[i, j, 2] = float(lm.get("z", 0.0))
    return tensor


def _tensor_to_frames(
    tensor: np.ndarray,
    original_frames: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Write *tensor* back into a copy of *original_frames*."""
    result: list[dict[str, Any]] = []
    for i, frame in enumerate(original_frames):
        landmarks = []
        for j in range(LANDMARK_COUNT):
            landmarks.append(
                {
                    "x": float(tensor[i, j, 0]),
                    "y": float(tensor[i, j, 1]),
                    "z": float(tensor[i, j, 2]),
                }
            )
        result.append({"frame": frame.get("frame", i), "landmarks": landmarks})
    return result


def _virtual_pos(tensor_frame: np.ndarray, node: int | str) -> np.ndarray:
    """Return the 3-d position of a landmark or virtual node."""
    if isinstance(node, int):
        return tensor_frame[node].copy()
    if node == "hip_center":
        return (tensor_frame[23] + tensor_frame[24]) / 2.0
    if node == "shoulder_center":
        return (tensor_frame[11] + tensor_frame[12]) / 2.0
    raise ValueError(f"Unknown virtual node: {node}")


def _segment_length(tensor_frame: np.ndarray, parent: int | str, child: int | str) -> float:
    """Euclidean distance between parent and child in a single frame."""
    p = _virtual_pos(tensor_frame, parent)
    c = _virtual_pos(tensor_frame, child)
    return float(np.linalg.norm(c - p))


def _compute_median_segment_lengths(tensor: np.ndarray) -> dict[str, float]:
    """Compute median bone length for each segment across all frames."""
    lengths_per_segment: dict[str, list[float]] = {name: [] for name in _SEGMENT_NAMES}
    for frame_idx in range(tensor.shape[0]):
        frame = tensor[frame_idx]
        for name, parent, child in SKELETON_SEGMENTS:
            length = _segment_length(frame, parent, child)
            if np.isfinite(length) and length > _MIN_SEGMENT_LENGTH:
                lengths_per_segment[name].append(length)

    return {
        name: float(np.median(values)) if values else 0.0
        for name, values in lengths_per_segment.items()
    }


def _compute_segment_ratios(
    ref_lengths: dict[str, float],
    user_lengths: dict[str, float],
    config: ProportionNormalizationConfig,
) -> dict[str, float]:
    """Compute user/ref ratio for each segment, clamped to config bounds."""
    ratios: dict[str, float] = {}
    for name in _SEGMENT_NAMES:
        ref_len = ref_lengths.get(name, 0.0)
        user_len = user_lengths.get(name, 0.0)
        if ref_len < _MIN_SEGMENT_LENGTH or user_len < _MIN_SEGMENT_LENGTH:
            ratios[name] = 1.0
        else:
            ratios[name] = max(config.ratio_min, min(config.ratio_max, user_len / ref_len))
    return ratios


def _normalize_frame(
    ref_frame: np.ndarray,
    user_frame: np.ndarray,
    ratios: dict[str, float],
) -> None:
    """Rescale *ref_frame* in-place using hierarchical bone-length scaling.

    1. Translate ref hip_center → user hip_center.
    2. Save translated positions as *original* (direction vectors are always
       computed from this snapshot so that earlier segment moves don't distort
       later bone directions).
    3. Walk skeleton tree root-to-leaf, scaling each original direction vector
       and placing the child relative to the already-resolved parent position.
    4. Scale face landmarks relative to shoulder_center using torso ratio.
    """
    user_hip_center = _virtual_pos(user_frame, "hip_center")
    ref_hip_center = _virtual_pos(ref_frame, "hip_center")
    translation = user_hip_center - ref_hip_center

    # Translate entire ref skeleton so hip centers align
    ref_frame[:, :] += translation

    # Snapshot after translation – direction vectors always come from here
    original = ref_frame.copy()

    # Track resolved positions for virtual and real nodes
    resolved: dict[int | str, np.ndarray] = {
        "hip_center": user_hip_center.copy(),
    }

    for seg_name, parent, child in SKELETON_SEGMENTS:
        # Resolved parent position (placed by a previous segment)
        if parent in resolved:
            parent_resolved = resolved[parent]
        elif isinstance(parent, int):
            parent_resolved = ref_frame[parent].copy()
        else:
            parent_resolved = _virtual_pos(ref_frame, parent)

        # Direction vector from ORIGINAL (translated-only) positions
        orig_parent_pos = (
            _virtual_pos(original, parent) if isinstance(parent, str) else original[parent]
        )
        orig_child_pos = (
            _virtual_pos(original, child) if isinstance(child, str) else original[child]
        )
        vec = orig_child_pos - orig_parent_pos

        ratio = ratios.get(seg_name, 1.0)
        new_child_pos = parent_resolved + vec * ratio

        # Write back real landmarks; virtual nodes only go into `resolved`
        if isinstance(child, int):
            ref_frame[child] = new_child_pos

        resolved[child] = new_child_pos

    # Scale face landmarks (0-10) relative to resolved shoulder_center
    shoulder_center = resolved.get("shoulder_center")
    if shoulder_center is not None:
        torso_ratio = ratios.get("torso", 1.0)
        for lm_id in _FACE_LANDMARK_IDS:
            vec = original[lm_id] - _virtual_pos(original, "shoulder_center")
            ref_frame[lm_id] = shoulder_center + vec * torso_ratio
