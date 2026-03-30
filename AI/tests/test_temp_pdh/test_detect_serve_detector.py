from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "detect_serve.py"
MODULE_NAME = "test_detect_serve_runtime_module"

SPEC = importlib.util.spec_from_file_location(MODULE_NAME, MODULE_PATH)
assert SPEC is not None
assert SPEC.loader is not None
detect_serve = importlib.util.module_from_spec(SPEC)
sys.modules[MODULE_NAME] = detect_serve
SPEC.loader.exec_module(detect_serve)


class PredictorStub:
    def __init__(self, outputs: list[np.ndarray]) -> None:
        self.outputs = outputs
        self.calls = 0

    def __call__(self, _: np.ndarray) -> np.ndarray:
        self.calls += 1
        if not self.outputs:
            return np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        idx = min(self.calls - 1, len(self.outputs) - 1)
        return self.outputs[idx]


def _make_movenet_keypoints() -> np.ndarray:
    keypoints = np.zeros((1, 1, 17, 3), dtype=np.float32)
    for idx in range(17):
        keypoints[0, 0, idx, 0] = 0.1 + idx * 0.01
        keypoints[0, 0, idx, 1] = 0.2 + idx * 0.01
        keypoints[0, 0, idx, 2] = 1.0

    for idx in (1, 2, 3, 4):
        keypoints[0, 0, idx, 2] = 0.0

    return keypoints


def _make_serve_event(frame_id: int, probability: float = 0.99) -> detect_serve.ServeEvent:
    return detect_serve.ServeEvent(frame_id=frame_id, serve_probability=probability)


def test_build_feature_vector_left_handed_flip() -> None:
    keypoints = _make_movenet_keypoints()

    right = detect_serve.build_feature_vector(keypoints, left_handed=False)
    left = detect_serve.build_feature_vector(keypoints, left_handed=True)

    assert right is not None
    assert left is not None
    assert right.shape == (26,)
    assert left.shape == (26,)
    np.testing.assert_allclose(left[0::2], right[0::2])
    np.testing.assert_allclose(left[1::2], 1.0 - right[1::2])


def test_build_feature_vector_returns_none_when_valid_keypoints_are_short() -> None:
    keypoints = _make_movenet_keypoints()
    keypoints[0, 0, 5, 2] = 0.0

    feature = detect_serve.build_feature_vector(keypoints, left_handed=False)

    assert feature is None


def test_build_feature_vector_wrist_confidence_cases() -> None:
    for wrist_index in (9, 10):
        for confidence, expect_none in ((0.0, True), (0.01, False), (0.05, False)):
            keypoints = _make_movenet_keypoints()
            keypoints[0, 0, wrist_index, 2] = confidence

            feature = detect_serve.build_feature_vector(keypoints, left_handed=False)

            if expect_none:
                assert feature is None
            else:
                assert feature is not None
                assert feature.shape == (26,)


def test_build_feature_vector_uses_fixed_keypoint_indices() -> None:
    baseline_keypoints = _make_movenet_keypoints()
    baseline = detect_serve.build_feature_vector(baseline_keypoints, left_handed=False)

    keypoints = _make_movenet_keypoints()
    keypoints[0, 0, 1, 2] = 0.01
    keypoints[0, 0, 1, 0] = 0.99
    keypoints[0, 0, 1, 1] = 0.01

    feature = detect_serve.build_feature_vector(keypoints, left_handed=False)

    assert baseline is not None
    assert feature is not None
    np.testing.assert_allclose(feature, baseline)


def test_build_feature_vector_hold_recovers_wrist_missing() -> None:
    hold_state = detect_serve.FeatureHoldState()
    initial_keypoints = _make_movenet_keypoints()
    initial_feature = detect_serve.build_feature_vector(
        initial_keypoints,
        left_handed=False,
        hold_state=hold_state,
    )

    next_keypoints = _make_movenet_keypoints()
    next_keypoints[0, 0, 9, 2] = 0.0
    recovered_feature = detect_serve.build_feature_vector(
        next_keypoints,
        left_handed=False,
        hold_state=hold_state,
    )

    assert initial_feature is not None
    assert recovered_feature is not None
    np.testing.assert_allclose(recovered_feature[10:12], initial_feature[10:12])


def test_build_feature_vector_hold_returns_none_without_history() -> None:
    hold_state = detect_serve.FeatureHoldState()
    keypoints = _make_movenet_keypoints()
    keypoints[0, 0, 9, 2] = 0.0

    feature = detect_serve.build_feature_vector(
        keypoints,
        left_handed=False,
        hold_state=hold_state,
    )

    assert feature is None


def test_build_feature_vector_hold_expires_after_max_frames() -> None:
    hold_state = detect_serve.FeatureHoldState()
    warmup_keypoints = _make_movenet_keypoints()
    warmup_feature = detect_serve.build_feature_vector(
        warmup_keypoints,
        left_handed=False,
        hold_state=hold_state,
    )
    assert warmup_feature is not None

    missing_wrist = _make_movenet_keypoints()
    missing_wrist[0, 0, 9, 2] = 0.0
    for _ in range(detect_serve.FEATURE_HOLD_MAX_FRAMES):
        feature = detect_serve.build_feature_vector(
            missing_wrist,
            left_handed=False,
            hold_state=hold_state,
        )
        assert feature is not None

    expired_feature = detect_serve.build_feature_vector(
        missing_wrist,
        left_handed=False,
        hold_state=hold_state,
    )
    assert expired_feature is None


def test_build_feature_vector_left_handed_hold_keeps_flipped_x() -> None:
    hold_state = detect_serve.FeatureHoldState()
    initial_keypoints = _make_movenet_keypoints()
    initial_feature = detect_serve.build_feature_vector(
        initial_keypoints,
        left_handed=True,
        hold_state=hold_state,
    )
    assert initial_feature is not None

    missing_wrist = _make_movenet_keypoints()
    missing_wrist[0, 0, 10, 2] = 0.0
    held_feature = detect_serve.build_feature_vector(
        missing_wrist,
        left_handed=True,
        hold_state=hold_state,
    )

    assert held_feature is not None
    np.testing.assert_allclose(held_feature, initial_feature)


def test_short_video_result_sets_insufficient_data_true() -> None:
    predictor = PredictorStub([np.array([0.0, 0.0, 0.0, 0.99], dtype=np.float32)])
    detector = detect_serve.ServeDetector(
        predictor, window_size=30, threshold=0.98, cooldown_frames=60
    )
    feature = np.ones(26, dtype=np.float32)

    for frame_id in range(1, 30):
        detector.update(frame_id, feature)

    result = detector.to_result(
        video_path=Path("dummy.mp4"),
        frame_count=29,
        left_handed=False,
        input_scale="auto",
    )

    assert predictor.calls == 0
    assert result["serve_detected"] is False
    assert result["insufficient_data"] is True
    assert "valid_frame_count(29) < window_size(30)" in result["insufficient_reason"]


def test_exact_window_triggers_first_inference() -> None:
    predictor = PredictorStub([np.array([0.0, 0.0, 0.0, 0.99], dtype=np.float32)])
    detector = detect_serve.ServeDetector(
        predictor, window_size=30, threshold=0.98, cooldown_frames=60
    )
    feature = np.ones(26, dtype=np.float32)

    for frame_id in range(1, 31):
        detector.update(frame_id, feature)

    result = detector.to_result(
        video_path=Path("dummy.mp4"),
        frame_count=30,
        left_handed=False,
        input_scale="auto",
    )

    assert predictor.calls == 1
    assert result["window_count"] == 1
    assert result["serve_count"] == 1
    assert result["serve_events"][0]["frame_id"] == 30
    assert result["insufficient_data"] is False


def test_threshold_and_cooldown_gate_serve_events() -> None:
    predictor = PredictorStub([np.array([0.0, 0.0, 0.0, 0.99], dtype=np.float32)])
    detector = detect_serve.ServeDetector(
        predictor, window_size=1, threshold=0.95, cooldown_frames=2
    )
    feature = np.ones(26, dtype=np.float32)

    for frame_id in range(1, 5):
        detector.update(frame_id, feature)

    result = detector.to_result(
        video_path=Path("dummy.mp4"),
        frame_count=4,
        left_handed=False,
        input_scale="auto",
    )

    assert predictor.calls == 4
    assert result["serve_count"] == 2
    assert [event["frame_id"] for event in result["serve_events"]] == [1, 4]


def test_invalid_frames_are_skipped_from_window_pool() -> None:
    predictor = PredictorStub([np.array([0.0, 0.0, 0.0, 0.99], dtype=np.float32)])
    detector = detect_serve.ServeDetector(
        predictor, window_size=2, threshold=0.98, cooldown_frames=60
    )
    feature = np.ones(26, dtype=np.float32)

    detector.update(1, feature)
    detector.update(2, None)
    detector.update(3, feature)

    result = detector.to_result(
        video_path=Path("dummy.mp4"),
        frame_count=3,
        left_handed=False,
        input_scale="auto",
    )

    assert predictor.calls == 1
    assert result["valid_frame_count"] == 2
    assert result["window_count"] == 1
    assert result["serve_count"] == 1


