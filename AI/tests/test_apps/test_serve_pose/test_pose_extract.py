"""Tests for serve-pose MediaPipe extraction helpers."""

from __future__ import annotations

import sys
from contextlib import contextmanager
from enum import IntEnum
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest

from ai.apps.serve_pose.pipeline import pose_extract

TMP_DIR = Path("tests/.tmp/serve_pose_pose_extract")


def _make_tmp_dir(name: str) -> Path:
    directory = TMP_DIR / name
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _install_fake_tasks_backend(
    monkeypatch: pytest.MonkeyPatch,
    *,
    prediction: object | None = None,
    create_error: Exception | None = None,
    include_legacy_solutions: bool = False,
) -> dict[str, object]:
    calls: dict[str, object] = {
        "detect_images": [],
        "entered": False,
        "closed": False,
    }

    fake_mp = ModuleType("mediapipe")
    fake_mp.Image = lambda image_format, data: SimpleNamespace(
        image_format=image_format,
        data=data,
    )
    fake_mp.ImageFormat = SimpleNamespace(SRGB="srgb")
    if include_legacy_solutions:
        fake_mp.solutions = SimpleNamespace(
            pose=SimpleNamespace(
                Pose=lambda *args, **kwargs: (_ for _ in ()).throw(
                    AssertionError("legacy backend should not be used")
                ),
                PoseLandmark=IntEnum("UnusedPoseLandmark", {"NOSE": 0}),
            )
        )

    tasks_module = ModuleType("mediapipe.tasks")
    python_module = ModuleType("mediapipe.tasks.python")
    core_module = ModuleType("mediapipe.tasks.python.core")
    base_options_module = ModuleType("mediapipe.tasks.python.core.base_options")
    vision_module = ModuleType("mediapipe.tasks.python.vision")

    class FakeBaseOptions:
        def __init__(self, *, model_asset_path: str) -> None:
            self.model_asset_path = model_asset_path

    class FakePoseLandmark(IntEnum):
        NOSE = 0
        LEFT_EYE = 1

    class FakePoseLandmarkerOptions:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

    class FakePoseLandmarkerContext:
        def __enter__(self) -> FakePoseLandmarkerContext:
            calls["entered"] = True
            return self

        def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
            calls["closed"] = True
            return None

        def detect(self, image: object) -> object:
            detect_images = calls["detect_images"]
            assert isinstance(detect_images, list)
            detect_images.append(image)
            return prediction if prediction is not None else SimpleNamespace(pose_landmarks=[])

    class FakePoseLandmarker:
        @classmethod
        def create_from_options(cls, options: object) -> FakePoseLandmarkerContext:
            calls["create_options"] = options
            if create_error is not None:
                raise create_error
            return FakePoseLandmarkerContext()

    fake_mp.tasks = tasks_module
    tasks_module.python = python_module
    python_module.core = core_module
    python_module.vision = vision_module
    core_module.base_options = base_options_module

    base_options_module.BaseOptions = FakeBaseOptions
    vision_module.PoseLandmark = FakePoseLandmark
    vision_module.PoseLandmarker = FakePoseLandmarker
    vision_module.PoseLandmarkerOptions = FakePoseLandmarkerOptions

    monkeypatch.setitem(sys.modules, "mediapipe", fake_mp)
    monkeypatch.setitem(sys.modules, "mediapipe.tasks", tasks_module)
    monkeypatch.setitem(sys.modules, "mediapipe.tasks.python", python_module)
    monkeypatch.setitem(sys.modules, "mediapipe.tasks.python.core", core_module)
    monkeypatch.setitem(
        sys.modules,
        "mediapipe.tasks.python.core.base_options",
        base_options_module,
    )
    monkeypatch.setitem(sys.modules, "mediapipe.tasks.python.vision", vision_module)
    return calls


def _install_fake_onnxruntime(
    monkeypatch: pytest.MonkeyPatch,
    *,
    outputs: list[object] | None = None,
) -> dict[str, object]:
    calls: dict[str, object] = {"runs": []}
    fake_ort = ModuleType("onnxruntime")

    class FakeInput:
        def __init__(self) -> None:
            self.name = "images"
            self.shape = [1, 3, 640, 640]

    class FakeSession:
        def __init__(self, model_path: str, providers: list[str] | None = None) -> None:
            calls["model_path"] = model_path
            calls["providers"] = providers

        def get_inputs(self) -> list[FakeInput]:
            return [FakeInput()]

        def run(self, output_names: object, feed_dict: dict[str, object]) -> list[object]:
            run_calls = calls["runs"]
            assert isinstance(run_calls, list)
            run_calls.append(feed_dict)
            return outputs if outputs is not None else []

    fake_ort.InferenceSession = FakeSession
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_ort)
    return calls


