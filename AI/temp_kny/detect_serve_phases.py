import json
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

# ── 관절 ID ─────────────────────────────────────────
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW,    R_ELBOW    = 13, 14
L_WRIST,    R_WRIST    = 15, 16

TOSS_WRIST   = L_WRIST    # 오른손잡이: 왼손=토스
HIT_WRIST    = R_WRIST    # 오른손잡이: 오른손=스윙
HIT_SHOULDER = R_SHOULDER


# ── 유틸 ────────────────────────────────────────────
def ms_to_ts(ms: float, fps: float) -> str:
    """밀리초 → HH:MM:SS:FF"""
    total_s = ms / 1000.0
    h = int(total_s // 3600)
    m = int((total_s % 3600) // 60)
    s = int(total_s % 60)
    f = int(round((total_s % 1) * fps))
    if f >= int(fps):
        f = int(fps) - 1
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"


def extract_series(
    data: list, joint_id: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rows = [
        (d["frame"], d["timestamp_ms"], d["landmarks"][joint_id])
        for d in data if d["detected"]
    ]
    frames     = np.array([r[0] for r in rows])
    timestamps = np.array([r[1] for r in rows], dtype=float)
    y          = np.array([r[2]["y"] for r in rows])
    return frames, timestamps, y


def smooth(arr: np.ndarray, sigma: float = 2.5) -> np.ndarray:
    return gaussian_filter1d(arr, sigma)


def vel(arr: np.ndarray) -> np.ndarray:
    return np.gradient(arr)


# ── 단계 감지 ────────────────────────────────────────
def detect_phases(
    data: list, fps: float, handed: str = "right"
) -> tuple[dict, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    global TOSS_WRIST, HIT_WRIST, HIT_SHOULDER
    if handed == "left":
        TOSS_WRIST, HIT_WRIST = R_WRIST, L_WRIST
        HIT_SHOULDER = L_SHOULDER

    frames, ts, toss_y  = extract_series(data, TOSS_WRIST)
    _,      _,  swing_y = extract_series(data, HIT_WRIST)

    toss_y_smooth  = smooth(toss_y)
    swing_y_smooth = smooth(swing_y)
    toss_vel       = vel(toss_y_smooth)
    swing_vel      = vel(swing_y_smooth)
    n_frames = len(frames)

    def stamp(idx: int) -> str:
        return ms_to_ts(ts[idx], fps)

    # ── 1. 토스 피크 감지 ─────────────────────────────────────
    # 서브 토스 특징: 토스 손목이 최고점이면서 스윙 손목보다 현저히 높음
    # → 모든 토스 손목 피크 후보 중 diff(토스 - 스윙)가 가장 음수인 것 = 서브 토스
    # (감지 gap 이후 양팔이 함께 올라가는 동작은 diff ≈ 0으로 제외됨)
    toss_candidates, _ = find_peaks(-toss_y_smooth, prominence=0.02)
    if len(toss_candidates):
        diff_at_candidates = toss_y_smooth[toss_candidates] - swing_y_smooth[toss_candidates]
        toss_peak = int(toss_candidates[int(np.argmin(diff_at_candidates))])
    else:
        toss_peak = int(np.argmin(toss_y_smooth))

    # ── 2. 임팩트 감지 (토스 이후 스윙 손목 첫 번째 최고점) ─────────
    # 스윙 손목이 토스 이후 가장 높이 올라가는 첫 번째 피크 = 임팩트
    # - 창을 60으로 넓혀 실제 임팩트가 범위 밖으로 나가는 문제 해결
    # - smooth signal + find_peaks(첫 번째 피크)로 팔로우스루 오감지 방지
    HIT_AFTER_TOSS_MIN = 5
    HIT_AFTER_TOSS_MAX = 60
    impact_s = min(toss_peak + HIT_AFTER_TOSS_MIN, n_frames - 1)
    impact_e = min(toss_peak + HIT_AFTER_TOSS_MAX, n_frames)
    swing_smooth_sub = swing_y_smooth[impact_s:impact_e]
    impact_candidates, _ = find_peaks(-swing_smooth_sub, prominence=0.02)
    if len(impact_candidates):
        impact = impact_s + int(impact_candidates[0])  # 첫 번째 유의미한 피크 = 임팩트
    else:
        impact = impact_s + int(np.argmin(swing_smooth_sub))
    # 손목 최고점(impact) 직후 공 접촉까지 2프레임 연장
    backswing_end = min(impact + 2, n_frames - 1)
    
    # ── 3. 토스 시작 = 팔이 올라가기 시작하는 시점 ───
    # toss_peak에서 역방향으로 toss_vel > 0 (내려가는) 구간 마지막 프레임 이후
    search_start = max(0, toss_peak - 90)
    seg_before  = toss_vel[search_start:toss_peak]
    down_before = np.where(seg_before > 0.003)[0]
    toss_start  = (
        search_start + int(down_before[-1]) + 1
        if len(down_before) else search_start
    )
    toss_end = toss_peak

    # ── 4. 백스윙 시작 = 토스 종료와 동일 (트로피 자세 진입 시점)
    backswing_start = toss_end

    # ── 5. 피니쉬 시작 = 백스윙 종료 시점 ──────────────
    FINISH_DROP    = 0.04
    impact_y_smooth = swing_y_smooth[impact]
    finish_start   = backswing_end

    # ── 6. 피니쉬 종료 ───────────────────────────────
    # 충분히 내려온 상태에서 손목 속도가 거의 0이 되는 시점 (팔로우스루 완료)
    # 최대 탐색 범위: 슬로우 영상 기준 90초 이내 (원본 ~1.5s for 60x slow)
    FINISH_STOP_VEL   = 0.005
    FINISH_MAX_SLOW_MS = 90_000  # 슬로우 영상 90s 캡
    finish_start_ms   = float(ts[finish_start])
    in_window         = ts[finish_start:] <= finish_start_ms + FINISH_MAX_SLOW_MS
    finish_search_e   = max(finish_start + int(np.sum(in_window)), finish_start + 1)
    seg_vel     = swing_vel[finish_start:finish_search_e]
    seg_y       = swing_y_smooth[finish_start:finish_search_e]
    fallen      = seg_y > impact_y_smooth + FINISH_DROP
    slow        = np.abs(seg_vel) < FINISH_STOP_VEL
    done        = np.where(fallen & slow)[0]
    finish_end  = (
        finish_start + int(done[0]) if len(done)
        else finish_search_e - 1
    )

    return {
        "toss_start":      (toss_start,     stamp(toss_start)),
        "toss_end":        (toss_end,        stamp(toss_end)),
        "backswing_start": (backswing_start, stamp(backswing_start)),
        "backswing_end":   (backswing_end,   stamp(backswing_end)),
        "finish_start":    (finish_start,    stamp(finish_start)),
        "finish_end":      (finish_end,      stamp(finish_end)),
    }, frames, ts, toss_y_smooth, swing_y_smooth


# ── 출력 ────────────────────────────────────────────
def print_result(phases: dict, frames: np.ndarray) -> None:
    p = phases
    print()
    print("━" * 54)
    print(f"  {'구간':<14}  {'시작':>13}  {'종료':>13}")
    print("━" * 54)
    print(
        f"  {'[VIDEO] 토스':<14}"
        f"  {p['toss_start'][1]:>13}"
        f"  {p['toss_end'][1]:>13}"
    )
    print(
        f"  {'[VIDEO] 백스윙':<14}"
        f"  {p['backswing_start'][1]:>13}"
        f"  {p['backswing_end'][1]:>13}"
    )
    print(
        f"  {'[VIDEO] 피니쉬':<14}"
        f"  {p['finish_start'][1]:>13}"
        f"  {p['finish_end'][1]:>13}"
    )
    print("━" * 54)
    print()


# ── 디버그 그래프 ─────────────────────────────────
def plot_debug(
    phases: dict,
    frames: np.ndarray,
    ts: np.ndarray,
    toss_y_smooth: np.ndarray,
    swing_y_smooth: np.ndarray,
    fps: float,
) -> None:
    try:
        import matplotlib
        import matplotlib.pyplot as plt
        matplotlib.rcParams["font.family"] = "Malgun Gothic"
        matplotlib.use("Agg")
    except ImportError:
        print("[SKIP] matplotlib 없음")
        return

    t = ts / 1000.0

    fig, ax = plt.subplots(figsize=(13, 4))
    ax.plot(t, toss_y_smooth,  color="steelblue",  label="토스 손목 (smooth)")
    ax.plot(t, swing_y_smooth, color="darkorange", label="스윙 손목 (smooth)")

    markers = [
        ("toss_start",      "토스 시작",   "green",      "--"),
        ("toss_end",        "토스 종료",   "steelblue",  "--"),
        ("backswing_start", "백스윙 시작", "purple",     "--"),
        ("backswing_end",   "백스윙 종료", "darkorange", "--"),
        ("finish_start",    "피니쉬 시작", "brown",      "--"),
        ("finish_end",      "피니쉬 종료", "gray",       "--"),
    ]
    for key, label, color, ls in markers:
        idx = phases[key][0]
        ax.axvline(x=t[idx], color=color, linestyle=ls, alpha=0.85, linewidth=1.4)
        ax.text(t[idx] + 0.01, 0.08, label, rotation=90,
                color=color, fontsize=7.5, va="bottom")

    ax.invert_yaxis()
    ax.set_xlabel("시간 (초)")
    ax.set_ylabel("Y 좌표 (0=위)")
    ax.set_title("서브 단계 감지 — 손목 궤적")
    ax.legend(loc="lower right", fontsize=8)
    plt.tight_layout()
    out = "serve_phases_debug.png"
    plt.savefig(out, dpi=150)
    print(f"[INFO] 디버그 그래프 저장: {out}")


# ── JSON 저장 ─────────────────────────────────────────
def save_json(phases: dict, ts: np.ndarray, out_path: str) -> None:
    result = {}
    for phase_key, (idx, timestamp) in phases.items():
        result[phase_key] = {
            "timestamp":    timestamp,
            "timestamp_ms": float(ts[idx]),
        }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"[INFO] 타임스탬프 저장: {out_path}")