def test_build_serve_clip_records_create_two_clips_for_two_events() -> None:
    records = detect_serve._build_serve_clip_records(
        [_make_serve_event(100), _make_serve_event(200)],
        frame_count=300,
    )
    start_offset = int(detect_serve.SERVE_CLIP_START_OFFSET_FRAMES)
    end_offset = int(detect_serve.SERVE_CLIP_END_OFFSET_FRAMES)

    assert len(records) == 2
    assert [record.event_frame_id for record in records] == [100, 200]
    assert [(record.clip_start_frame, record.clip_end_frame) for record in records] == [
        (max(1, 100 - start_offset), min(300, 100 + end_offset)),
        (max(1, 200 - start_offset), min(300, 200 + end_offset)),
    ]
    assert [record.skipped_reason for record in records] == ["", ""]


def test_collect_serve_clips_creates_two_records_for_two_events() -> None:
    original_export = detect_serve._export_serve_clips

    def fake_export(
        *,
        video_path: Path,
        serve_clips_dir: Path,
        clip_records: list[detect_serve.ServeClipRecord],
        crop_person: bool = False,
        crop_width: int = 360,
        crop_height: int = 800,
        frame_person_boxes: list[tuple[int, int, int, int] | None] | None = None,
        analysis_id: str | None = None,
    ) -> list[detect_serve.ServeClipRecord]:
        assert video_path == Path("dummy.mp4")
        assert serve_clips_dir == Path("clips")
        assert crop_person is False
        assert crop_width == 360
        assert crop_height == 800
        assert frame_person_boxes is None
        assert analysis_id is None
        for index, record in enumerate(clip_records, start=1):
            record.clip_path = str(
                serve_clips_dir
                / f"serve_{index}_{record.clip_start_frame}_{record.clip_end_frame}.mp4"
            )
            record.skipped_reason = ""
        return clip_records

    detect_serve._export_serve_clips = fake_export
    try:
        clips = detect_serve._collect_serve_clips(
            video_path=Path("dummy.mp4"),
            serve_events=[_make_serve_event(100), _make_serve_event(200)],
            frame_count=300,
            serve_clips_dir=Path("clips"),
        )
    finally:
        detect_serve._export_serve_clips = original_export

    assert len(clips) == 2
    assert [clip["event_frame_id"] for clip in clips] == [100, 200]
    start_offset = int(detect_serve.SERVE_CLIP_START_OFFSET_FRAMES)
    end_offset = int(detect_serve.SERVE_CLIP_END_OFFSET_FRAMES)
    expected_ranges = [
        (max(1, 100 - start_offset), min(300, 100 + end_offset)),
        (max(1, 200 - start_offset), min(300, 200 + end_offset)),
    ]
    assert [clip["clip_path"] for clip in clips] == [
        str(Path("clips") / f"serve_1_{expected_ranges[0][0]}_{expected_ranges[0][1]}.mp4"),
        str(Path("clips") / f"serve_2_{expected_ranges[1][0]}_{expected_ranges[1][1]}.mp4"),
    ]
    assert [clip["skipped_reason"] for clip in clips] == ["", ""]


def test_build_serve_clip_records_clamps_front_boundary() -> None:
    records = detect_serve._build_serve_clip_records([_make_serve_event(50)], frame_count=400)

    assert len(records) == 1
    assert records[0].clip_start_frame == 1
    assert records[0].clip_end_frame == min(
        400,
        50 + int(detect_serve.SERVE_CLIP_END_OFFSET_FRAMES),
    )
    assert records[0].skipped_reason == ""


def test_build_serve_clip_records_clamps_back_boundary() -> None:
    records = detect_serve._build_serve_clip_records([_make_serve_event(95)], frame_count=100)

    assert len(records) == 1
    assert records[0].clip_start_frame == 25
    assert records[0].clip_end_frame == 100
    assert records[0].skipped_reason == ""


def test_build_serve_clip_records_skips_when_range_invalid_after_clamp() -> None:
    records = detect_serve._build_serve_clip_records([_make_serve_event(20)], frame_count=0)

    assert len(records) == 1
    assert records[0].clip_start_frame == 1
    assert records[0].clip_end_frame == 0
    assert records[0].clip_path == ""
    assert "invalid_range_after_clamp" in records[0].skipped_reason


def test_collect_serve_clips_returns_empty_when_option_is_not_set() -> None:
    clips = detect_serve._collect_serve_clips(
        video_path=Path("dummy.mp4"),
        serve_events=[_make_serve_event(100)],
        frame_count=300,
        serve_clips_dir=None,
    )

    assert clips == []


def test_normalize_yolo_rows_handles_shapes_and_transpose() -> None:
    assert detect_serve._normalize_yolo_rows(np.array([1.0, 2.0], dtype=np.float32)) is None

    rows_2d = np.zeros((4, 6), dtype=np.float32)
    normalized_2d = detect_serve._normalize_yolo_rows(rows_2d)
    assert normalized_2d is not None
    assert normalized_2d.shape == (4, 6)

    rows_3d = np.zeros((1, 6, 10), dtype=np.float32)
    normalized_3d = detect_serve._normalize_yolo_rows(rows_3d)
    assert normalized_3d is not None
    assert normalized_3d.shape == (10, 6)


