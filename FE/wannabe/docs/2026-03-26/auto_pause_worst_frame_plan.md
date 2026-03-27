# 페이즈별 최대 오차 프레임 자동 일시정지 계획

## 목표

각 페이즈(토스/백스윙/피니쉬)에서 **가장 오차가 심한 프레임**을 자동으로 찾아 해당 타임라인에서 **자동 일시정지**한다.
일시정지되면 기존 피드백 패널(관절 각도, 면적 오차, 화살표 등)이 자동으로 표시된다.

## 현재 코드 분석

### 이미 구현된 것

- **`usePhaseHighlights.ts`**: 각 페이즈별 최대 오차 관절과 **피크 프레임 시간(`peakTimeSec`)**을 이미 계산함
- **`AnalysisVideoSection.tsx`**: `phaseHighlights` 데이터를 이미 가지고 있음 (line 126), 자동 일시정지 코드가 주석 처리됨 (line 188-190)
- **`pausedPhasesRef`**: 이미 정의됨 — 한번 정지한 페이즈 반복 방지용 `Set<string>` (line 73)

### 핵심: 주석 해제 + 로직 추가만 하면 됨

## 구현 대상 파일

### [MODIFY] [AnalysisVideoSection.tsx](file:///c:/Users/SSAFY/Desktop/0324/S14P21A405/FE/wannabe/src/widgets/analysis-video/ui/AnalysisVideoSection.tsx)

#### 변경 내용

`useEventListener(player, 'timeUpdate', ...)` 콜백 내부에 자동 일시정지 로직 추가 (기존 주석 대체):

```tsx
// Auto-pause at worst frame per phase
const highlights = phaseHighlightsRef.current;
for (const h of highlights) {
  if (pausedPhasesRef.current.has(h.phase)) continue;
  // 현재 시간이 피크 시간 ±0.15초 범위 내이면 정지
  if (Math.abs(syncedTimelineTimeSec - h.peakTimeSec) < 0.15) {
    pausedPhasesRef.current.add(h.phase);
    player.pause();
    onTogglePlay(); // 상위 isPlaying 상태 동기화
    break;
  }
}
```

#### 주의 사항

1. **시간 비교**: `syncedTimelineTime`(타임라인 시간)과 `h.peakTimeSec`(JSON 시간)를 비교해야 함 — 둘 다 같은 좌표계
2. **한번만 정지**: `pausedPhasesRef.current`에 이미 추가된 페이즈는 건너뜀
3. **루프 시 초기화**: 비디오 루프백 시 `pausedPhasesRef.current.clear()` (이미 구현, line 183-185)
4. **`onTogglePlay` 호출 필요**: 상위 컴포넌트의 `isPlaying` 상태를 동기화해야 SkeletonOverlay 피드백 패널이 표시됨
5. **정밀도**: `timeUpdateEventInterval`이 0.2초이므로 허용 범위를 ±0.15초로 설정

## 데이터 흐름

```
angleDiffCache + phases
        │
        ▼
usePhaseHighlights()  ← 이미 구현됨
        │
        ▼
PhaseHighlight[] = [
  { phase: 'toss',     peakTimeSec: 0.42, score: 35 },
  { phase: 'backswing', peakTimeSec: 1.15, score: 28 },
  { phase: 'finish',   peakTimeSec: 2.03, score: 41 },
]
        │
        ▼
timeUpdate 콜백에서 현재 시간과 비교
        │
        ▼
매칭 시 player.pause() + onTogglePlay()
        │
        ▼
SkeletonOverlay 피드백 패널 자동 표시
```

## 구현 난이도

- **매우 낮음** — 주석 해제 + 5~10줄 추가
- 기존 `usePhaseHighlights` + `pausedPhasesRef` 인프라 활용
- 새 파일/컴포넌트 불필요

## 예상 동작

1. 영상 재생 시작
2. 토스 페이즈의 피크 오차 시간(예: 0.42초)에 도달 → **자동 일시정지**
3. 피드백 패널 + 빨간 면적 + 화살표 자동 표시
4. 사용자가 재생 버튼 누름 → 재개
5. 백스윙 피크(1.15초) → 자동 일시정지
6. ...반복, 루프 시 초기화
