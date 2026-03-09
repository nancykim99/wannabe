# 추후 수정 코드 : 서브 동작별 패턴화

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

    frames, ts, tw_y = extract_series(data, TOSS_WRIST)
    _,      _,  hw_y = extract_series(data, HIT_WRIST)

    tw_s = smooth(tw_y)
    hw_s = smooth(hw_y)
    tw_v = vel(tw_s)
    hw_v = vel(hw_s)
    n = len(frames)

    def stamp(idx: int) -> str:
        return ms_to_ts(ts[idx], fps)

    # ── 1. 임팩트 먼저 감지 ───────────────────────────
    # 스무딩 데이터로 후보 피크 탐색 → raw 데이터로 ±8프레임 내 실제 최솟값 정밀 보정
    # (Gaussian 스무딩은 피크를 뒤로 밀 수 있어 raw로 보정 필요)
    minima, _ = find_peaks(-hw_s, prominence=0.03, distance=10)
    candidate = (
        int(minima[np.argmin(hw_s[minima])]) if len(minima)
        else int(np.argmin(hw_s))
    )
    refine_start = max(0, candidate - 8)
    refine_end   = min(n, candidate + 8)
    impact = refine_start + int(np.argmin(hw_y[refine_start:refine_end]))
    backswing_end = impact

    # ── 2. 토스 종료 = 공 릴리즈 (손목 최고점) ────────
    # 임팩트 이전 최대 90프레임(3초) 내에서 토스 손목 피크를 모두 찾고
    # 임팩트에 가장 가까운 마지막 피크 = 진짜 토스 (가짜 토스는 더 앞에 위치)
    # → 임팩트 직전 15프레임은 제외 (손목이 임팩트 근처에서도 높아지는 케이스 방지)
    TOSS_IMPACT_GAP = 15
    search_start = max(0, impact - 90)
    toss_search_end = max(search_start + 1, impact - TOSS_IMPACT_GAP)
    seg = tw_s[search_start:toss_search_end]
    toss_peaks, _ = find_peaks(-seg, prominence=0.02)
    if len(toss_peaks):
        toss_peak = search_start + int(toss_peaks[-1])  # 임팩트에 가장 가까운 피크
    else:
        toss_peak = search_start + int(np.argmin(seg))  # fallback: 전역 최솟값
    
    # ── 3. 토스 시작 = 팔이 올라가기 시작하는 시점 ───
    # toss_peak에서 역방향으로 tw_v > 0 (내려가는) 구간 마지막 프레임 이후
    seg_before  = tw_v[search_start:toss_peak]
    down_before = np.where(seg_before > 0.003)[0]
    toss_start  = (
        search_start + int(down_before[-1]) + 1
        if len(down_before) else search_start
    )
    toss_end = toss_peak

    # ── 4. 백스윙 시작 = 토스 종료와 동일 (트로피 자세 진입 시점)
    backswing_start = toss_end

    # ── 5. 피니쉬 시작 ───────────────────────────────
    # 임팩트 이후 손목이 피크에서 충분히 내려온 시점 (y > 임팩트 y + threshold)
    # → 백스윙 마지막 장면과 피니쉬 첫 장면이 같아 보이는 문제 방지
    FINISH_DROP = 0.04
    impact_y    = hw_s[impact]
    drop_cands  = np.where(hw_s[impact:] > impact_y + FINISH_DROP)[0]
    finish_start = (
        impact + int(drop_cands[0]) if len(drop_cands)
        else min(impact + 5, n - 1)
    )

    # ── 6. 피니쉬 종료 ───────────────────────────────
    # 충분히 내려온 상태에서 손목 속도가 거의 0이 되는 시점 (팔로우스루 완료)
    FINISH_STOP_VEL = 0.005
    seg_v = hw_v[finish_start:]
    seg_y = hw_s[finish_start:]
    fallen = seg_y > impact_y + FINISH_DROP
    slow   = np.abs(seg_v) < FINISH_STOP_VEL
    done   = np.where(fallen & slow)[0]
    finish_end = (
        finish_start + int(done[0]) if len(done)
        else n - 1
    )

    return {
        "toss_start":      (toss_start,     stamp(toss_start)),
        "toss_end":        (toss_end,        stamp(toss_end)),
        "backswing_start": (backswing_start, stamp(backswing_start)),
        "backswing_end":   (backswing_end,   stamp(backswing_end)),
        "finish_start":    (finish_start,    stamp(finish_start)),
        "finish_end":      (finish_end,      stamp(finish_end)),
    }, frames, ts, tw_s, hw_s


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
    tw_s: np.ndarray,
    hw_s: np.ndarray,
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
    ax.plot(t, tw_s, color="steelblue",  label="토스 손목 (smooth)")
    ax.plot(t, hw_s, color="darkorange", label="스윙 손목 (smooth)")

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


# ── 메인 ────────────────────────────────────────────
if __name__ == "__main__":
    # 사용법: python detect_serve_phases.py <json> <fps> <handed> <debug> <output_json>
    # 예시:   python detect_serve_phases.py pose_output.json 30 right 0 phases.json
    json_path   = sys.argv[1] if len(sys.argv) > 1 else "pose_output.json"
    fps         = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
    handed      = sys.argv[3] if len(sys.argv) > 3 else "right"
    debug       = (sys.argv[4] != "0") if len(sys.argv) > 4 else True
    output_json = sys.argv[5] if len(sys.argv) > 5 else "phases.json"

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    detected = sum(1 for d in data if d["detected"])
    total    = len(data)
    print(f"[INFO] {total}프레임 | 감지 {detected}프레임 | {fps}fps | {handed}손잡이")

    phases, frames, ts, tw_s, hw_s = detect_phases(data, fps, handed)
    print_result(phases, frames)
    save_json(phases, ts, output_json)

    if debug:
        plot_debug(phases, frames, ts, tw_s, hw_s, fps)