def test_stage_progress_logger_logs_5pct_boundaries_once(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO", logger=detect_serve.__name__)
    progress = detect_serve.StageProgressLogger(
        stage="pass2_process",
        analysis_id="analysis-1",
        total=20,
    )

    progress.start()
    for processed in range(1, 21):
        progress.progress(processed)
    progress.ok(processed=20, detail="done")

    stage_messages = [
        record.getMessage()
        for record in caplog.records
        if "cycle=detect_serve" in record.getMessage()
        and "stage=pass2_process" in record.getMessage()
    ]
    assert stage_messages
    assert "status=start" in stage_messages[0]
    assert "status=ok" in stage_messages[-1]

    progress_boundaries = [
        int(message.split("progress_pct=")[1].split()[0])
        for message in stage_messages
        if "status=progress" in message
    ]
    expected_boundaries = list(range(5, 101, 5))
    assert progress_boundaries == expected_boundaries
    for message in stage_messages:
        assert "stage=" in message
        assert "status=" in message
        assert "progress_pct=" in message
        assert "processed=" in message
        assert "total=" in message
        assert "elapsed_ms=" in message


def test_collect_pass1_candidates_emits_progress_by_5pct(caplog: pytest.LogCaptureFixture) -> None:
    class FakeCap:
        def __init__(self, frame_count: int) -> None:
            self._frame_count = frame_count
            self._index = 0

        def isOpened(self) -> bool:  # noqa: N802
            return self._index < self._frame_count

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self._index >= self._frame_count:
                return False, None
            self._index += 1
            return True, np.zeros((10, 10, 3), dtype=np.uint8)

    caplog.set_level("INFO", logger=detect_serve.__name__)
    progress = detect_serve.StageProgressLogger(
        stage="pass1_collect",
        analysis_id="analysis-2",
        total=20,
    )
    progress.start()
    frame_candidates, frame_count = detect_serve._collect_pass1_candidates(
        cap=FakeCap(20),
        detect_person=lambda _frame: [],
        progress_logger=progress,
    )
    progress.ok(processed=frame_count)

    assert frame_count == 20
    assert len(frame_candidates) == 20
    boundaries = [
        int(record.getMessage().split("progress_pct=")[1].split()[0])
        for record in caplog.records
        if "stage=pass1_collect" in record.getMessage()
        and "status=progress" in record.getMessage()
    ]
    assert boundaries == list(range(5, 101, 5))


def test_parse_yolo_row_supports_three_output_formats() -> None:
    row_6 = np.array([1.0, 2.0, 3.0, 4.0, 0.7, 2.0], dtype=np.float32)
    class_id_6, conf_6, x1_6, y1_6, x2_6, y2_6 = detect_serve._parse_yolo_row(row_6, row_width=6)
    assert class_id_6 == 2
    assert np.isclose(conf_6, 0.7)
    assert (x1_6, y1_6, x2_6, y2_6) == (1.0, 2.0, 3.0, 4.0)

    row_85 = np.zeros(85, dtype=np.float32)
    row_85[:5] = np.array([10.0, 20.0, 4.0, 6.0, 0.5], dtype=np.float32)
    row_85[5 + 3] = 0.8
    class_id_85, conf_85, x1_85, y1_85, x2_85, y2_85 = detect_serve._parse_yolo_row(
        row_85, row_width=85
    )
    assert class_id_85 == 3
    assert np.isclose(conf_85, 0.4)
    assert (x1_85, y1_85, x2_85, y2_85) == (8.0, 17.0, 12.0, 23.0)

    row_other = np.array([10.0, 20.0, 4.0, 6.0, 0.1, 0.6, 0.2], dtype=np.float32)
    class_id_other, conf_other, x1_other, y1_other, x2_other, y2_other = (
        detect_serve._parse_yolo_row(row_other, row_width=7)
    )
    assert class_id_other == 1
    assert np.isclose(conf_other, 0.6)
    assert (x1_other, y1_other, x2_other, y2_other) == (8.0, 17.0, 12.0, 23.0)


def test_decode_yolo_predictions_skips_nms_for_single_candidate() -> None:
    original_cv2 = detect_serve.cv2

    class FakeDnn:
        @staticmethod
        def NMSBoxes(*args: object, **kwargs: object) -> object:  # noqa: N802
            del args
            del kwargs
            raise AssertionError("NMS must not be called for a single candidate.")

    class FakeCv2:
        dnn = FakeDnn()

    detect_serve.cv2 = FakeCv2()
    prediction = np.array(
        [
            [10.0, 20.0, 30.0, 40.0, 0.9, 0.0],  # valid person candidate
            [15.0, 25.0, 35.0, 45.0, 0.9, 1.0],  # non-person candidate (filtered out)
        ],
        dtype=np.float32,
    )
    try:
        detections = detect_serve._decode_yolo_predictions(
            prediction,
            scale=1.0,
            pad_x=0,
            pad_y=0,
            image_width=200,
            image_height=120,
        )
    finally:
        detect_serve.cv2 = original_cv2

    assert len(detections) == 1
    assert detections[0].box == (10, 20, 30, 40)
    assert np.isclose(detections[0].confidence, 0.9)


def test_detect_person_boxes_in_region_fast_path_for_full_frame() -> None:
    frame = np.zeros((64, 96, 3), dtype=np.uint8)
    detections = [detect_serve.PersonDetection(box=(1, 2, 3, 4), confidence=0.5)]

    def fake_detect_person(roi: np.ndarray) -> list[detect_serve.PersonDetection]:
        assert roi is frame
        return detections

    mapped = detect_serve._detect_person_boxes_in_region(
        frame,
        detect_person=fake_detect_person,
        region=(0, 0, 96, 64),
    )

    assert mapped is detections


def test_process_single_frame_pose_reject_not_counted_when_hold_recovers() -> None:
    original_select = detect_serve._select_person_box_with_fallback
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_torso_valid = detect_serve._is_torso_pose_valid
    original_build_feature = detect_serve.build_feature_vector
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            return None

        def discard(self, keypoints: tuple[str, ...]) -> None:
            return None

    torso_states = [False, True]
    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._select_person_box_with_fallback = lambda frame, detect_person, last_person_box: (
        (10, 10, 80, 180),
        "tracked",
    )

    def fake_is_candidate_bbox_valid(
        candidate_box: tuple[int, int, int, int],
        *,
        frame_width: int,
        frame_height: int,
        last_good_box: tuple[int, int, int, int] | None,
        target_width: int,
        target_height: int,
    ) -> tuple[bool, str]:
        return True, "ok"

    detect_serve._is_candidate_bbox_valid = fake_is_candidate_bbox_valid
    detect_serve._is_torso_pose_valid = lambda _keypoints: torso_states.pop(0)
    detect_serve.build_feature_vector = (
        lambda keypoints_with_scores, left_handed=False, hold_state=None: np.ones(
            26, dtype=np.float32
        )
    )

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(
        last_person_box=None,
        last_good_yolo_box=(5, 5, 90, 190),
        hold_remaining=1,
        extractor=None,
    )
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        output = detect_serve._process_single_frame(
            np.zeros((240, 320, 3), dtype=np.uint8),
            frame_id=1,
            yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
            detector=detector,
            tracking_state=tracking_state,
            counters=counters,
            movenet_path=Path("dummy.tflite"),
            input_scale="auto",
            left_handed=False,
        )
    finally:
        detect_serve._select_person_box_with_fallback = original_select
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve._is_torso_pose_valid = original_torso_valid
        detect_serve.build_feature_vector = original_build_feature
        detect_serve.MoveNetPoseExtractor = original_extractor_cls

    assert output.feature_vector is not None
    assert output.box_status.startswith("pose_reject->hold:")
    assert counters.pose_rejected_frames == 0


def test_process_single_frame_pose_reject_counted_when_hold_fails() -> None:
    original_select = detect_serve._select_person_box_with_fallback
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_torso_valid = detect_serve._is_torso_pose_valid
    original_build_feature = detect_serve.build_feature_vector
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            return None

        def discard(self, keypoints: tuple[str, ...]) -> None:
            return None

    torso_states = [False, False]
    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._select_person_box_with_fallback = lambda frame, detect_person, last_person_box: (
        (10, 10, 80, 180),
        "tracked",
    )

    def fake_is_candidate_bbox_valid(
        candidate_box: tuple[int, int, int, int],
        *,
        frame_width: int,
        frame_height: int,
        last_good_box: tuple[int, int, int, int] | None,
        target_width: int,
        target_height: int,
    ) -> tuple[bool, str]:
        return True, "ok"

    detect_serve._is_candidate_bbox_valid = fake_is_candidate_bbox_valid
    detect_serve._is_torso_pose_valid = lambda _keypoints: torso_states.pop(0)
    detect_serve.build_feature_vector = (
        lambda keypoints_with_scores, left_handed=False, hold_state=None: np.ones(
            26, dtype=np.float32
        )
    )

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(
        last_person_box=None,
        last_good_yolo_box=(5, 5, 90, 190),
        hold_remaining=1,
        extractor=None,
    )
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        output = detect_serve._process_single_frame(
            np.zeros((240, 320, 3), dtype=np.uint8),
            frame_id=1,
            yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
            detector=detector,
            tracking_state=tracking_state,
            counters=counters,
            movenet_path=Path("dummy.tflite"),
            input_scale="auto",
            left_handed=False,
        )
    finally:
        detect_serve._select_person_box_with_fallback = original_select
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve._is_torso_pose_valid = original_torso_valid
        detect_serve.build_feature_vector = original_build_feature
        detect_serve.MoveNetPoseExtractor = original_extractor_cls

    assert output.feature_vector is None
    assert output.box_status == "hold_pose_invalid"
    assert counters.pose_rejected_frames == 1


def test_process_single_frame_hold_only_failure_counts_pose_reject() -> None:
    original_select = detect_serve._select_person_box_with_fallback
    original_torso_valid = detect_serve._is_torso_pose_valid
    original_build_feature = detect_serve.build_feature_vector
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            return None

        def discard(self, keypoints: tuple[str, ...]) -> None:
            return None

    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._select_person_box_with_fallback = lambda frame, detect_person, last_person_box: (
        None,
        "miss",
    )
    detect_serve._is_torso_pose_valid = lambda _keypoints: False
    detect_serve.build_feature_vector = (
        lambda keypoints_with_scores, left_handed=False, hold_state=None: np.ones(
            26, dtype=np.float32
        )
    )

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(
        last_person_box=None,
        last_good_yolo_box=(5, 5, 90, 190),
        hold_remaining=1,
        extractor=None,
    )
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        output = detect_serve._process_single_frame(
            np.zeros((240, 320, 3), dtype=np.uint8),
            frame_id=1,
            yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
            detector=detector,
            tracking_state=tracking_state,
            counters=counters,
            movenet_path=Path("dummy.tflite"),
            input_scale="auto",
            left_handed=False,
        )
    finally:
        detect_serve._select_person_box_with_fallback = original_select
        detect_serve._is_torso_pose_valid = original_torso_valid
        detect_serve.build_feature_vector = original_build_feature
        detect_serve.MoveNetPoseExtractor = original_extractor_cls

    assert output.feature_vector is None
    assert output.box_status == "hold_pose_invalid"
    assert counters.pose_rejected_frames == 1


def test_process_single_frame_valid_bbox_is_reflected_in_outputs() -> None:
    original_select = detect_serve._select_person_box_with_fallback
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_torso_valid = detect_serve._is_torso_pose_valid
    original_build_feature = detect_serve.build_feature_vector
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    selected_box = (10, 10, 80, 180)

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            del frame
            del crop_box
            return None

        def discard(self, keypoints: tuple[str, ...]) -> None:
            del keypoints
            return None

    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._select_person_box_with_fallback = lambda frame, detect_person, last_person_box: (
        selected_box,
        "tracked",
    )
    detect_serve._is_candidate_bbox_valid = lambda *args, **kwargs: (True, "ok")
    detect_serve._is_torso_pose_valid = lambda _keypoints: True
    detect_serve.build_feature_vector = (
        lambda keypoints_with_scores, left_handed=False, hold_state=None: np.ones(
            26, dtype=np.float32
        )
    )

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(
        last_person_box=None,
        last_good_yolo_box=None,
        hold_remaining=0,
        extractor=None,
    )
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        output = detect_serve._process_single_frame(
            np.zeros((240, 320, 3), dtype=np.uint8),
            frame_id=1,
            yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
            detector=detector,
            tracking_state=tracking_state,
            counters=counters,
            movenet_path=Path("dummy.tflite"),
            input_scale="auto",
            left_handed=False,
        )
    finally:
        detect_serve._select_person_box_with_fallback = original_select
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve._is_torso_pose_valid = original_torso_valid
        detect_serve.build_feature_vector = original_build_feature
        detect_serve.MoveNetPoseExtractor = original_extractor_cls

    assert output.pose_crop_box == selected_box
    assert output.clip_person_box == selected_box
    assert output.box_status == "candidate"
    assert output.feature_vector is not None
    assert counters.bbox_rejected_frames == 0


def test_process_single_frame_rejected_bbox_is_not_included_in_clip_person_box() -> None:
    original_select = detect_serve._select_person_box_with_fallback
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    rejected_box = (30, 20, 120, 180)

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            del frame
            del crop_box
            return None

        def discard(self, keypoints: tuple[str, ...]) -> None:
            del keypoints
            return None

    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._select_person_box_with_fallback = lambda frame, detect_person, last_person_box: (
        rejected_box,
        "tracked",
    )
    detect_serve._is_candidate_bbox_valid = lambda *args, **kwargs: (False, "center_jump")

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(
        last_person_box=None,
        last_good_yolo_box=None,
        hold_remaining=0,
        extractor=None,
    )
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        output = detect_serve._process_single_frame(
            np.zeros((240, 320, 3), dtype=np.uint8),
            frame_id=1,
            yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
            detector=detector,
            tracking_state=tracking_state,
            counters=counters,
            movenet_path=Path("dummy.tflite"),
            input_scale="auto",
            left_handed=False,
        )
    finally:
        detect_serve._select_person_box_with_fallback = original_select
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve.MoveNetPoseExtractor = original_extractor_cls

    assert output.pose_crop_box is None
    assert output.clip_person_box is None
    assert output.box_status == "rejected:center_jump"
    assert output.feature_vector is None
    assert counters.bbox_rejected_frames == 1


def test_process_single_frame_forced_seed_invalid_bbox_skips_without_extract() -> None:
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            del model_path
            del input_scale
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            del frame
            del crop_box
            raise AssertionError("extract must not run for rejected seed bbox")

        def discard(self, keypoints: tuple[str, ...]) -> None:
            del keypoints
            return None

    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._is_candidate_bbox_valid = (
        lambda *args, **kwargs: (False, "width_overflow_after_height_resize")
    )

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(extractor=None)
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        output = detect_serve._process_single_frame(
            np.zeros((240, 320, 3), dtype=np.uint8),
            frame_id=1,
            yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
            detector=detector,
            tracking_state=tracking_state,
            counters=counters,
            movenet_path=Path("dummy.tflite"),
            input_scale="auto",
            left_handed=False,
            forced_person_box=(10, 10, 190, 110),
        )
    finally:
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve.MoveNetPoseExtractor = original_extractor_cls

    assert output.feature_vector is None
    assert output.pose_crop_box is None
    assert output.box_status == "seed_rejected:width_overflow_after_height_resize"
    assert counters.bbox_rejected_frames == 1
    assert counters.pose_rejected_frames == 0


def test_process_single_frame_forced_seed_recoverable_extract_error_is_skipped() -> None:
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            del model_path
            del input_scale
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            del frame
            del crop_box
            raise ValueError("width_overflow_after_height_resize")

        def discard(self, keypoints: tuple[str, ...]) -> None:
            del keypoints
            return None

    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._is_candidate_bbox_valid = lambda *args, **kwargs: (True, "ok")

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(extractor=None)
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        output = detect_serve._process_single_frame(
            np.zeros((240, 320, 3), dtype=np.uint8),
            frame_id=1,
            yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
            detector=detector,
            tracking_state=tracking_state,
            counters=counters,
            movenet_path=Path("dummy.tflite"),
            input_scale="auto",
            left_handed=False,
            forced_person_box=(20, 20, 100, 190),
        )
    finally:
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve.MoveNetPoseExtractor = original_extractor_cls

    assert output.feature_vector is None
    assert output.box_status == "seed_extract_skip:width_overflow_after_height_resize"
    assert counters.pose_rejected_frames == 1
    assert counters.bbox_rejected_frames == 0


def test_process_single_frame_forced_seed_non_recoverable_value_error_is_raised() -> None:
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_extractor_cls = detect_serve.MoveNetPoseExtractor

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            del model_path
            del input_scale
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            del frame
            del crop_box
            raise ValueError("unexpected")

        def discard(self, keypoints: tuple[str, ...]) -> None:
            del keypoints
            return None

    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve._is_candidate_bbox_valid = lambda *args, **kwargs: (True, "ok")

    counters = detect_serve.DetectionCounters()
    tracking_state = detect_serve.TrackingState(extractor=None)
    detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    try:
        with pytest.raises(ValueError, match="unexpected"):
            detect_serve._process_single_frame(
                np.zeros((240, 320, 3), dtype=np.uint8),
                frame_id=1,
                yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
                detector=detector,
                tracking_state=tracking_state,
                counters=counters,
                movenet_path=Path("dummy.tflite"),
                input_scale="auto",
                left_handed=False,
                forced_person_box=(20, 20, 100, 190),
            )
    finally:
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve.MoveNetPoseExtractor = original_extractor_cls


def test_run_detection_seed_path_recoverable_extract_error_does_not_crash() -> None:
    json_path = (
        ROOT_DIR
        / "temp_pdh"
        / "tennis-serve-extractor"
        / "_tmp_run_detection_seed_recoverable.json"
    )
    forced_box = (10, 10, 90, 180)
    args = argparse.Namespace(
        video="dummy.mp4",
        yolo="dummy.onnx",
        movenet="dummy.tflite",
        rnn="dummy.h5",
        json_out=str(json_path),
        serve_clips_dir="",
        debug_video_out="",
        debug_crop_video_out="",
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
        left_handed=False,
        input_scale="auto",
        target_seed_frame_time_ms=0.0,
        target_seed_bbox_x=float(forced_box[0]),
        target_seed_bbox_y=float(forced_box[1]),
        target_seed_bbox_width=float(forced_box[2] - forced_box[0]),
        target_seed_bbox_height=float(forced_box[3] - forced_box[1]),
        target_seed_player_id="seed-player",
        analysis_id="analysis-seed-recoverable",
    )

    original_require = detect_serve._require_runtime_dependencies
    original_resolve = detect_serve._resolve_paths_and_outputs
    original_validate = detect_serve._validate_required_files
    original_init = detect_serve._init_runtime_components
    original_collect_pass1 = detect_serve._collect_pass1_candidates
    original_resolve_seed_frame_id = detect_serve._resolve_seed_frame_id
    original_select_seed_match = detect_serve._select_seed_match
    original_link_seed_track_boxes = detect_serve._link_seed_track_boxes
    original_bbox_valid = detect_serve._is_candidate_bbox_valid
    original_extractor_cls = detect_serve.MoveNetPoseExtractor
    original_cv2 = detect_serve.cv2

    class Pass1Cap:
        def get(self, prop: int) -> float:
            del prop
            return 30.0

        def release(self) -> None:
            return None

    class Pass2Cap:
        def __init__(self) -> None:
            self.read_count = 0

        def isOpened(self) -> bool:  # noqa: N802
            return self.read_count == 0

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self.read_count == 0:
                self.read_count += 1
                return True, np.zeros((240, 320, 3), dtype=np.uint8)
            self.read_count += 1
            return False, None

        def release(self) -> None:
            return None

    class FakeCv2:
        CAP_PROP_FPS = 5

        @staticmethod
        def VideoCapture(path: str) -> Pass2Cap:  # noqa: N802
            del path
            return Pass2Cap()

    class FakeExtractor:
        def __init__(self, model_path: Path, input_scale: str = "auto") -> None:
            del model_path
            del input_scale
            self.input_width = 192
            self.input_height = 192
            self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
            self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

        def extract(self, frame: np.ndarray, *, crop_box: tuple[int, int, int, int]) -> None:
            del frame
            del crop_box
            raise ValueError("width_overflow_after_height_resize")

        def discard(self, keypoints: tuple[str, ...]) -> None:
            del keypoints
            return None

    fake_detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )
    fake_yolo_detector = type("FakeYoloDetector", (), {"detect": lambda self, image: []})()

    detect_serve._require_runtime_dependencies = lambda: None
    detect_serve._resolve_paths_and_outputs = lambda _args: detect_serve.DetectionPaths(
        video_path=Path("dummy.mp4"),
        yolo_path=Path("dummy.onnx"),
        movenet_path=Path("dummy.tflite"),
        rnn_path=Path("dummy.h5"),
        json_out=json_path,
        serve_clips_dir=None,
        debug_video_out=None,
        debug_crop_video_out=None,
    )
    detect_serve._validate_required_files = lambda _paths: None
    detect_serve._init_runtime_components = lambda *, paths, args: detect_serve.DetectionRuntime(
        detector=fake_detector,
        yolo_detector=fake_yolo_detector,  # type: ignore[arg-type]
        cap=Pass1Cap(),
        debug_writer=None,
        debug_crop_writer=None,
    )
    detect_serve._collect_pass1_candidates = lambda **kwargs: (
        [[detect_serve.PersonDetection(box=forced_box, confidence=0.9)]],
        1,
    )
    detect_serve._resolve_seed_frame_id = lambda **kwargs: 1
    detect_serve._select_seed_match = lambda **kwargs: detect_serve.SeedMatchResult(
        frame_id=1,
        box=forced_box,
        matched_iou=1.0,
        match_strategy="iou_match",
    )
    detect_serve._link_seed_track_boxes = lambda **kwargs: [forced_box]
    detect_serve._is_candidate_bbox_valid = lambda *args, **kwargs: (True, "ok")
    detect_serve.MoveNetPoseExtractor = FakeExtractor
    detect_serve.cv2 = FakeCv2()

    try:
        result = detect_serve.run_detection(args)
    finally:
        detect_serve._require_runtime_dependencies = original_require
        detect_serve._resolve_paths_and_outputs = original_resolve
        detect_serve._validate_required_files = original_validate
        detect_serve._init_runtime_components = original_init
        detect_serve._collect_pass1_candidates = original_collect_pass1
        detect_serve._resolve_seed_frame_id = original_resolve_seed_frame_id
        detect_serve._select_seed_match = original_select_seed_match
        detect_serve._link_seed_track_boxes = original_link_seed_track_boxes
        detect_serve._is_candidate_bbox_valid = original_bbox_valid
        detect_serve.MoveNetPoseExtractor = original_extractor_cls
        detect_serve.cv2 = original_cv2

    assert json_path.exists()
    saved = json.loads(json_path.read_text(encoding="utf-8"))
    json_path.unlink(missing_ok=True)

    assert result["tracking_mode"] == "seed_two_pass"
    assert result["pose_rejected_frames"] == 1
    assert result["bbox_rejected_frames"] == 0
    assert isinstance(result["tracked_player_boxes"], list)
    assert len(result["tracked_player_boxes"]) == 1
    assert result["tracked_player_boxes"][0]["bbox"] is not None
    assert saved["tracking_mode"] == "seed_two_pass"
    assert saved["pose_rejected_frames"] == 1


