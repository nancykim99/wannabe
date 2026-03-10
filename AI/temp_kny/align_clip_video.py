import json
import os
import subprocess
import sys

SEGMENTS = [
    ("toss",      "토스",   "toss_start",      "toss_end"),
    ("backswing", "백스윙", "backswing_start",  "backswing_end"),
    ("finish",    "피니쉬", "finish_start",     "finish_end"),
]


def load_phases(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def duration_ms(phases: dict, s_key: str, e_key: str) -> float:
    return phases[e_key]["timestamp_ms"] - phases[s_key]["timestamp_ms"]


def ms_to_ts(ms: float, fps: float = 30.0) -> str:
    total_sec = ms / 1000.0
    h = int(total_sec // 3600)
    m = int((total_sec % 3600) // 60)
    s = int(total_sec % 60)
    f = int(round((total_sec % 1) * fps))
    if f >= int(fps):
        f = int(fps) - 1
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"


def clip(
    video: str,
    start_ms: float,
    dur_ms: float,
    out: str,
    speed: float = 1.0,
) -> bool:
    """영상 구간 클리핑 + 속도 조절 (speed > 1: 빠르게, < 1: 느리게)"""
    if dur_ms <= 0:
        print(f"  [SKIP] 구간 길이 0 이하: {out}")
        return False

    pts_scale = 1.0 / speed  # setpts: 클수록 느려짐

    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{start_ms / 1000:.3f}",
        "-i", video,
        "-t", f"{dur_ms / 1000:.3f}",
        "-filter:v", f"setpts={pts_scale:.6f}*PTS",
        "-an",
        "-c:v", "libx264",
        "-avoid_negative_ts", "make_zero",
        out,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  [ERROR] {result.stderr[-300:]}")
        return False

    size_kb = os.path.getsize(out) // 1024
    print(f"  [OK] {os.path.basename(out)}  {size_kb} KB  (speed x{speed:.3f})")
    return True


def concat(clip_paths: list, out_path: str) -> bool:
    """여러 클립을 순서대로 이어붙인다."""
    concat_list_path = out_path + ".list.txt"
    with open(concat_list_path, "w", encoding="utf-8") as f:
        for p in clip_paths:
            f.write(f"file '{os.path.abspath(p)}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_list_path,
        "-c", "copy",
        out_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    os.remove(concat_list_path)

    if result.returncode != 0:
        print(f"  [ERROR concat] {result.stderr[-300:]}")
        return False

    size_kb = os.path.getsize(out_path) // 1024
    print(f"  [OK] {os.path.basename(out_path)}  {size_kb} KB")
    return True


def align(
    ref_phases: dict,
    ref_video: str,
    target_phases: dict,
    target_video: str,
    out_dir: str,
    fps: float = 30.0,
) -> dict:
    os.makedirs(out_dir, exist_ok=True)

    ref_clips    = []
    target_clips = []
    ref_durs: dict = {}  # key → ms (합본 타임스탬프 계산용)

    # ── 구간별 클리핑 ────────────────────────────────
    for key, label, s_key, e_key in SEGMENTS:
        ref_dur_ms    = duration_ms(ref_phases,    s_key, e_key)
        target_dur_ms = duration_ms(target_phases, s_key, e_key)

        if ref_dur_ms <= 0:
            print(f"[SKIP] {label} 기준 구간 길이 0 이하")
            continue

        print(f"\n[{label}]  기준={ref_dur_ms:.0f}ms  타겟={target_dur_ms:.0f}ms", end="")
        if target_dur_ms > 0:
            speed_ratio = target_dur_ms / ref_dur_ms
            print(f"  →  타겟 speed x{speed_ratio:.3f}")
        else:
            print("  →  타겟 구간 없음 (SKIP)")

        ref_clip_path    = os.path.join(out_dir, f"{key}_ref.mp4")
        target_clip_path = os.path.join(out_dir, f"{key}_target.mp4")

        ref_clipped = clip(
            ref_video,
            ref_phases[s_key]["timestamp_ms"],
            ref_dur_ms,
            ref_clip_path,
            speed=1.0,
        )
        if ref_clipped:
            ref_clips.append(ref_clip_path)
            ref_durs[key] = ref_dur_ms

        if target_dur_ms > 0:
            target_clipped = clip(
                target_video,
                target_phases[s_key]["timestamp_ms"],
                target_dur_ms,
                target_clip_path,
                speed=speed_ratio,
            )
            if target_clipped:
                target_clips.append(target_clip_path)

    # ── 합본 생성 ─────────────────────────────────────
    print("\n[합본 생성]")
    ref_merged_path    = os.path.join(out_dir, "output2_aligned.mp4")
    target_merged_path = os.path.join(out_dir, "output_aligned.mp4")
    concat(ref_clips,    ref_merged_path)
    concat(target_clips, target_merged_path)

    # ── 타임스탬프 JSON ───────────────────────────────
    timestamps: dict = {}
    elapsed_ms = 0.0
    for key, _label, _s_key, _e_key in SEGMENTS:
        if key not in ref_durs:
            continue
        phase_dur_ms = ref_durs[key]
        timestamps[key] = {
            "start_ms": elapsed_ms,
            "end_ms":   elapsed_ms + phase_dur_ms,
            "start":    ms_to_ts(elapsed_ms, fps),
            "end":      ms_to_ts(elapsed_ms + phase_dur_ms, fps),
        }
        elapsed_ms += phase_dur_ms

    timestamps_path = os.path.join(out_dir, "aligned_timestamps.json")
    with open(timestamps_path, "w", encoding="utf-8") as f:
        json.dump(timestamps, f, ensure_ascii=False, indent=2)
    print(f"[INFO] 타임스탬프 저장: {timestamps_path}")

    print(f"\n[DONE] 저장 위치: {out_dir}")
    return timestamps