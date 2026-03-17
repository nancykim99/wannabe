# 아바타 애니메이션 끊김 해결 — 실행 계획서

`animation_smoothing_plan.md`의 이론적 분석을 기반으로, 실제 프로젝트 코드(`wannabe`)를 분석한 뒤 작성한 **구체적인 코드 수정 실행 계획**입니다.

---

## 📂 현재 데이터 흐름 분석 결과

코드를 분석한 결과, 아바타 렌더링까지의 데이터 흐름은 아래와 같습니다.

```
[VideoAreaSection.tsx]  →  [id].tsx  →  [AvatarOverlay.tsx]  →  [NeonSkeletonSkia.tsx]
 expo-video player         useState       useEffect + LERP        useMemo + Canvas
 timeUpdateEvent(100ms)    setCurrentTime  setCurrentLandmarks     Skia Path 그리기
```

### 병목 지점 3가지

| #   | 위치                       | 현재 상태                                                         | 문제점                                                                                                                        |
| --- | -------------------------- | ----------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| 1   | `VideoAreaSection.tsx` L85 | `timeUpdateEventInterval = 0.1` (100ms, **초당 10회**)            | 비디오 이벤트가 100ms마다만 발화되므로, 아무리 빨리 그려도 **초당 10프레임이 상한선**                                         |
| 2   | `[id].tsx` L104            | `setCurrentTime(time)` (React `useState`)                         | 비디오 시간이 바뀔 때마다 **전체 페이지 컴포넌트가 리렌더** (VideoAreaSection + AvatarOverlay + OverlayHeader 전부 다시 그림) |
| 3   | `AvatarOverlay.tsx` L21~65 | `useEffect([currentTime])` 내부에서 LERP 후 `setCurrentLandmarks` | LERP는 **이미 구현되어 있지만**, 비디오 이벤트(100ms)가 들어올 때만 실행됨. 즉, 이벤트 사이 90ms 동안은 화면이 멈춰 있음      |

> **핵심 원인 요약**: 현재 LERP 코드는 "키프레임 A와 키프레임 B 사이를 부드럽게 보간"하는 것이 아니라, "비디오 이벤트가 들어올 때 한 번만 보간값을 계산하고 정지"하는 구조입니다. 독립적인 애니메이션 루프가 없어서 이벤트 사이 시간 동안 화면이 정지합니다.

---

## 🛠 실행 계획 (3단계)

### ~~1단계: 비디오 타이머 주기 축소~~ ❌ (테스트 결과: 역효과)

**수정 파일**: `src/components/analysis/VideoAreaSection.tsx`

**변경 내용**: `timeUpdateEventInterval`을 `0.1`(100ms) → `1/30`(약 33ms)으로 변경

```diff
// VideoAreaSection.tsx L85
- videoPlayer.timeUpdateEventInterval = 0.1;
+ videoPlayer.timeUpdateEventInterval = 1 / 30;  // ~33ms, 30fps 동기화
```

#### 🚨 실제 적용 결과: 오히려 더 끊김!

위 변경을 실제로 적용한 결과, 이론적인 예상(10fps→30fps 향상)과 달리 **체감적으로 더 끊기는 현상**이 발생했습니다. 원인과 분석은 아래와 같습니다.

**역효과 발생 원인:**

현재 데이터 파이프라인은 비디오 타이머 이벤트가 발생할 때마다 아래의 **연쇄 React 리렌더링 체인**이 작동합니다.

```
타이머 이벤트(33ms마다)
  → VideoAreaSection: onTimeUpdate 콜백 호출
    → [id].tsx: setCurrentTime(time) ← useState가 전체 페이지 리렌더 유발!
      → AvatarOverlay: props.currentTime 변경 → useEffect 재실행 → setCurrentLandmarks
        → NeonSkeletonSkia: useMemo 재계산 (모든 Path, Oval, Circle 재생성 + Z 정렬)
```

타이머 주기를 100ms → 33ms로 줄이면 위 체인이 **초당 10회 → 30회**, 즉 **3배 더 자주** 실행됩니다.