def test_mark_all_clips_skipped_preserves_existing_reason() -> None:
    records = [
        detect_serve.ServeClipRecord(event_frame_id=1, clip_start_frame=1, clip_end_frame=10),
        detect_serve.ServeClipRecord(
            event_frame_id=2,
            clip_start_frame=11,
            clip_end_frame=20,
            skipped_reason="existing_reason",
        ),
    ]

    detect_serve._mark_all_clips_skipped(records, reason="common_reason")

    assert records[0].skipped_reason == "common_reason"
    assert records[1].skipped_reason == "existing_reason"


def test_seek_to_frame_with_discard_discards_when_seek_is_behind_target() -> None:
    original_cv2 = detect_serve.cv2

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1

    class FakeCapture:
        def __init__(self) -> None:
            self.position = 0
            self.read_calls = 0

        def set(self, prop: int, value: float) -> bool:
            del prop
            self.position = int(value) - 2
            return True

        def get(self, prop: int) -> float:
            del prop
            return float(self.position)

        def read(self) -> tuple[bool, np.ndarray | None]:
            self.read_calls += 1
            self.position += 1
            return True, np.zeros((2, 2, 3), dtype=np.uint8)

    capture = FakeCapture()
    detect_serve.cv2 = FakeCv2()
    try:
        error = detect_serve._seek_to_frame_with_discard(cap=capture, start_frame=10)
    finally:
        detect_serve.cv2 = original_cv2

    assert error is None
    assert capture.read_calls == 2