def test_resolve_tasks_model_path_prefers_full_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The tasks backend should prefer the full pose model when available."""
    temp_dir = _make_tmp_dir("weights-prefer-full")
    weights_dir = temp_dir / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    lite_model = weights_dir / "pose_landmarker_lite.task"
    full_model = weights_dir / "pose_landmarker_full.task"
    lite_model.write_bytes(b"lite")
    full_model.write_bytes(b"full")

    monkeypatch.setattr(
        pose_extract,
        "get_settings",
        lambda: SimpleNamespace(weights_dir=str(weights_dir)),
    )

    model_path = pose_extract._resolve_tasks_model_path()

    assert model_path == full_model.resolve()


def test_resolve_yolo_model_path_prefers_first_available_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    temp_dir = _make_tmp_dir("weights-yolo-model")
    weights_dir = temp_dir / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    model_path = weights_dir / "yolov8n.onnx"
    model_path.write_bytes(b"onnx")

    monkeypatch.setattr(
        pose_extract,
        "get_settings",
        lambda: SimpleNamespace(weights_dir=str(weights_dir)),
    )

    resolved = pose_extract._resolve_yolo_model_path()

    assert resolved == model_path.resolve()


def test_resolve_yolo_model_path_uses_fallback_candidate_when_primary_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    temp_dir = _make_tmp_dir("weights-yolo-fallback-model")
    weights_dir = temp_dir / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    model_path = weights_dir / "yolo11n.onnx"
    model_path.write_bytes(b"onnx")

    monkeypatch.setattr(
        pose_extract,
        "get_settings",
        lambda: SimpleNamespace(weights_dir=str(weights_dir)),
    )

    resolved = pose_extract._resolve_yolo_model_path()

    assert resolved == model_path.resolve()


def test_open_person_detector_uses_onnxruntime_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    temp_dir = _make_tmp_dir("weights-yolo-backend")
    weights_dir = temp_dir / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    model_path = weights_dir / "yolov8n.onnx"
    model_path.write_bytes(b"onnx")
    ort_calls = _install_fake_onnxruntime(monkeypatch)

    monkeypatch.setattr(
        pose_extract,
        "get_settings",
        lambda: SimpleNamespace(weights_dir=str(weights_dir)),
    )
    monkeypatch.setattr(
        pose_extract,
        "_detect_people_with_yolo",
        lambda *, session, input_name, input_size, image_bgr: [],
    )

    with pose_extract._open_person_detector() as detect_person:
        assert detect_person(np.zeros((32, 32, 3), dtype=np.uint8)) == []

    assert ort_calls["model_path"] == str(model_path.resolve())
    assert ort_calls["providers"] == ["CPUExecutionProvider"]


def test_resolve_yolo_input_size_ignores_channel_dim_for_dynamic_shape() -> None:
    shape = ["batch", 3, "height", "width"]

    input_size = pose_extract._resolve_yolo_input_size(shape)

    assert input_size == pose_extract.YOLO_INPUT_SIZE


def test_resolve_yolo_input_size_uses_spatial_dims_when_static() -> None:
    shape = [1, 3, 640, 640]

    input_size = pose_extract._resolve_yolo_input_size(shape)

    assert input_size == 640


def test_restore_pose_landmarks_to_frame_coordinates_uses_full_frame_normalization() -> None:
    """ROI-relative landmarks should be remapped into full-frame normalized coordinates."""
    landmarks = [
        {
            "id": 0,
            "name": "NOSE",
            "x": 0.5,
            "y": 0.5,
            "z": -0.1,
            "visibility": 0.9,
        }
    ]

    restored = pose_extract._restore_pose_landmarks_to_frame_coordinates(
        landmarks,
        crop_box=(0, 378, 1920, 1080),
        frame_width=1920,
        frame_height=1080,
    )

    assert restored == [
        {
            "id": 0,
            "name": "NOSE",
            "x": pytest.approx(0.5),
            "y": pytest.approx(0.675),
            "z": -0.1,
            "visibility": 0.9,
        }
    ]


def test_extract_pose_from_slow_video_uses_default_upscale(monkeypatch: pytest.MonkeyPatch) -> None:
    """Slow extraction should keep the high-quality ROI upscale by default."""
    captured: dict[str, object] = {}

    def fake_extract_pose_frames(
        video_path: Path,
        *,
        sample_every_frame: bool,
        upscale: int,
    ) -> list[dict[str, object]]:
        captured["video_path"] = video_path
        captured["sample_every_frame"] = sample_every_frame
        captured["upscale"] = upscale
        return []

    monkeypatch.setattr(pose_extract, "_extract_pose_frames", fake_extract_pose_frames)

    result = pose_extract.extract_pose_from_slow_video(Path("sample.mp4"))

    assert result == []
    assert captured == {
        "video_path": Path("sample.mp4"),
        "sample_every_frame": False,
        "upscale": pose_extract.DEFAULT_SLOW_UPSCALE,
    }


def test_extract_dense_pose_uses_dense_upscale_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Dense extraction should use the ROI-friendly dense upscale by default."""
    captured: dict[str, object] = {}

    def fake_extract_pose_frames(
        video_path: Path,
        *,
        sample_every_frame: bool,
        upscale: int,
    ) -> list[dict[str, object]]:
        captured["video_path"] = video_path
        captured["sample_every_frame"] = sample_every_frame
        captured["upscale"] = upscale
        return []

    monkeypatch.setattr(pose_extract, "_extract_pose_frames", fake_extract_pose_frames)

    result = pose_extract.extract_dense_pose(Path("dense.mp4"))

    assert result == []
    assert captured == {
        "video_path": Path("dense.mp4"),
        "sample_every_frame": True,
        "upscale": pose_extract.DEFAULT_DENSE_UPSCALE,
    }