모바일 JS 스레드는 이 무거운 작업(33개 랜드마크 좌표 변환 + Skia Path 18개 생성 + Z-index 정렬 + React 가상DOM Diff)을 33ms 안에 완료할 수 없어서, **프레임이 밀리면서 오히려 더 버벅이는 정반대의 결과**가 나타난 것입니다.

> 비유하자면: 요리사(JS 스레드)가 음식 하나 만드는 데 80ms 걸리는데, 주문을 33ms마다 넣으면 주문이 쌓여서 모든 음식이 늦게 나오는 것과 같습니다.

**결론**: **1단계는 적용하지 않습니다.** `timeUpdateEventInterval`은 `0.1`(100ms)로 유지하고, 2단계(`requestAnimationFrame` 독립 루프)로 바로 진행해야 합니다. 2단계는 비디오 이벤트 빈도를 늘리는 대신, **이벤트와 무관하게 자체적으로 60fps 루프를 돌리면서 기존에 받은 시간값을 기반으로 LERP 보간**하므로 JS 스레드 과부하 없이 부드러운 애니메이션이 가능합니다.

---

### 2단계: `requestAnimationFrame` 기반 독립 렌더 루프 도입 (핵심) ← ✅ 적용 완료 (2026-03-13)

**수정 파일**: `src/components/analysis/AvatarOverlay.tsx`

현재 `useEffect([currentTime])`은 비디오 이벤트가 들어올 때만 실행됩니다. 이를 **매 프레임(~60fps) 자체적으로 시간을 계산하여 랜드마크를 보간하는 독립 루프**로 교체합니다.

**변경 개요**:

1. `currentTime`을 `useRef`에 저장하여 리렌더 없이 최신 비디오 시간을 추적
2. `requestAnimationFrame` 루프를 생성하여 매 프레임마다 직접 경과 시간을 계산
3. 루프 내부에서 LERP 보간 결과를 `setCurrentLandmarks`로 반영 (단, `setState`를 16ms 이하로 호출하면 배칭 처리됨)

```tsx
// AvatarOverlay.tsx — 변경 후 핵심 구조 (의사 코드)

export default function AvatarOverlay({ isPlaying, currentTime = 0 }: OverlayProps) {
  const [currentLandmarks, setCurrentLandmarks] = useState<Landmark[]>([]);
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });

  // 비디오 시간을 ref로 저장 (리렌더 없이 최신값 추적)
  const videoTimeRef = useRef(currentTime);
  useEffect(() => {
    videoTimeRef.current = currentTime;
  }, [currentTime]);

  // 독립 애니메이션 루프 (requestAnimationFrame)
  useEffect(() => {
    // 모션 데이터 파싱 (기존 로직 유지)
    const motionArray = Array.isArray(MOTION_DATA)
      ? MOTION_DATA
      : MOTION_DATA?.pose_2d?.frames || MOTION_DATA?.data || MOTION_DATA?.default || [];
    if (!motionArray || motionArray.length === 0) return;

    const totalTime = motionArray[motionArray.length - 1].time_sec;
    let rafId: number;

    const tick = () => {
      if (!isPlaying) {
        rafId = requestAnimationFrame(tick);
        return;
      }

      const elapsed = videoTimeRef.current % totalTime;

      // 현재 시간에 맞는 프레임 탐색 (기존 while 루프)
      let idx = 0;
      while (idx < motionArray.length - 1 && motionArray[idx + 1].time_sec <= elapsed) {
        idx++;
      }

      // 키프레임 간 LERP 보간 (기존 로직 유지)
      if (idx < motionArray.length - 1) {
        const curr = motionArray[idx];
        const next = motionArray[idx + 1];
        const t = (elapsed - curr.time_sec) / (next.time_sec - curr.time_sec);
        const lerped = curr.landmarks.map((lm: Landmark, i: number) => {
          const nl = next.landmarks[i];
          if (!nl) return lm;
          return {
            x: lm.x + (nl.x - lm.x) * t,
            y: lm.y + (nl.y - lm.y) * t,
            z: lm.z + (nl.z - lm.z) * t,
          };
        });
        setCurrentLandmarks(lerped);
      } else {
        setCurrentLandmarks(motionArray[idx].landmarks);
      }

      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [isPlaying]); // currentTime 의존성 제거!

  // ... 이하 onLayout, return JSX는 기존과 동일
}
```