def test_seek_to_frame_with_discard_returns_error_when_set_fails() -> None:
    original_cv2 = detect_serve.cv2

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1

    class FakeCapture:
        def set(self, prop: int, value: float) -> bool:
            del prop
            del value
            return False

    detect_serve.cv2 = FakeCv2()
    try:
        error = detect_serve._seek_to_frame_with_discard(cap=FakeCapture(), start_frame=15)
    finally:
        detect_serve.cv2 = original_cv2

    assert error == "set_failed(target_index=14)"


def test_seek_to_frame_with_discard_returns_error_when_discard_fails() -> None:
    original_cv2 = detect_serve.cv2

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1

    class FakeCapture:
        def __init__(self) -> None:
            self.position = 0
            self.read_calls = 0

        def set(self, prop: int, value: float) -> bool:
            del prop
            self.position = int(value) - 3
            return True

        def get(self, prop: int) -> float:
            del prop
            return float(self.position)

        def read(self) -> tuple[bool, np.ndarray | None]:
            self.read_calls += 1
            if self.read_calls >= 2:
                return False, None
            self.position += 1
            return True, np.zeros((2, 2, 3), dtype=np.uint8)

    detect_serve.cv2 = FakeCv2()
    try:
        error = detect_serve._seek_to_frame_with_discard(cap=FakeCapture(), start_frame=10)
    finally:
        detect_serve.cv2 = original_cv2

    assert error == "discard_failed(discarded=2, required=3, target_index=9)"


def test_seek_to_frame_with_discard_allows_capture_without_get() -> None:
    original_cv2 = detect_serve.cv2

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1

    class FakeCapture:
        def set(self, prop: int, value: float) -> bool:
            del prop
            del value
            return True

    detect_serve.cv2 = FakeCv2()
    try:
        error = detect_serve._seek_to_frame_with_discard(cap=FakeCapture(), start_frame=22)
    finally:
        detect_serve.cv2 = original_cv2

    assert error is None


def test_write_single_serve_clip_marks_skip_when_seek_fails() -> None:
    original_cv2 = detect_serve.cv2

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1

    class FakeCapture:
        def set(self, prop: int, value: float) -> bool:
            del prop
            del value
            return False

        def read(self) -> tuple[bool, np.ndarray | None]:
            return False, None

    detect_serve.cv2 = FakeCv2()
    record = detect_serve.ServeClipRecord(event_frame_id=9, clip_start_frame=3, clip_end_frame=4)
    try:
        detect_serve._write_single_serve_clip(
            cap=FakeCapture(),
            serve_clips_dir=Path("clips"),
            index=1,
            record=record,
            width=100,
            height=100,
            fps=30.0,
        )
    finally:
        detect_serve.cv2 = original_cv2

    assert record.clip_path == ""
    assert "failed_to_seek_start_frame(" in record.skipped_reason


def test_write_single_serve_clip_propagates_writer_open_failure() -> None:
    original_cv2 = detect_serve.cv2

    class FakeWriter:
        def isOpened(self) -> bool:  # noqa: N802
            return False

        def release(self) -> None:
            return None

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1

        @staticmethod
        def VideoWriter(*args: object, **kwargs: object) -> FakeWriter:  # noqa: N802
            return FakeWriter()

        @staticmethod
        def VideoWriter_fourcc(*args: object) -> int:  # noqa: N802
            return 0

    class FakeCapture:
        def set(self, prop: int, value: float) -> bool:
            return True

        def read(self) -> tuple[bool, np.ndarray | None]:
            return False, None

    detect_serve.cv2 = FakeCv2()
    record = detect_serve.ServeClipRecord(event_frame_id=5, clip_start_frame=1, clip_end_frame=2)
    try:
        detect_serve._write_single_serve_clip(
            cap=FakeCapture(),
            serve_clips_dir=Path("clips"),
            index=1,
            record=record,
            width=100,
            height=100,
            fps=30.0,
        )
    finally:
        detect_serve.cv2 = original_cv2

    assert record.clip_path == ""
    assert "failed_to_open_writer:" in record.skipped_reason