def test_extract_pose_frames_routes_every_frame_to_common_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = np.zeros((64, 64, 3), dtype=np.uint8)
    calls = {"common": 0}

    class FakeCapture:
        def __init__(self) -> None:
            self._read_count = 0

        def isOpened(self) -> bool:  # noqa: N802
            return True

        def get(self, prop: int) -> float:
            fake_cv2 = sys.modules["cv2"]
            if prop == fake_cv2.CAP_PROP_FPS:
                return 30.0
            if prop == fake_cv2.CAP_PROP_FRAME_COUNT:
                return 1.0
            if prop == fake_cv2.CAP_PROP_POS_MSEC:
                return 0.0
            return 0.0

        def set(self, prop: int, value: float) -> bool:
            return True

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self._read_count == 0:
                self._read_count += 1
                return True, frame.copy()
            return False, None

        def release(self) -> None:
            return None

    fake_cv2 = ModuleType("cv2")
    fake_cv2.CAP_PROP_FPS = 1
    fake_cv2.CAP_PROP_FRAME_COUNT = 2
    fake_cv2.CAP_PROP_POS_FRAMES = 3
    fake_cv2.CAP_PROP_POS_MSEC = 4
    fake_cv2.VideoCapture = lambda _path: FakeCapture()
    monkeypatch.setitem(sys.modules, "cv2", fake_cv2)

    @contextmanager
    def fake_pose_detector() -> object:
        yield lambda rgb: []

    @contextmanager
    def fake_person_detector() -> object:
        yield lambda bgr: []

    def fake_common(
        frame: object,
        *,
        detect_person: object,
        detect_pose: object,
        last_box: tuple[int, int, int, int] | None,
        last_selected_center: tuple[float, float] | None,
        miss_streak: int,
        upscale: int,
    ) -> tuple[
        list[dict[str, object]],
        tuple[int, int, int, int] | None,
        tuple[float, float] | None,
        int,
        pose_extract.FrameFallbackDebug,
    ]:
        calls["common"] += 1
        return [], None, last_selected_center, miss_streak + 1, pose_extract.FrameFallbackDebug()

    monkeypatch.setattr(pose_extract, "_open_pose_detector", fake_pose_detector)
    monkeypatch.setattr(pose_extract, "_open_person_detector", fake_person_detector)
    monkeypatch.setattr(pose_extract, "_extract_single_frame_with_fallback", fake_common)

    result = pose_extract._extract_pose_frames(
        Path("sample.mp4"),
        sample_every_frame=False,
        upscale=pose_extract.DEFAULT_SLOW_UPSCALE,
    )

    assert result == [
        {
            "frame": 0,
            "timestamp_ms": 0.0,
            "detected": False,
            "landmarks": [],
            "miss_streak": 1,
        }
    ]
    assert calls["common"] == 1