**핵심 변화점**:

- `useEffect`의 의존성에서 `currentTime` 제거 → 비디오 이벤트와 무관하게 루프가 독립 실행
- `videoTimeRef.current`를 매 프레임 참조하여 최신 비디오 시간을 비동기적으로 반영
- 비디오 이벤트가 100ms마다 들어와도, `requestAnimationFrame`이 16ms마다 LERP를 계산하므로 **시각적으로 60fps 유지**
- 1단계와 달리 비디오 이벤트 빈도를 늘리지 않으므로 **JS 스레드 과부하가 발생하지 않음**

---

### 3단계: [id].tsx 리렌더 최적화 (성능 개선)

**수정 파일**: `src/app/analysis/[id].tsx`

현재 `onTimeUpdate` 콜백이 `setCurrentTime`(useState)을 호출하면 전체 페이지 컴포넌트가 리렌더됩니다. 이를 `useRef`로 교체하여 리렌더를 방지합니다.

```diff
// [id].tsx
- const [currentTime, setCurrentTime] = useState(0);
+ const currentTimeRef = useRef(0);
+ const [currentTime, setCurrentTime] = useState(0);

  // onTimeUpdate 콜백을 ref 업데이트로 변경
- onTimeUpdate={(time) => { setCurrentTime(time); }}
+ onTimeUpdate={(time) => {
+   currentTimeRef.current = time;
+   setCurrentTime(time);  // 타임라인 UI 갱신용 (필요 시 throttle 적용)
+ }}
```

> 다만 이 단계는 2단계에서 `AvatarOverlay`가 `currentTime` props 변경에 의존하지 않게 되므로, `AvatarOverlay`에 `currentTimeRef`를 직접 전달하는 방식으로 변경하면 **페이지 리렌더를 완전히 제거**할 수 있습니다. 이 부분은 2단계와 함께 설계하면 됩니다.

---

## ⚠️ 주의사항

1. **배터리 소모**: `requestAnimationFrame`은 앱이 포그라운드에 있는 동안 계속 돌아가므로, `isPlaying === false`일 때는 LERP 계산을 스킵하도록 해야 합니다 (위 코드에 이미 반영됨).
2. **React 배칭**: React 18부터 `setState`가 자동 배칭되므로, 16ms마다 `setCurrentLandmarks`를 호출해도 실제 리렌더는 프레임당 1회로 최적화됩니다.
3. **1단계는 역효과**: 비디오 타이머 주기를 줄이면 React 리렌더 체인이 더 자주 돌면서 JS 스레드가 과부하되어 오히려 끊김이 악화됩니다. **반드시 2단계(독립 루프)부터 적용해야** 합니다.

---

## ✅ 적용 우선순위 요약

| 순서         | 작업                                  | 수정 파일                  | 난이도                 | 적용 상태                     |
| ------------ | ------------------------------------- | -------------------------- | ---------------------- | ----------------------------- |
| ~~1~~        | ~~비디오 타이머 주기 축소~~           | ~~`VideoAreaSection.tsx`~~ | ~~⭐~~                 | ❌ 적용 안함 (역효과)         |
| **1 (신규)** | **`requestAnimationFrame` 독립 루프** | **`AvatarOverlay.tsx`**    | ⭐⭐⭐ (전면 리팩토링) | ✅ **적용 완료 (2026-03-13)** |
| 2            | `[id].tsx` 리렌더 최적화              | `[id].tsx`                 | ⭐⭐ (ref 교체)        | ⏳ 대기 중                    |