def test_run_detection_lightweight_regression_preserves_result_schema() -> None:
    json_path = ROOT_DIR / "temp_pdh" / "tennis-serve-extractor" / "_tmp_run_detection_result.json"
    args = argparse.Namespace(
        video="dummy.mp4",
        yolo="dummy.onnx",
        movenet="dummy.tflite",
        rnn="dummy.h5",
        json_out=str(json_path),
        serve_clips_dir="",
        debug_video_out="",
        debug_crop_video_out="",
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
        left_handed=False,
        input_scale="auto",
        target_seed_frame_time_ms=None,
        target_seed_bbox_x=None,
        target_seed_bbox_y=None,
        target_seed_bbox_width=None,
        target_seed_bbox_height=None,
        target_seed_player_id="",
        analysis_id="analysis-test",
    )

    original_require = detect_serve._require_runtime_dependencies
    original_resolve = detect_serve._resolve_paths_and_outputs
    original_validate = detect_serve._validate_required_files
    original_init = detect_serve._init_runtime_components

    class FakeCap:
        def isOpened(self) -> bool:  # noqa: N802
            return False

        def release(self) -> None:
            return None

    fake_detector = detect_serve.ServeDetector(
        PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)]),
        window_size=30,
        threshold=0.98,
        cooldown_frames=60,
    )

    detect_serve._require_runtime_dependencies = lambda: None
    detect_serve._resolve_paths_and_outputs = lambda _args: detect_serve.DetectionPaths(
        video_path=Path("dummy.mp4"),
        yolo_path=Path("dummy.onnx"),
        movenet_path=Path("dummy.tflite"),
        rnn_path=Path("dummy.h5"),
        json_out=json_path,
        serve_clips_dir=None,
        debug_video_out=None,
        debug_crop_video_out=None,
    )
    detect_serve._validate_required_files = lambda _paths: None
    detect_serve._init_runtime_components = lambda *, paths, args: detect_serve.DetectionRuntime(
        detector=fake_detector,
        yolo_detector=object(),  # type: ignore[arg-type]
        cap=FakeCap(),
        debug_writer=None,
        debug_crop_writer=None,
    )

    try:
        result = detect_serve.run_detection(args)
    finally:
        detect_serve._require_runtime_dependencies = original_require
        detect_serve._resolve_paths_and_outputs = original_resolve
        detect_serve._validate_required_files = original_validate
        detect_serve._init_runtime_components = original_init

    assert json_path.exists()
    saved = json.loads(json_path.read_text(encoding="utf-8"))
    json_path.unlink(missing_ok=True)

    required_keys = {
        "video_path",
        "serve_detected",
        "serve_count",
        "serve_events",
        "max_serve_probability",
        "frame_count",
        "valid_frame_count",
        "window_count",
        "window_size",
        "threshold",
        "cooldown_frames",
        "left_handed",
        "input_scale",
        "insufficient_data",
        "insufficient_reason",
        "yolo_model_path",
        "yolo_detected_frames",
        "yolo_missed_frames",
        "bbox_rejected_frames",
        "hold_used_frames",
        "pose_rejected_frames",
        "debug_video_out",
        "debug_crop_video_out",
        "serve_clips",
        "tracking_mode",
        "tracking_seed",
        "tracked_player_boxes",
    }
    assert required_keys.issubset(result.keys())
    assert required_keys.issubset(saved.keys())
    assert isinstance(result["serve_clips"], list)
    assert isinstance(result["serve_count"], int)
    assert isinstance(result["serve_detected"], bool)
    assert result["tracking_mode"] == "legacy_fallback"
    assert result["tracking_seed"] is None
    assert result["tracked_player_boxes"] == []


def test_build_seed_tracking_request_parses_valid_payload() -> None:
    args = argparse.Namespace(
        target_seed_frame_time_ms=2333.0,
        target_seed_bbox_x=10.2,
        target_seed_bbox_y=20.4,
        target_seed_bbox_width=30.8,
        target_seed_bbox_height=40.1,
        target_seed_player_id="player-7",
    )

    request = detect_serve._build_seed_tracking_request(args)

    assert request is not None
    assert request.frame_time_ms == 2333.0
    assert request.bbox == (10, 20, 41, 60)
    assert request.player_id == "player-7"


def test_select_seed_match_uses_plus_minus_two_frame_window() -> None:
    requested_seed_box = (100, 100, 200, 300)
    frame_candidates = [
        [],
        [],
        [detect_serve.PersonDetection(box=(10, 10, 30, 30), confidence=0.9)],
        [],
        [detect_serve.PersonDetection(box=(100, 100, 200, 300), confidence=0.6)],
        [],
    ]

    matched = detect_serve._select_seed_match(
        frame_candidates=frame_candidates,
        requested_seed_box=requested_seed_box,
        resolved_seed_frame_id=3,
    )

    assert matched.frame_id == 5
    assert matched.box == (100, 100, 200, 300)
    assert matched.matched_iou == 1.0
    assert matched.match_strategy == "iou_match"


def test_select_seed_match_falls_back_to_center_distance_when_iou_is_low() -> None:
    requested_seed_box = (0, 0, 10, 10)
    frame_candidates = [
        [detect_serve.PersonDetection(box=(100, 100, 110, 110), confidence=0.7)],
        [detect_serve.PersonDetection(box=(20, 20, 30, 30), confidence=0.8)],
        [],
    ]

    matched = detect_serve._select_seed_match(
        frame_candidates=frame_candidates,
        requested_seed_box=requested_seed_box,
        resolved_seed_frame_id=2,
    )

    assert matched.frame_id == 2
    assert matched.box == (20, 20, 30, 30)
    assert matched.matched_iou == 0.0
    assert matched.match_strategy == "center_distance_match"


def test_link_seed_track_boxes_keeps_null_without_threshold_match() -> None:
    seed_box = (10, 10, 110, 110)
    frame_candidates = [
        [detect_serve.PersonDetection(box=(260, 10, 360, 110), confidence=0.2)],
        [detect_serve.PersonDetection(box=seed_box, confidence=0.9)],
        [detect_serve.PersonDetection(box=(150, 10, 250, 110), confidence=0.1)],
        [detect_serve.PersonDetection(box=(12, 12, 112, 112), confidence=0.3)],
        [detect_serve.PersonDetection(box=(74, 74, 174, 174), confidence=1.0)],
    ]

    tracked = detect_serve._link_seed_track_boxes(
        frame_candidates=frame_candidates,
        seed_frame_id=2,
        seed_box=seed_box,
    )

    assert tracked[0] is None
    assert tracked[1] == seed_box
    assert tracked[2] is None
    assert tracked[3] == (12, 12, 112, 112)
    assert tracked[4] == (74, 74, 174, 174)


def test_serialize_tracked_player_boxes_matches_input_length() -> None:
    serialized = detect_serve._serialize_tracked_player_boxes(
        [
            (1, 2, 3, 4),
            None,
            (5, 6, 7, 8),
        ]
    )

    assert len(serialized) == 3
    assert [entry["frame_id"] for entry in serialized] == [1, 2, 3]
    assert serialized[0]["bbox"] == {"x1": 1, "y1": 2, "x2": 3, "y2": 4}
    assert serialized[1]["bbox"] is None
    assert serialized[2]["bbox"] == {"x1": 5, "y1": 6, "x2": 7, "y2": 8}


def test_select_lowest_person_box_prefers_bottom_then_confidence() -> None:
    detections = [
        detect_serve.PersonDetection(box=(10, 10, 40, 40), confidence=0.99),
        detect_serve.PersonDetection(box=(20, 50, 60, 90), confidence=0.70),
        detect_serve.PersonDetection(box=(80, 50, 120, 90), confidence=0.80),
    ]

    selected = detect_serve._select_lowest_person_box(detections)

    assert selected == (80, 50, 120, 90)


def test_select_person_box_with_fallback_uses_tracked_region_first() -> None:
    calls: list[tuple[int, int, int, int]] = []

    def fake_detect_person(roi: np.ndarray) -> list[detect_serve.PersonDetection]:
        h, w = roi.shape[:2]
        calls.append((0, 0, w, h))
        return [detect_serve.PersonDetection(box=(5, 6, 25, 40), confidence=0.9)]

    frame = np.zeros((100, 120, 3), dtype=np.uint8)
    selected, mode = detect_serve._select_person_box_with_fallback(
        frame,
        detect_person=fake_detect_person,
        last_person_box=(10, 20, 40, 60),
    )

    assert mode == "tracked"
    assert selected == (15, 26, 35, 60)
    assert len(calls) == 1


def test_select_person_box_with_fallback_falls_back_to_full_frame() -> None:
    calls = {"count": 0}

    def fake_detect_person(roi: np.ndarray) -> list[detect_serve.PersonDetection]:
        calls["count"] += 1
        if calls["count"] == 1:
            return []
        h, w = roi.shape[:2]
        return [detect_serve.PersonDetection(box=(10, 20, 30, 70), confidence=0.7)]

    frame = np.zeros((80, 140, 3), dtype=np.uint8)
    selected, mode = detect_serve._select_person_box_with_fallback(
        frame,
        detect_person=fake_detect_person,
        last_person_box=(50, 10, 70, 30),
    )

    assert mode == "full"
    assert selected == (10, 20, 30, 70)
    assert calls["count"] == 2


