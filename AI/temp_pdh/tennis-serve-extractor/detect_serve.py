from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

try:
    import cv2
except ModuleNotFoundError:  # pragma: no cover - exercised at runtime environment.
    cv2 = None  # type: ignore[assignment]

try:
    import tensorflow as tf
except ModuleNotFoundError:  # pragma: no cover - exercised at runtime environment.
    tf = None  # type: ignore[assignment]


EXCLUDED_KEYPOINTS = ("left_eye", "right_eye", "left_ear", "right_ear")
CLASS_INDEX_SERVE = 3
EXPECTED_FEATURE_LENGTH = 26


def _require_runtime_dependencies() -> None:
    if cv2 is None:
        raise RuntimeError(
            "opencv-python is required to read videos. "
            "Install dependencies from AI/requirements-serve-pose.txt."
        )
    if tf is None:
        raise RuntimeError(
            "tensorflow-cpu is required to run MoveNet and tennis_rnn.h5. "
            "Install dependencies from AI/requirements-serve-pose.txt."
        )


@dataclass(frozen=True)
class ServeEvent:
    frame_id: int
    serve_probability: float


class RoI:
    """Track a square region-of-interest around player keypoints."""

    def __init__(self, shape: tuple[int, int, int]) -> None:
        self.frame_width = shape[1]
        self.frame_height = shape[0]
        self.width = self.frame_width
        self.height = self.frame_height
        self.center_x = shape[1] // 2
        self.center_y = shape[0] // 2

    def extract_subframe(self, frame: np.ndarray) -> np.ndarray:
        top = max(0, self.center_y - self.height // 2)
        bottom = min(self.frame_height, self.center_y + self.height // 2)
        left = max(0, self.center_x - self.width // 2)
        right = min(self.frame_width, self.center_x + self.width // 2)
        return frame[top:bottom, left:right]

    def transform_to_subframe_coordinates(self, keypoints_from_tf: np.ndarray) -> np.ndarray:
        keypoints_pixels = np.squeeze(
            np.multiply(keypoints_from_tf, [self.width, self.width, 1])
        ) - np.array([(self.width - self.height) // 2, 0, 0])
        return keypoints_pixels

    def transform_to_frame_coordinates(self, keypoints_from_tf: np.ndarray) -> np.ndarray:
        keypoints_pixels_subframe = self.transform_to_subframe_coordinates(keypoints_from_tf)
        keypoints_pixels_frame = keypoints_pixels_subframe.copy()
        keypoints_pixels_frame[:, 0] += self.center_y - self.height // 2
        keypoints_pixels_frame[:, 1] += self.center_x - self.width // 2
        return keypoints_pixels_frame

    def update(self, keypoints_pixels: np.ndarray) -> None:
        visible_keypoints = keypoints_pixels[keypoints_pixels[:, 2] > 0]
        if visible_keypoints.size == 0:
            self.reset()
            return

        min_x = int(np.min(visible_keypoints[:, 1]))
        min_y = int(np.min(visible_keypoints[:, 0]))
        max_x = int(np.max(visible_keypoints[:, 1]))
        max_y = int(np.max(visible_keypoints[:, 0]))

        prob_mean = float(np.mean(visible_keypoints[:, 2]))
        if self.width != self.frame_width and prob_mean < 0.3:
            self.reset()
            return

        next_width = int((max_x - min_x) * 1.3)
        next_height = int((max_y - min_y) * 1.3)

        if next_height < 150 or next_width < 10:
            self.reset()
            return

        next_square = max(next_width, next_height)
        next_square = max(2, next_square)

        center_x = (min_x + max_x) // 2
        center_y = (min_y + max_y) // 2

        half = next_square // 2
        if center_x + half >= self.frame_width:
            center_x = self.frame_width - half - 1
        if center_x - half < 0:
            center_x = half + 1
        if center_y + half >= self.frame_height:
            center_y = self.frame_height - half - 1
        if center_y - half < 0:
            center_y = half + 1

        if center_x + half >= self.frame_width or center_y + half >= self.frame_height:
            self.reset()
            return
        if center_x - half < 0 or center_y - half < 0:
            self.reset()
            return

        self.center_x = center_x
        self.center_y = center_y
        self.width = next_square
        self.height = next_square

    def reset(self) -> None:
        self.width = self.frame_width
        self.height = self.frame_height
        self.center_x = self.frame_width // 2
        self.center_y = self.frame_height // 2


class MoveNetPoseExtractor:
    """MoveNet(TFLite) wrapper + ROI tracker."""

    KEYPOINT_DICT = {
        "nose": 0,
        "left_eye": 1,
        "right_eye": 2,
        "left_ear": 3,
        "right_ear": 4,
        "left_shoulder": 5,
        "right_shoulder": 6,
        "left_elbow": 7,
        "right_elbow": 8,
        "left_wrist": 9,
        "right_wrist": 10,
        "left_hip": 11,
        "right_hip": 12,
        "left_knee": 13,
        "right_knee": 14,
        "left_ankle": 15,
        "right_ankle": 16,
    }
    EDGES = {
        (0, 1): "m",
        (0, 2): "c",
        (1, 3): "m",
        (2, 4): "c",
        (0, 5): "m",
        (0, 6): "c",
        (5, 7): "m",
        (7, 9): "m",
        (6, 8): "c",
        (8, 10): "c",
        (5, 6): "y",
        (5, 11): "m",
        (6, 12): "c",
        (11, 12): "y",
        (11, 13): "m",
        (13, 15): "m",
        (12, 14): "c",
        (14, 16): "c",
    }
    COLORS = {"c": (255, 255, 0), "m": (255, 0, 255), "y": (0, 255, 255)}

    def __init__(
        self,
        model_path: Path,
        frame_shape: tuple[int, int, int],
        input_scale: str = "auto",
    ) -> None:
        _require_runtime_dependencies()
        if tf is None:  # pragma: no cover - guarded by _require_runtime_dependencies.
            raise RuntimeError("TensorFlow is not available.")

        self.interpreter = tf.lite.Interpreter(model_path=str(model_path))
        self.interpreter.allocate_tensors()

        input_details = self.interpreter.get_input_details()[0]
        output_details = self.interpreter.get_output_details()[0]

        self.input_index = input_details["index"]
        self.output_index = output_details["index"]
        self.input_dtype = np.dtype(input_details["dtype"])
        self.input_scale = input_scale

        input_shape = input_details["shape"]
        if len(input_shape) != 4:
            raise ValueError(f"Unexpected MoveNet input shape: {input_shape}")
        self.input_height = int(input_shape[1])
        self.input_width = int(input_shape[2])

        self.roi = RoI(frame_shape)
        self.keypoints_with_scores = np.zeros((1, 1, 17, 3), dtype=np.float32)
        self.keypoints_pixels_frame = np.zeros((17, 3), dtype=np.float32)

    def extract(self, frame: np.ndarray) -> None:
        if tf is None:  # pragma: no cover - guarded by _require_runtime_dependencies.
            raise RuntimeError("TensorFlow is not available.")

        subframe = self.roi.extract_subframe(frame)
        if subframe.size == 0:
            self.roi.reset()
            subframe = self.roi.extract_subframe(frame)
        input_image = self._prepare_input(subframe)

        self.interpreter.set_tensor(self.input_index, input_image)
        self.interpreter.invoke()
        self.keypoints_with_scores = self.interpreter.get_tensor(self.output_index)
        self.keypoints_pixels_frame = self.roi.transform_to_frame_coordinates(
            self.keypoints_with_scores
        )

    def discard(self, keypoints: tuple[str, ...]) -> None:
        for keypoint in keypoints:
            idx = self.KEYPOINT_DICT[keypoint]
            self.keypoints_with_scores[0, 0, idx, 2] = 0.0
            self.keypoints_pixels_frame[idx, 2] = 0.0

    def _prepare_input(self, subframe: np.ndarray) -> np.ndarray:
        if tf is None:  # pragma: no cover - guarded by _require_runtime_dependencies.
            raise RuntimeError("TensorFlow is not available.")

        resized = tf.image.resize_with_pad(
            np.expand_dims(subframe, axis=0), self.input_height, self.input_width
        )
        resized_np = np.asarray(resized)

        if self.input_scale == "auto":
            if np.issubdtype(self.input_dtype, np.floating):
                prepared = resized_np.astype(np.float32) / 255.0
            else:
                prepared = resized_np
        elif self.input_scale == "0_255":
            prepared = resized_np
        elif self.input_scale == "0_1":
            prepared = resized_np.astype(np.float32) / 255.0
        else:
            raise ValueError(f"Unsupported input_scale: {self.input_scale}")

        return prepared.astype(self.input_dtype)


def build_feature_vector(
    keypoints_with_scores: np.ndarray, *, left_handed: bool = False
) -> np.ndarray | None:
    """Convert [1,1,17,3] keypoints to 26-dim vector (13 keypoints x [y,x])."""
    keypoints = keypoints_with_scores.reshape(17, 3).copy()
    if left_handed:
        keypoints[:, 1] = 1.0 - keypoints[:, 1]

    valid = keypoints[keypoints[:, 2] > 0][:, :2]
    if valid.shape[0] != 13:
        return None

    feature = valid.reshape(EXPECTED_FEATURE_LENGTH).astype(np.float32)
    return feature


class ServeDetector:
    def __init__(
        self,
        predictor: Callable[[np.ndarray], np.ndarray],
        *,
        window_size: int,
        threshold: float,
        cooldown_frames: int,
    ) -> None:
        if window_size <= 0:
            raise ValueError("window_size must be > 0")
        if cooldown_frames < 0:
            raise ValueError("cooldown_frames must be >= 0")

        self.predictor = predictor
        self.window_size = window_size
        self.threshold = threshold
        self.cooldown_frames = cooldown_frames

        self.features_pool: list[np.ndarray] = []
        self.valid_frame_count = 0
        self.window_count = 0
        self.max_serve_probability = 0.0
        self.last_serve_probability = 0.0
        self.frames_since_last_event = cooldown_frames
        self.serve_events: list[ServeEvent] = []

    def update(self, frame_id: int, feature_vector: np.ndarray | None) -> None:
        event_detected = False

        if feature_vector is not None:
            self.valid_frame_count += 1
            self.features_pool.append(feature_vector)

            if len(self.features_pool) == self.window_size:
                features_seq = np.asarray(self.features_pool, dtype=np.float32).reshape(
                    1, self.window_size, EXPECTED_FEATURE_LENGTH
                )
                probs = np.asarray(self.predictor(features_seq), dtype=np.float32).reshape(-1)
                if probs.size < CLASS_INDEX_SERVE + 1:
                    raise ValueError(
                        "RNN output must include serve index "
                        f"{CLASS_INDEX_SERVE}, got shape {probs.shape}"
                    )

                self.window_count += 1
                serve_prob = float(probs[CLASS_INDEX_SERVE])
                self.max_serve_probability = max(self.max_serve_probability, serve_prob)
                self.last_serve_probability = serve_prob

                if (
                    serve_prob >= self.threshold
                    and self.frames_since_last_event >= self.cooldown_frames
                ):
                    self.serve_events.append(
                        ServeEvent(frame_id=frame_id, serve_probability=serve_prob)
                    )
                    self.frames_since_last_event = 0
                    event_detected = True

                self.features_pool = self.features_pool[1:]

        if not event_detected:
            self.frames_since_last_event += 1

    def to_result(
        self,
        *,
        video_path: Path,
        frame_count: int,
        left_handed: bool,
        input_scale: str,
    ) -> dict[str, Any]:
        insufficient_data = self.valid_frame_count < self.window_size
        insufficient_reason = (
            f"valid_frame_count({self.valid_frame_count}) < window_size({self.window_size})"
            if insufficient_data
            else ""
        )

        serve_count = len(self.serve_events)
        serve_detected = (serve_count >= 1) and (not insufficient_data)

        return {
            "video_path": str(video_path),
            "serve_detected": serve_detected,
            "serve_count": serve_count,
            "serve_events": [
                {
                    "frame_id": event.frame_id,
                    "serve_probability": round(event.serve_probability, 6),
                }
                for event in self.serve_events
            ],
            "max_serve_probability": round(self.max_serve_probability, 6),
            "frame_count": frame_count,
            "valid_frame_count": self.valid_frame_count,
            "window_count": self.window_count,
            "window_size": self.window_size,
            "threshold": self.threshold,
            "cooldown_frames": self.cooldown_frames,
            "left_handed": left_handed,
            "input_scale": input_scale,
            "insufficient_data": insufficient_data,
            "insufficient_reason": insufficient_reason,
        }


def _build_predictor(model: Any) -> Callable[[np.ndarray], np.ndarray]:
    def predict(features_seq: np.ndarray) -> np.ndarray:
        output = model(features_seq, training=False)
        if hasattr(output, "numpy"):
            output = output.numpy()
        output_np = np.asarray(output, dtype=np.float32)
        if output_np.ndim == 2:
            output_np = output_np[0]
        return output_np

    return predict


def _draw_keypoints(
    frame: np.ndarray, keypoints_pixels: np.ndarray, confidence_threshold: float = 0.01
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    for ky, kx, kp_conf in keypoints_pixels:
        if kp_conf > confidence_threshold:
            cv2.circle(frame, (int(kx), int(ky)), 3, (0, 255, 0), -1)


def _draw_edges(
    frame: np.ndarray, keypoints_pixels: np.ndarray, confidence_threshold: float = 0.01
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    for (p1, p2), color in MoveNetPoseExtractor.EDGES.items():
        y1, x1, c1 = keypoints_pixels[p1]
        y2, x2, c2 = keypoints_pixels[p2]
        if c1 > confidence_threshold and c2 > confidence_threshold:
            cv2.line(
                frame,
                (int(x1), int(y1)),
                (int(x2), int(y2)),
                MoveNetPoseExtractor.COLORS[color],
                2,
            )


def _draw_roi(frame: np.ndarray, roi: RoI) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    top_left = (roi.center_x - roi.width // 2, roi.center_y - roi.height // 2)
    bottom_right = (roi.center_x + roi.width // 2, roi.center_y + roi.height // 2)
    cv2.rectangle(frame, top_left, bottom_right, (0, 255, 255), 2)


def _draw_debug_overlay(
    frame: np.ndarray, frame_id: int, detector: ServeDetector, roi: RoI
) -> None:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        return
    is_event = bool(detector.serve_events and detector.serve_events[-1].frame_id == frame_id)
    event_color = (0, 255, 0) if is_event else (0, 0, 255)

    cv2.putText(
        frame, f"Frame: {frame_id}", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2
    )
    cv2.putText(
        frame,
        f"ServeProb(last): {detector.last_serve_probability:.4f}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 165, 255),
        2,
    )
    cv2.putText(
        frame,
        f"ServeCount: {len(detector.serve_events)}",
        (20, 90),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        event_color,
        2,
    )
    cv2.putText(
        frame,
        f"ValidFrames: {detector.valid_frame_count} / Window: {detector.window_size}",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 165, 255),
        2,
    )
    if is_event:
        cv2.putText(
            frame,
            "SERVE EVENT",
            (roi.center_x - 70, max(20, roi.center_y - roi.height // 2 - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            event_color,
            2,
        )


def _create_debug_writer(cap: Any, output_path: Path) -> Any:
    if cv2 is None:  # pragma: no cover - exercised only at runtime.
        raise RuntimeError("OpenCV is not available.")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    if (not np.isfinite(fps)) or fps <= 0:
        fps = 30.0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(
        str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )
    if not writer.isOpened():
        raise RuntimeError(f"Failed to open debug video writer: {output_path}")
    return writer


def _load_rnn_model(rnn_path: Path) -> Any:
    if tf is None:  # pragma: no cover - guarded by dependency check.
        raise RuntimeError("TensorFlow is not available.")

    try:
        return tf.keras.models.load_model(str(rnn_path), compile=False)
    except TypeError as exc:
        message = str(exc)
        if "GRU" not in message or "time_major" not in message:
            raise

        class CompatibleGRU(tf.keras.layers.GRU):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                kwargs.pop("time_major", None)
                super().__init__(*args, **kwargs)

        print(
            "INFO: Applying GRU compatibility loader for legacy model config "
            "(removed `time_major` argument)."
        )
        return tf.keras.models.load_model(
            str(rnn_path), compile=False, custom_objects={"GRU": CompatibleGRU}
        )


def parse_args() -> argparse.Namespace:
    base_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Detect tennis serve events from a video.")
    parser.add_argument("--video", required=True, help="Path to input video file.")
    parser.add_argument(
        "--movenet",
        default=str(base_dir / "movenet.tflite"),
        help="Path to MoveNet TFLite model.",
    )
    parser.add_argument(
        "--rnn",
        default=str(base_dir / "tennis_rnn.h5"),
        help="Path to tennis RNN model (.h5).",
    )
    parser.add_argument(
        "--json-out",
        default=str(base_dir / "serve_result.json"),
        help="Path to output JSON result.",
    )
    parser.add_argument(
        "--window-size", type=int, default=30, help="Number of valid frames per RNN window."
    )
    parser.add_argument(
        "--threshold", type=float, default=0.98, help="Serve probability threshold."
    )
    parser.add_argument(
        "--cooldown-frames",
        type=int,
        default=60,
        help="Minimum frames between serve events.",
    )
    parser.add_argument(
        "--left-handed",
        action="store_true",
        help="Mirror x-coordinate for left-handed player.",
    )
    parser.add_argument(
        "--input-scale",
        choices=("auto", "0_255", "0_1"),
        default="auto",
        help="MoveNet input scaling mode.",
    )
    parser.add_argument(
        "--debug-video-out",
        default="",
        help="Optional output path for debug overlay video (.mp4).",
    )
    return parser.parse_args()


def run_detection(args: argparse.Namespace) -> dict[str, Any]:
    _require_runtime_dependencies()

    video_path = Path(args.video).resolve()
    movenet_path = Path(args.movenet).resolve()
    rnn_path = Path(args.rnn).resolve()
    json_out = Path(args.json_out).resolve()
    debug_video_out = Path(args.debug_video_out).resolve() if args.debug_video_out else None

    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    if not movenet_path.exists():
        raise FileNotFoundError(f"MoveNet model not found: {movenet_path}")
    if not rnn_path.exists():
        raise FileNotFoundError(f"RNN model not found: {rnn_path}")

    if tf is None or cv2 is None:  # pragma: no cover - guarded by dependency check.
        raise RuntimeError("Required runtime dependencies are missing.")

    model = _load_rnn_model(rnn_path)
    detector = ServeDetector(
        _build_predictor(model),
        window_size=args.window_size,
        threshold=args.threshold,
        cooldown_frames=args.cooldown_frames,
    )

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")
    debug_writer = _create_debug_writer(cap, debug_video_out) if debug_video_out else None

    frame_count = 0
    extractor: MoveNetPoseExtractor | None = None
    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame_count += 1
            if extractor is None:
                extractor = MoveNetPoseExtractor(
                    model_path=movenet_path, frame_shape=frame.shape, input_scale=args.input_scale
                )

            extractor.extract(frame)
            extractor.discard(EXCLUDED_KEYPOINTS)
            feature_vector = build_feature_vector(
                extractor.keypoints_with_scores, left_handed=args.left_handed
            )
            detector.update(frame_id=frame_count, feature_vector=feature_vector)

            if debug_writer is not None:
                debug_frame = frame.copy()
                _draw_edges(debug_frame, extractor.keypoints_pixels_frame)
                _draw_keypoints(debug_frame, extractor.keypoints_pixels_frame)
                _draw_roi(debug_frame, extractor.roi)
                _draw_debug_overlay(debug_frame, frame_count, detector, extractor.roi)
                debug_writer.write(debug_frame)

            extractor.roi.update(extractor.keypoints_pixels_frame)
    finally:
        cap.release()
        if debug_writer is not None:
            debug_writer.release()

    result = detector.to_result(
        video_path=video_path,
        frame_count=frame_count,
        left_handed=args.left_handed,
        input_scale=args.input_scale,
    )

    if frame_count == 0:
        result["insufficient_data"] = True
        result["insufficient_reason"] = "No readable frames found in video."
        result["serve_detected"] = False
    result["debug_video_out"] = str(debug_video_out) if debug_video_out else ""

    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    return result


def _print_summary(result: dict[str, Any], json_out: Path) -> None:
    print(f"serve_detected={result['serve_detected']}")
    print(
        "serve_count={serve_count}, max_serve_probability={max_prob:.6f}".format(
            serve_count=result["serve_count"],
            max_prob=result["max_serve_probability"],
        )
    )
    print(
        (
            "frame_count={frame_count}, valid_frame_count={valid_frame_count}, "
            "window_count={window_count}"
        ).format(
            frame_count=result["frame_count"],
            valid_frame_count=result["valid_frame_count"],
            window_count=result["window_count"],
        )
    )
    if result["insufficient_data"]:
        print(f"insufficient_reason={result['insufficient_reason']}")
    print(f"json_out={json_out}")


def main() -> int:
    args = parse_args()
    json_out = Path(args.json_out).resolve()

    try:
        result = run_detection(args)
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 1

    _print_summary(result, json_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