def test_extract_pose_frames_records_incrementing_miss_streaks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = np.zeros((64, 64, 3), dtype=np.uint8)

    class FakeCapture:
        def __init__(self) -> None:
            self._read_count = 0

        def isOpened(self) -> bool:  # noqa: N802
            return True

        def get(self, prop: int) -> float:
            fake_cv2 = sys.modules["cv2"]
            if prop == fake_cv2.CAP_PROP_FPS:
                return 30.0
            if prop == fake_cv2.CAP_PROP_FRAME_COUNT:
                return 2.0
            if prop == fake_cv2.CAP_PROP_POS_MSEC:
                return 0.0
            return 0.0

        def set(self, prop: int, value: float) -> bool:
            return True

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self._read_count < 2:
                self._read_count += 1
                return True, frame.copy()
            return False, None

        def release(self) -> None:
            return None

    fake_cv2 = ModuleType("cv2")
    fake_cv2.CAP_PROP_FPS = 1
    fake_cv2.CAP_PROP_FRAME_COUNT = 2
    fake_cv2.CAP_PROP_POS_FRAMES = 3
    fake_cv2.CAP_PROP_POS_MSEC = 4
    fake_cv2.VideoCapture = lambda _path: FakeCapture()
    monkeypatch.setitem(sys.modules, "cv2", fake_cv2)

    @contextmanager
    def fake_pose_detector() -> object:
        yield lambda rgb: []

    @contextmanager
    def fake_person_detector() -> object:
        yield lambda bgr: []

    def fake_common(
        frame: object,
        *,
        detect_person: object,
        detect_pose: object,
        last_box: tuple[int, int, int, int] | None,
        last_selected_center: tuple[float, float] | None,
        miss_streak: int,
        upscale: int,
    ) -> tuple[
        list[dict[str, object]],
        tuple[int, int, int, int] | None,
        tuple[float, float] | None,
        int,
        pose_extract.FrameFallbackDebug,
    ]:
        return [], None, last_selected_center, miss_streak + 1, pose_extract.FrameFallbackDebug()

    monkeypatch.setattr(pose_extract, "_open_pose_detector", fake_pose_detector)
    monkeypatch.setattr(pose_extract, "_open_person_detector", fake_person_detector)
    monkeypatch.setattr(pose_extract, "_extract_single_frame_with_fallback", fake_common)

    result = pose_extract._extract_pose_frames(
        Path("dense.mp4"),
        sample_every_frame=True,
        upscale=pose_extract.DEFAULT_DENSE_UPSCALE,
    )

    assert [int(frame_record["frame"]) for frame_record in result] == [0, 1]
    assert [int(frame_record["miss_streak"]) for frame_record in result] == [1, 2]