def test_select_person_box_with_fallback_returns_miss_when_empty() -> None:
    def fake_detect_person(_: np.ndarray) -> list[detect_serve.PersonDetection]:
        return []

    frame = np.zeros((60, 90, 3), dtype=np.uint8)
    selected, mode = detect_serve._select_person_box_with_fallback(
        frame,
        detect_person=fake_detect_person,
        last_person_box=(10, 10, 30, 30),
    )

    assert selected is None
    assert mode == "miss"


def test_sanitize_crop_box_clips_out_of_bounds_person_box() -> None:
    crop = detect_serve._sanitize_crop_box((-10, -20, 200, 150), frame_width=120, frame_height=100)
    assert crop == (0, 0, 120, 100)


def test_sanitize_crop_box_keeps_in_bounds_person_box_unchanged() -> None:
    person_box = (12, 14, 52, 88)
    crop = detect_serve._sanitize_crop_box(person_box, frame_width=120, frame_height=100)
    assert crop == person_box


def test_extract_crop_pads_when_target_area_is_out_of_bounds() -> None:
    frame = np.full((4, 4, 3), 255, dtype=np.uint8)
    crop = detect_serve._extract_crop(frame, x=-2, y=-1, cw=4, ch=4)

    assert crop.shape == (4, 4, 3)
    np.testing.assert_array_equal(crop[0], np.zeros((4, 3), dtype=np.uint8))
    np.testing.assert_array_equal(crop[:, 0:2], np.zeros((4, 2, 3), dtype=np.uint8))
    np.testing.assert_array_equal(crop[1:4, 2:4], frame[0:3, 0:2])


def test_calculate_person_crop_box_applies_left_biased_rule() -> None:
    person_box = (100, 200, 200, 500)
    crop_x, crop_y, crop_w, crop_h = detect_serve._calculate_person_crop_box(
        person_box,
        frame_width=1280,
        frame_height=720,
    )

    person_w = person_box[2] - person_box[0]
    person_h = person_box[3] - person_box[1]
    expected_left_margin = person_w // 4
    expected_h = max(person_h * 2, int(np.ceil(person_w * 20 / 9)))
    expected_w = int(round(expected_h * 9 / 20))

    assert crop_x == person_box[0] - expected_left_margin
    assert crop_y == person_box[1] - (person_h // 2)
    assert crop_w == expected_w
    assert crop_h == expected_h
    assert abs((crop_w / crop_h) - (9.0 / 20.0)) < 0.01


def test_resized_width_after_height_resize_matches_aspect_ratio() -> None:
    resized_width = detect_serve._resized_width_after_height_resize(
        source_width=50,
        source_height=100,
        target_height=192,
    )
    assert resized_width == 96


def test_is_candidate_bbox_valid_rejects_sudden_shrink() -> None:
    valid, reason = detect_serve._is_candidate_bbox_valid(
        (120, 520, 240, 690),
        frame_width=1280,
        frame_height=720,
        last_good_box=(100, 220, 260, 690),
    )
    assert valid is False
    assert reason in {"shrink_height", "top_drop"}


def test_is_candidate_bbox_valid_allows_top_rise_for_serve_motion() -> None:
    valid, reason = detect_serve._is_candidate_bbox_valid(
        (210, 170, 360, 700),
        frame_width=1280,
        frame_height=720,
        last_good_box=(200, 240, 360, 700),
    )
    assert valid is True
    assert reason == "ok"


def test_is_candidate_bbox_valid_rejects_width_overflow_after_height_resize() -> None:
    valid, reason = detect_serve._is_candidate_bbox_valid(
        (100, 200, 316, 400),
        frame_width=1280,
        frame_height=720,
        last_good_box=None,
        target_width=192,
        target_height=192,
    )
    assert valid is False
    assert reason == "width_overflow_after_height_resize"


def test_is_torso_pose_valid_requires_shoulder_and_hip_visibility() -> None:
    keypoints = np.zeros((1, 1, 17, 3), dtype=np.float32)
    keypoints[0, 0, 5, 2] = 0.9
    keypoints[0, 0, 11, 2] = 0.8
    keypoints[0, 0, 12, 2] = 0.85

    assert detect_serve._is_torso_pose_valid(keypoints) is True

    keypoints[0, 0, 11, 2] = 0.0
    keypoints[0, 0, 12, 2] = 0.0
    assert detect_serve._is_torso_pose_valid(keypoints) is False


def test_resize_subframe_by_height_with_center_pad_preserves_shape() -> None:
    subframe = np.full((100, 100, 3), 7, dtype=np.uint8)
    padded, pad_x, pad_y, width, height = detect_serve._resize_subframe_by_height_with_center_pad(
        subframe,
        target_width=192,
        target_height=192,
    )
    assert padded.shape == (192, 192, 3)
    assert pad_x == 0
    assert pad_y == 0
    assert width == 100
    assert height == 100
    assert int(np.max(padded[:, pad_x : pad_x + 192])) == 7


def test_resize_subframe_by_height_with_center_pad_centers_narrow_width() -> None:
    subframe = np.full((100, 50, 3), 9, dtype=np.uint8)
    padded, pad_x, pad_y, width, height = detect_serve._resize_subframe_by_height_with_center_pad(
        subframe,
        target_width=192,
        target_height=192,
    )
    assert padded.shape == (192, 192, 3)
    assert pad_x == 48
    assert pad_y == 0
    assert width == 50
    assert height == 100
    np.testing.assert_array_equal(
        padded[:, pad_x : pad_x + 96],
        np.full((192, 96, 3), 9, dtype=np.uint8),
    )


def test_zoom_keypoints_to_crop_canvas_maps_to_zoom_space() -> None:
    keypoints = np.array(
        [
            [20.0, 10.0, 1.0],
            [40.0, 20.0, 1.0],
            [60.0, 30.0, 1.0],
        ],
        dtype=np.float32,
    )
    zoomed = detect_serve._zoom_keypoints_to_crop_canvas(
        keypoints,
        crop_box=(10, 20, 30, 60),
        canvas_width=200,
        canvas_height=100,
    )

    np.testing.assert_allclose(zoomed[0, :2], np.array([0.0, 0.0], dtype=np.float32))
    np.testing.assert_allclose(zoomed[1, :2], np.array([50.0, 100.0], dtype=np.float32))
    np.testing.assert_allclose(zoomed[2, :2], np.array([99.0, 199.0], dtype=np.float32))


def test_render_pose_crop_debug_frame_returns_same_shape_for_yolo_miss() -> None:
    predictor = PredictorStub([np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)])
    detector = detect_serve.ServeDetector(
        predictor, window_size=30, threshold=0.98, cooldown_frames=60
    )
    frame = np.zeros((80, 120, 3), dtype=np.uint8)

    output = detect_serve._render_pose_crop_debug_frame(
        frame,
        frame_id=1,
        detector=detector,
        pose_crop_box=None,
        keypoints_pixels_frame=None,
        yolo_mode="miss",
        box_status="miss",
    )

    assert output.shape == frame.shape
    assert output.dtype == frame.dtype


def test_write_single_serve_clip_crop_mode_reuses_last_valid_box() -> None:
    original_cv2 = detect_serve.cv2
    original_calculate_box = detect_serve._calculate_person_crop_box
    original_extract_crop = detect_serve._extract_crop

    class FakeWriter:
        def __init__(self) -> None:
            self.frames: list[np.ndarray] = []

        def isOpened(self) -> bool:  # noqa: N802
            return True

        def write(self, frame: np.ndarray) -> None:
            self.frames.append(frame)

        def release(self) -> None:
            return None

    writer = FakeWriter()

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1
        INTER_LINEAR = 1

        @staticmethod
        def VideoWriter(*args: object, **kwargs: object) -> FakeWriter:  # noqa: N802
            return writer

        @staticmethod
        def VideoWriter_fourcc(*args: object) -> int:  # noqa: N802
            return 0

        @staticmethod
        def resize(
            image: np.ndarray,
            size: tuple[int, int],
            interpolation: int = 1,
        ) -> np.ndarray:
            del interpolation
            width, height = size
            channels = image.shape[2] if image.ndim == 3 else 1
            return np.zeros((height, width, channels), dtype=image.dtype)

    class FakeCapture:
        def __init__(self, frames: list[np.ndarray]) -> None:
            self.frames = frames
            self.index = 0

        def set(self, prop: int, value: float) -> bool:
            del prop
            del value
            return True

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self.index >= len(self.frames):
                return False, None
            frame = self.frames[self.index]
            self.index += 1
            return True, frame

    extract_calls: list[tuple[int, int, int, int]] = []

    def fake_calculate(
        person_box: tuple[int, int, int, int],
        frame_width: int,
        frame_height: int,
    ) -> tuple[int, int, int, int]:
        del person_box
        del frame_width
        del frame_height
        return (3, 2, 5, 8)

    def fake_extract(
        frame: np.ndarray,
        x: int,
        y: int,
        cw: int,
        ch: int,
    ) -> np.ndarray:
        del frame
        extract_calls.append((x, y, cw, ch))
        return np.zeros((ch, cw, 3), dtype=np.uint8)

    detect_serve.cv2 = FakeCv2()
    detect_serve._calculate_person_crop_box = fake_calculate
    detect_serve._extract_crop = fake_extract
    record = detect_serve.ServeClipRecord(event_frame_id=10, clip_start_frame=1, clip_end_frame=2)
    frames = [np.zeros((10, 20, 3), dtype=np.uint8), np.zeros((10, 20, 3), dtype=np.uint8)]
    try:
        detect_serve._write_single_serve_clip(
            cap=FakeCapture(frames),
            serve_clips_dir=Path("clips"),
            index=1,
            record=record,
            width=20,
            height=10,
            fps=30.0,
            crop_person=True,
            crop_width=4,
            crop_height=8,
            frame_person_boxes=[(1, 1, 5, 9), None],
        )
    finally:
        detect_serve.cv2 = original_cv2
        detect_serve._calculate_person_crop_box = original_calculate_box
        detect_serve._extract_crop = original_extract_crop

    assert record.skipped_reason == ""
    assert len(writer.frames) == 2
    assert writer.frames[0].shape == (8, 4, 3)
    assert writer.frames[1].shape == (8, 4, 3)
    assert extract_calls == [(3, 2, 5, 8), (3, 2, 5, 8)]


