"""Tests for serve-pose DTW feature filling."""

from __future__ import annotations

import numpy as np
import pytest

from ai.apps.serve_pose.pipeline import dtw


def test_fill_missing_features_interpolates_single_middle_gap() -> None:
    features = [
        np.array([0.0, 0.0], dtype=float),
        None,
        np.array([10.0, 20.0], dtype=float),
    ]

    filled = dtw._fill_missing_features(features, label="user")

    expected = np.array(
        [
            [0.0, 0.0],
            [5.0, 10.0],
            [10.0, 20.0],
        ],
        dtype=float,
    )
    np.testing.assert_allclose(np.array(filled), expected)


def test_fill_missing_features_interpolates_consecutive_middle_gaps() -> None:
    features = [
        np.array([0.0, 0.0], dtype=float),
        None,
        None,
        np.array([9.0, 6.0], dtype=float),
    ]

    filled = dtw._fill_missing_features(features, label="reference")

    expected = np.array(
        [
            [0.0, 0.0],
            [3.0, 2.0],
            [6.0, 4.0],
            [9.0, 6.0],
        ],
        dtype=float,
    )
    np.testing.assert_allclose(np.array(filled), expected)


def test_fill_missing_features_uses_nearest_valid_value_for_edges() -> None:
    features = [
        None,
        None,
        np.array([2.0, 4.0], dtype=float),
        None,
        np.array([8.0, 10.0], dtype=float),
        None,
    ]

    filled = dtw._fill_missing_features(features, label="user")

    expected = np.array(
        [
            [2.0, 4.0],
            [2.0, 4.0],
            [2.0, 4.0],
            [5.0, 7.0],
            [8.0, 10.0],
            [8.0, 10.0],
        ],
        dtype=float,
    )
    np.testing.assert_allclose(np.array(filled), expected)


def test_fill_missing_features_raises_when_all_features_missing() -> None:
    with pytest.raises(RuntimeError, match="No valid pose features extracted for user sequence"):
        dtw._fill_missing_features([None, None, None], label="user")