def test_extract_pose_frames_logs_progress_between_start_and_done(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    frame = np.zeros((64, 64, 3), dtype=np.uint8)

    class FakeCapture:
        def __init__(self) -> None:
            self._read_count = 0

        def isOpened(self) -> bool:  # noqa: N802
            return True

        def get(self, prop: int) -> float:
            fake_cv2 = sys.modules["cv2"]
            if prop == fake_cv2.CAP_PROP_FPS:
                return 30.0
            if prop == fake_cv2.CAP_PROP_FRAME_COUNT:
                return 20.0
            if prop == fake_cv2.CAP_PROP_POS_MSEC:
                return float(self._read_count * 33.3)
            return 0.0

        def set(self, prop: int, value: float) -> bool:
            del prop
            del value
            return True

        def read(self) -> tuple[bool, np.ndarray | None]:
            if self._read_count < 20:
                self._read_count += 1
                return True, frame.copy()
            return False, None

        def release(self) -> None:
            return None

    fake_cv2 = ModuleType("cv2")
    fake_cv2.CAP_PROP_FPS = 1
    fake_cv2.CAP_PROP_FRAME_COUNT = 2
    fake_cv2.CAP_PROP_POS_FRAMES = 3
    fake_cv2.CAP_PROP_POS_MSEC = 4
    fake_cv2.VideoCapture = lambda _path: FakeCapture()
    monkeypatch.setitem(sys.modules, "cv2", fake_cv2)

    @contextmanager
    def fake_pose_detector() -> object:
        yield lambda rgb: []

    @contextmanager
    def fake_person_detector() -> object:
        yield lambda bgr: []

    def fake_common(
        frame: object,
        *,
        detect_person: object,
        detect_pose: object,
        last_box: tuple[int, int, int, int] | None,
        last_selected_center: tuple[float, float] | None,
        miss_streak: int,
        upscale: int,
    ) -> tuple[
        list[dict[str, object]],
        tuple[int, int, int, int] | None,
        tuple[float, float] | None,
        int,
        pose_extract.FrameFallbackDebug,
    ]:
        del frame
        del detect_person
        del detect_pose
        del last_box
        del upscale
        next_landmarks = (
            [{"id": 0, "name": "NOSE", "x": 0.1, "y": 0.2, "z": 0.0, "visibility": 0.9}]
            if miss_streak % 2 == 0
            else []
        )
        return (
            next_landmarks,
            None,
            last_selected_center,
            miss_streak + 1,
            pose_extract.FrameFallbackDebug(),
        )

    monkeypatch.setattr(pose_extract, "_open_pose_detector", fake_pose_detector)
    monkeypatch.setattr(pose_extract, "_open_person_detector", fake_person_detector)
    monkeypatch.setattr(pose_extract, "_extract_single_frame_with_fallback", fake_common)

    caplog.set_level("INFO", logger=pose_extract.__name__)
    result = pose_extract._extract_pose_frames(
        Path("progress.mp4"),
        sample_every_frame=True,
        upscale=pose_extract.DEFAULT_DENSE_UPSCALE,
    )

    assert len(result) == 20
    progress_messages = [
        record.getMessage()
        for record in caplog.records
        if "progress_pct=" in record.getMessage()
    ]
    assert progress_messages
    boundaries = [
        int(message.split("progress_pct=")[1].split()[0])
        for message in progress_messages
    ]
    assert boundaries == list(range(5, 101, 5))


def test_extract_single_frame_with_fallback_uses_tracked_then_full_then_mediapipe() -> None:
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    calls: list[tuple[str, object]] = []

    def fake_detect_person(image: np.ndarray) -> list[pose_extract.PersonDetection]:
        calls.append(("yolo", image.shape[:2]))
        return []

    def fake_detect_pose_candidates_in_crop(
        frame: object,
        *,
        detect_pose: object,
        crop_box: tuple[int, int, int, int],
        upscale: int,
    ) -> list[list[dict[str, object]]]:
        calls.append(("mediapipe", crop_box))
        return []

    original = pose_extract._detect_pose_candidates_in_crop
    pose_extract._detect_pose_candidates_in_crop = fake_detect_pose_candidates_in_crop
    try:
        landmarks, next_box, selected_center, miss_streak, debug = (
            pose_extract._extract_single_frame_with_fallback(
                frame,
                detect_person=fake_detect_person,
                detect_pose=lambda rgb: [],
                last_box=(20, 20, 120, 90),
                last_selected_center=(0.5, 0.5),
                miss_streak=3,
                upscale=1,
            )
        )
    finally:
        pose_extract._detect_pose_candidates_in_crop = original

    assert landmarks == []
    assert next_box is None
    assert selected_center == pytest.approx((0.5, 0.5))
    assert miss_streak == 4
    assert debug.tracked_yolo_attempted is True
    assert debug.full_yolo_attempted is True
    assert debug.mediapipe_fullframe_attempted is True
    assert calls == [
        ("yolo", (70, 100)),
        ("yolo", (100, 200)),
        ("mediapipe", (0, 0, 200, 100)),
    ]


def test_extract_single_frame_with_fallback_short_circuits_after_tracked_success() -> None:
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    calls: list[str] = []

    def fake_detect_person(image: np.ndarray) -> list[pose_extract.PersonDetection]:
        calls.append("yolo")
        return [pose_extract.PersonDetection(box=(10, 20, 60, 90), confidence=0.9)]

    def fake_detect_pose_candidates_in_crop(
        frame: object,
        *,
        detect_pose: object,
        crop_box: tuple[int, int, int, int],
        upscale: int,
    ) -> list[list[dict[str, object]]]:
        calls.append("pose")
        return [[{"id": 0, "name": "NOSE", "x": 0.5, "y": 0.5, "z": 0.0, "visibility": 1.0}]]

    original = pose_extract._detect_pose_candidates_in_crop
    pose_extract._detect_pose_candidates_in_crop = fake_detect_pose_candidates_in_crop
    try:
        landmarks, next_box, selected_center, miss_streak, debug = (
            pose_extract._extract_single_frame_with_fallback(
                frame,
                detect_person=fake_detect_person,
                detect_pose=lambda rgb: [],
                last_box=(0, 0, 200, 100),
                last_selected_center=None,
                miss_streak=2,
                upscale=1,
            )
        )
    finally:
        pose_extract._detect_pose_candidates_in_crop = original

    assert len(landmarks) == 1
    assert next_box is not None
    assert selected_center == pytest.approx((0.5, 0.5))
    assert miss_streak == 0
    assert debug.tracked_yolo_attempted is True
    assert debug.full_yolo_attempted is False
    assert debug.mediapipe_fullframe_attempted is False
    assert calls == ["yolo", "pose"]


def test_extract_single_frame_with_fallback_uses_full_yolo_after_tracked_miss() -> None:
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    calls: list[tuple[str, object]] = []

    def fake_detect_person(image: np.ndarray) -> list[pose_extract.PersonDetection]:
        calls.append(("yolo", image.shape[:2]))
        if image.shape[:2] == (100, 200):
            return [pose_extract.PersonDetection(box=(40, 20, 120, 95), confidence=0.8)]
        return []

    def fake_detect_pose_candidates_in_crop(
        frame: object,
        *,
        detect_pose: object,
        crop_box: tuple[int, int, int, int],
        upscale: int,
    ) -> list[list[dict[str, object]]]:
        calls.append(("pose", crop_box))
        return [[{"id": 0, "name": "NOSE", "x": 0.5, "y": 0.5, "z": 0.0, "visibility": 1.0}]]

    original = pose_extract._detect_pose_candidates_in_crop
    pose_extract._detect_pose_candidates_in_crop = fake_detect_pose_candidates_in_crop
    try:
        landmarks, next_box, selected_center, miss_streak, debug = (
            pose_extract._extract_single_frame_with_fallback(
                frame,
                detect_person=fake_detect_person,
                detect_pose=lambda rgb: [],
                last_box=(20, 20, 120, 90),
                last_selected_center=None,
                miss_streak=0,
                upscale=1,
            )
        )
    finally:
        pose_extract._detect_pose_candidates_in_crop = original

    assert len(landmarks) == 1
    assert next_box is not None
    assert selected_center == pytest.approx((0.5, 0.5))
    assert miss_streak == 0
    assert debug.tracked_yolo_attempted is True
    assert debug.full_yolo_attempted is True
    assert debug.mediapipe_fullframe_attempted is False
    assert calls[0] == ("yolo", (70, 100))
    assert calls[1] == ("yolo", (100, 200))
    assert calls[2][0] == "pose"


def test_select_lowest_person_box_prefers_bottom_then_confidence() -> None:
    detections = [
        pose_extract.PersonDetection(box=(10, 10, 40, 40), confidence=0.99),
        pose_extract.PersonDetection(box=(20, 50, 50, 80), confidence=0.40),
        pose_extract.PersonDetection(box=(60, 50, 90, 80), confidence=0.80),
    ]

    selected = pose_extract._select_lowest_person_box(detections)

    assert selected == (60, 50, 90, 80)


def test_open_pose_detector_forces_tasks_backend_even_when_legacy_solutions_exist(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """serve-pose should ignore legacy solutions and always open the tasks backend."""
    calls = _install_fake_tasks_backend(
        monkeypatch,
        include_legacy_solutions=True,
    )
    monkeypatch.setattr(
        pose_extract,
        "_resolve_tasks_model_path",
        lambda *, search_dirs=None: Path("weights/pose_landmarker_full.task"),
    )

    with pose_extract._open_pose_detector() as detect_pose:
        assert detect_pose("frame-rgb") == []

    assert calls["entered"] is True
    assert calls["closed"] is True
    detect_images = calls["detect_images"]
    assert isinstance(detect_images, list)
    assert detect_images[0].data == "frame-rgb"


def test_open_pose_detector_fails_without_tasks_model_and_legacy_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing tasks weights should fail fast instead of silently using legacy pose."""
    temp_dir = _make_tmp_dir("weights-missing")
    weights_dir = temp_dir / "weights"
    weights_dir.mkdir(parents=True, exist_ok=True)
    _install_fake_tasks_backend(monkeypatch, include_legacy_solutions=True)
    monkeypatch.setattr(
        pose_extract,
        "get_settings",
        lambda: SimpleNamespace(weights_dir=str(weights_dir)),
    )

    with pytest.raises(RuntimeError) as exc_info, pose_extract._open_pose_detector():
        pass

    assert "Legacy fallback is disabled" in str(exc_info.value)
    assert str(weights_dir.resolve()) in str(exc_info.value)


def test_open_pose_detector_fails_without_legacy_fallback_when_tasks_init_breaks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tasks initialization errors should bubble up as fail-fast backend errors."""
    _install_fake_tasks_backend(
        monkeypatch,
        create_error=ValueError("landmarker exploded"),
    )
    monkeypatch.setattr(
        pose_extract,
        "_resolve_tasks_model_path",
        lambda *, search_dirs=None: Path("weights/pose_landmarker_full.task"),
    )

    with pytest.raises(RuntimeError) as exc_info, pose_extract._open_pose_detector():
        pass

    assert "Legacy fallback is disabled" in str(exc_info.value)
    assert "pose_landmarker_full.task" in str(exc_info.value)


def test_serialize_landmarks_preserves_shape_and_names() -> None:
    """Normalized landmark payloads should keep ids, names, and coordinates."""

    class FakePoseLandmark(IntEnum):
        NOSE = 0
        LEFT_EYE = 1

    landmarks = [
        SimpleNamespace(x=0.1, y=0.2, z=0.3, visibility=0.9),
        SimpleNamespace(x=0.4, y=0.5, z=0.6, visibility=0.8),
    ]

    serialized = pose_extract._serialize_landmarks(
        landmarks,
        pose_landmark_enum=FakePoseLandmark,
    )

    assert serialized == [
        {
            "id": 0,
            "name": "NOSE",
            "x": 0.1,
            "y": 0.2,
            "z": 0.3,
            "visibility": 0.9,
        },
        {
            "id": 1,
            "name": "LEFT_EYE",
            "x": 0.4,
            "y": 0.5,
            "z": 0.6,
            "visibility": 0.8,
        },
    ]


def _make_candidate(
    *,
    center_x: float,
    center_y: float,
    width: float = 0.1,
    height: float = 0.2,
    visibility: float = 0.9,
) -> list[dict[str, object]]:
    landmarks = [
        {
            "id": index,
            "name": f"LANDMARK_{index}",
            "x": center_x,
            "y": center_y,
            "z": 0.0,
            "visibility": visibility,
        }
        for index in range(33)
    ]
    torso_points = {
        11: (center_x - width / 2.0, center_y - height / 2.0),
        12: (center_x + width / 2.0, center_y - height / 2.0),
        23: (center_x - width / 2.0, center_y + height / 2.0),
        24: (center_x + width / 2.0, center_y + height / 2.0),
    }
    for landmark_id, (x_value, y_value) in torso_points.items():
        landmarks[landmark_id]["x"] = x_value
        landmarks[landmark_id]["y"] = y_value
    return landmarks


def _without_torso_landmarks(candidate: list[dict[str, object]]) -> list[dict[str, object]]:
    return [
        landmark
        for landmark in candidate
        if int(landmark["id"]) not in pose_extract.TORSO_LANDMARK_IDS
    ]


def test_select_pose_candidate_prefers_lowest_person_on_first_detection() -> None:
    """Initial selection should pick the lowest visible person in frame."""
    upper_candidate = _make_candidate(center_x=0.8, center_y=0.25, visibility=0.99)
    lower_candidate = _make_candidate(center_x=0.3, center_y=0.75, visibility=0.60)

    selected, selected_center = pose_extract._select_pose_candidate(
        [upper_candidate, lower_candidate],
        last_selected_center=None,
    )

    assert selected == lower_candidate
    assert selected_center == pytest.approx((0.3, 0.75))


def test_select_pose_candidate_prefers_lowest_person_even_when_previous_center_is_nearby() -> None:
    """Subsequent frames should still pick the currently lowest person in frame."""
    near_previous_candidate = _make_candidate(center_x=0.31, center_y=0.69, visibility=0.95)
    lower_but_far_candidate = _make_candidate(center_x=0.85, center_y=0.92, visibility=0.55)

    selected, selected_center = pose_extract._select_pose_candidate(
        [lower_but_far_candidate, near_previous_candidate],
        last_selected_center=(0.30, 0.70),
    )

    assert selected == lower_but_far_candidate
    assert selected_center == pytest.approx((0.85, 0.92))


def test_select_pose_candidate_picks_lowest_person_across_three_candidates() -> None:
    """The lowest person should win even when more than two candidates are present."""
    upper_candidate = _make_candidate(center_x=0.15, center_y=0.20, visibility=0.99)
    middle_candidate = _make_candidate(center_x=0.35, center_y=0.55, visibility=0.99)
    lowest_candidate = _make_candidate(center_x=0.75, center_y=0.90, visibility=0.40)

    selected, selected_center = pose_extract._select_pose_candidate(
        [middle_candidate, upper_candidate, lowest_candidate],
        last_selected_center=(0.10, 0.10),
    )

    assert selected == lowest_candidate
    assert selected_center == pytest.approx((0.75, 0.90))


def test_select_pose_candidate_breaks_equal_height_ties_by_visibility_then_torso_area() -> None:
    """Tie-breaking should remain stable when candidates share the same height."""
    lower_visibility_candidate = _make_candidate(
        center_x=0.20,
        center_y=0.88,
        width=0.30,
        height=0.30,
        visibility=0.60,
    )
    higher_visibility_candidate = _make_candidate(
        center_x=0.50,
        center_y=0.88,
        width=0.10,
        height=0.10,
        visibility=0.80,
    )
    same_visibility_smaller_torso = _make_candidate(
        center_x=0.30,
        center_y=0.88,
        width=0.08,
        height=0.08,
        visibility=0.75,
    )
    same_visibility_larger_torso = _make_candidate(
        center_x=0.60,
        center_y=0.88,
        width=0.20,
        height=0.20,
        visibility=0.75,
    )

    selected, selected_center = pose_extract._select_pose_candidate(
        [lower_visibility_candidate, higher_visibility_candidate],
        last_selected_center=None,
    )
    assert selected == higher_visibility_candidate
    assert selected_center == pytest.approx((0.50, 0.88))

    selected, selected_center = pose_extract._select_pose_candidate(
        [same_visibility_smaller_torso, same_visibility_larger_torso],
        last_selected_center=None,
    )
    assert selected == same_visibility_larger_torso
    assert selected_center == pytest.approx((0.60, 0.88))


def test_select_pose_candidate_keeps_previous_center_when_candidates_disappear() -> None:
    """Missing detections should not reset the last tracked center."""
    selected, selected_center = pose_extract._select_pose_candidate(
        [],
        last_selected_center=(0.28, 0.66),
    )

    assert selected == []
    assert selected_center == pytest.approx((0.28, 0.66))


def test_select_pose_candidate_falls_back_to_full_landmark_mean_without_torso_points() -> None:
    """Center estimation should fall back to all landmarks when torso points are missing."""
    upper_candidate = _without_torso_landmarks(
        _make_candidate(center_x=0.20, center_y=0.30, visibility=0.90)
    )
    lower_candidate = _without_torso_landmarks(
        _make_candidate(center_x=0.65, center_y=0.80, visibility=0.70)
    )

    selected, selected_center = pose_extract._select_pose_candidate(
        [upper_candidate, lower_candidate],
        last_selected_center=None,
    )

    assert selected == lower_candidate
    assert selected_center == pytest.approx((0.65, 0.80))


def test_detect_pose_with_tasks_backend_serializes_all_candidates() -> None:
    """Tasks backend should expose every detected pose candidate to the selector."""

    class FakePoseLandmark(IntEnum):
        NOSE = 0
        LEFT_EYE = 1

    prediction = SimpleNamespace(
        pose_landmarks=[
            [
                SimpleNamespace(x=0.1, y=0.2, z=0.3, visibility=0.9),
                SimpleNamespace(x=0.4, y=0.5, z=0.6, visibility=0.8),
            ],
            [
                SimpleNamespace(x=0.7, y=0.8, z=0.9, visibility=0.7),
                SimpleNamespace(x=0.2, y=0.3, z=0.4, visibility=0.6),
            ],
        ]
    )
    fake_pose_landmarker = SimpleNamespace(detect=lambda image: prediction)
    fake_mp = SimpleNamespace(
        Image=lambda image_format, data: SimpleNamespace(image_format=image_format, data=data),
        ImageFormat=SimpleNamespace(SRGB="srgb"),
    )

    candidates = pose_extract._detect_pose_with_tasks_backend(
        mp_module=fake_mp,
        pose_landmarker=fake_pose_landmarker,
        rgb="frame-rgb",
        pose_landmark_enum=FakePoseLandmark,
    )

    assert len(candidates) == 2
    assert candidates[0][0]["x"] == 0.1
    assert candidates[1][0]["x"] == 0.7


def test_build_tasks_pose_landmarker_options_requests_multiple_poses() -> None:
    """Tasks backend options should enable multi-pose detection for candidate selection."""

    class FakeBaseOptions:
        def __init__(self, *, model_asset_path: str) -> None:
            self.model_asset_path = model_asset_path

    class FakePoseLandmarkerOptions:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

    options = pose_extract._build_tasks_pose_landmarker_options(
        model_path=Path("weights/pose_landmarker_full.task"),
        BaseOptions=FakeBaseOptions,
        PoseLandmarkerOptions=FakePoseLandmarkerOptions,
    )

    assert options.kwargs["num_poses"] == pose_extract.TASKS_NUM_POSES
    assert Path(options.kwargs["base_options"].model_asset_path) == Path(
        "weights/pose_landmarker_full.task"
    )


def test_build_pose_debug_output_paths_uses_expected_workspace_names() -> None:
    """Local debug pose overlays should use stable filenames in the workspace."""
    workspace = Path("data/serve_pose/analyses/sample-analysis")

    output_paths = pose_extract.build_pose_debug_output_paths(workspace)

    assert output_paths.user_pose_debug_path == workspace / "user_pose_slow_debug.mp4"
    assert output_paths.reference_pose_debug_path == workspace / "reference_pose_slow_debug.mp4"


def test_draw_pose_debug_overlay_draws_visible_skeleton() -> None:
    """Detected pose overlays should visibly modify the debug frame."""
    frame = np.zeros((120, 120, 3), dtype=np.uint8)
    active_pose_frame = {
        "frame": 30,
        "timestamp_ms": 1_000.0,
        "detected": True,
        "landmarks": _make_candidate(center_x=0.5, center_y=0.6),
    }

    rendered = pose_extract._draw_pose_debug_overlay(
        frame,
        active_pose_frame=active_pose_frame,
        label="user_slow_pose",
        frame_index=45,
    )

    assert rendered.shape == frame.shape
    assert int(rendered.sum()) > 0


def test_draw_pose_debug_overlay_includes_miss_streak_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = np.zeros((120, 120, 3), dtype=np.uint8)
    captured: dict[str, object] = {}

    def fake_draw_debug_text(frame_image: object, lines: list[str]) -> None:
        captured["lines"] = lines

    monkeypatch.setattr(pose_extract, "_draw_debug_text", fake_draw_debug_text)

    rendered = pose_extract._draw_pose_debug_overlay(
        frame,
        active_pose_frame={
            "frame": 12,
            "timestamp_ms": 400.0,
            "detected": False,
            "landmarks": [],
            "miss_streak": 3,
        },
        label="user_slow_pose",
        frame_index=12,
    )

    assert rendered.shape == frame.shape
    lines = captured["lines"]
    assert isinstance(lines, list)
    assert "miss_streak=3" in lines


def test_draw_pose_debug_overlay_uses_safe_miss_streak_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = np.zeros((120, 120, 3), dtype=np.uint8)
    captured: dict[str, object] = {}

    def fake_draw_debug_text(frame_image: object, lines: list[str]) -> None:
        captured["lines"] = lines

    monkeypatch.setattr(pose_extract, "_draw_debug_text", fake_draw_debug_text)

    pose_extract._draw_pose_debug_overlay(
        frame,
        active_pose_frame={
            "frame": 5,
            "timestamp_ms": 200.0,
            "detected": True,
            "landmarks": [],
        },
        label="user_slow_pose",
        frame_index=5,
    )

    lines = captured["lines"]
    assert isinstance(lines, list)
    assert "miss_streak=n/a" in lines