def test_write_single_serve_clip_crop_mode_applies_ema_smoothing() -> None:
    original_cv2 = detect_serve.cv2
    original_calculate_box = detect_serve._calculate_person_crop_box
    original_extract_crop = detect_serve._extract_crop

    class FakeWriter:
        def __init__(self) -> None:
            self.frames: list[np.ndarray] = []

        def isOpened(self) -> bool:  # noqa: N802
            return True

        def write(self, frame: np.ndarray) -> None:
            self.frames.append(frame)

        def release(self) -> None:
            return None

    writer = FakeWriter()

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1
        INTER_LINEAR = 1

        @staticmethod
        def VideoWriter(*args: object, **kwargs: object) -> FakeWriter:  # noqa: N802
            return writer

        @staticmethod
        def VideoWriter_fourcc(*args: object) -> int:  # noqa: N802
            return 0

        @staticmethod
        def resize(
            image: np.ndarray,
            size: tuple[int, int],
            interpolation: int = 1,
        ) -> np.ndarray:
            del interpolation
            width, height = size
            channels = image.shape[2] if image.ndim == 3 else 1
            return np.zeros((height, width, channels), dtype=image.dtype)

    class FakeCapture:
        def __init__(self, frames: list[np.ndarray]) -> None:
            self.frames = frames
            self.index = 0

        def set(self, prop: int, value: float) -> bool:
            del prop
            del value
            return True

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self.index >= len(self.frames):
                return False, None
            frame = self.frames[self.index]
            self.index += 1
            return True, frame

    raw_boxes = [(10, 20, 40, 80), (110, 220, 140, 180)]
    calculate_calls = {"index": 0}
    extract_calls: list[tuple[int, int, int, int]] = []

    def fake_calculate(
        person_box: tuple[int, int, int, int],
        frame_width: int,
        frame_height: int,
    ) -> tuple[int, int, int, int]:
        del person_box
        del frame_width
        del frame_height
        box = raw_boxes[calculate_calls["index"]]
        calculate_calls["index"] += 1
        return box

    def fake_extract(
        frame: np.ndarray,
        x: int,
        y: int,
        cw: int,
        ch: int,
    ) -> np.ndarray:
        del frame
        extract_calls.append((x, y, cw, ch))
        return np.zeros((ch, cw, 3), dtype=np.uint8)

    detect_serve.cv2 = FakeCv2()
    detect_serve._calculate_person_crop_box = fake_calculate
    detect_serve._extract_crop = fake_extract
    record = detect_serve.ServeClipRecord(event_frame_id=10, clip_start_frame=1, clip_end_frame=2)
    frames = [np.zeros((10, 20, 3), dtype=np.uint8), np.zeros((10, 20, 3), dtype=np.uint8)]
    try:
        detect_serve._write_single_serve_clip(
            cap=FakeCapture(frames),
            serve_clips_dir=Path("clips"),
            index=1,
            record=record,
            width=20,
            height=10,
            fps=30.0,
            crop_person=True,
            crop_width=4,
            crop_height=8,
            frame_person_boxes=[(1, 1, 5, 9), (2, 2, 6, 10)],
        )
    finally:
        detect_serve.cv2 = original_cv2
        detect_serve._calculate_person_crop_box = original_calculate_box
        detect_serve._extract_crop = original_extract_crop

    alpha = detect_serve.SERVE_CLIP_CROP_EMA_ALPHA
    raw_first = raw_boxes[0]
    raw_second = raw_boxes[1]
    expected_second = (
        int(round((alpha * raw_second[0]) + ((1 - alpha) * raw_first[0]))),
        int(round((alpha * raw_second[1]) + ((1 - alpha) * raw_first[1]))),
        max(1, int(round((alpha * raw_second[2]) + ((1 - alpha) * raw_first[2])))),
        max(1, int(round((alpha * raw_second[3]) + ((1 - alpha) * raw_first[3])))),
    )

    assert record.skipped_reason == ""
    assert len(writer.frames) == 2
    assert extract_calls[0] == raw_first
    assert extract_calls[1] == expected_second
    assert abs(extract_calls[1][0] - extract_calls[0][0]) < abs(raw_second[0] - raw_first[0])


def test_write_single_serve_clip_crop_mode_uses_center_fallback_when_box_missing() -> None:
    original_cv2 = detect_serve.cv2
    original_extract_crop = detect_serve._extract_crop
    original_calculate_box = detect_serve._calculate_person_crop_box

    class FakeWriter:
        def __init__(self) -> None:
            self.frames: list[np.ndarray] = []

        def isOpened(self) -> bool:  # noqa: N802
            return True

        def write(self, frame: np.ndarray) -> None:
            self.frames.append(frame)

        def release(self) -> None:
            return None

    writer = FakeWriter()

    class FakeCv2:
        CAP_PROP_POS_FRAMES = 1
        INTER_LINEAR = 1

        @staticmethod
        def VideoWriter(*args: object, **kwargs: object) -> FakeWriter:  # noqa: N802
            return writer

        @staticmethod
        def VideoWriter_fourcc(*args: object) -> int:  # noqa: N802
            return 0

        @staticmethod
        def resize(
            image: np.ndarray,
            size: tuple[int, int],
            interpolation: int = 1,
        ) -> np.ndarray:
            del interpolation
            width, height = size
            channels = image.shape[2] if image.ndim == 3 else 1
            return np.zeros((height, width, channels), dtype=image.dtype)

    class FakeCapture:
        def __init__(self, frames: list[np.ndarray]) -> None:
            self.frames = frames
            self.index = 0

        def set(self, prop: int, value: float) -> bool:
            del prop
            del value
            return True

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self.index >= len(self.frames):
                return False, None
            frame = self.frames[self.index]
            self.index += 1
            return True, frame

    extract_calls: list[tuple[int, int, int, int]] = []

    def fail_if_calculate_called(*args: object, **kwargs: object) -> tuple[int, int, int, int]:
        del args
        del kwargs
        raise AssertionError("person crop calculation must not run when person box is None")

    def fake_extract(
        frame: np.ndarray,
        x: int,
        y: int,
        cw: int,
        ch: int,
    ) -> np.ndarray:
        del frame
        extract_calls.append((x, y, cw, ch))
        return np.zeros((ch, cw, 3), dtype=np.uint8)

    detect_serve.cv2 = FakeCv2()
    detect_serve._calculate_person_crop_box = fail_if_calculate_called
    detect_serve._extract_crop = fake_extract
    record = detect_serve.ServeClipRecord(event_frame_id=3, clip_start_frame=1, clip_end_frame=1)
    frames = [np.zeros((10, 20, 3), dtype=np.uint8)]
    try:
        detect_serve._write_single_serve_clip(
            cap=FakeCapture(frames),
            serve_clips_dir=Path("clips"),
            index=1,
            record=record,
            width=20,
            height=10,
            fps=30.0,
            crop_person=True,
            crop_width=4,
            crop_height=8,
            frame_person_boxes=[None],
        )
    finally:
        detect_serve.cv2 = original_cv2
        detect_serve._extract_crop = original_extract_crop
        detect_serve._calculate_person_crop_box = original_calculate_box

    assert record.skipped_reason == ""
    assert len(writer.frames) == 1
    assert writer.frames[0].shape == (8, 4, 3)
    assert extract_calls == [(8, 0, 4, 10)]
