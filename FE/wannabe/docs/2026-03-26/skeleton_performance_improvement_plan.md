# 스켈레톤 렌더링 성능 개선 계획

## 현재 문제점

영상 재생 중 스켈레톤 오버레이가 부드럽게 출력되지 않고 끊겨 보이는 현상(Jank)이 발생합니다.

## 원인 분석

### 원인 1: React State 기반 리렌더링

```
timeUpdate 이벤트 (0.1초 간격)
   → setCurrentTime() (State 갱신)
   → useMemo: syncedTimelineTime 재계산
   → SkeletonOverlay 전체 리렌더링
   → JS 스레드 → 브리지 → 네이티브 UI 스레드 왕복
```

영상 플레이어는 네이티브 스레드에서 60fps로 부드럽게 재생되지만, 스켈레톤은 JS 스레드의 State 변경 → 리렌더 사이클을 타야 하므로 근본적으로 느립니다.

### 원인 2: 매 프레임 무거운 계산 반복

- 33개 관절 좌표 변환 + 27개 뼈대 Line 렌더 + Circle 렌더
- `corrections` useMemo: `atan2`, `cos`, `sin` 등 삼각함수와 Skia `Path.Make()` 호출을 매 프레임 반복
- 교정 화살표 머리(arrowhead) Path 생성까지 포함하면 프레임당 수십 개의 객체 생성

---

## 개선 계획

### Phase 1: 즉시 적용 가능 (난이도 낮음)

#### 1-1. 교정 화살표(corrections) 계산 제거

- **파일**: `SkeletonOverlay.tsx`
- **내용**: `corrections` useMemo와 관련 렌더링 코드를 주석 처리 또는 삭제
- **효과**: 삼각함수 + Path 생성 비용 제거 → 프레임당 연산량 약 50% 감소
- **부작용**: 교정 화살표가 보이지 않음 (일시정지 시에만 보이도록 별도 처리 가능)

#### 1-2. timeUpdateEventInterval 값 조정

- **파일**: `AnalysisVideoSection.tsx`
- **내용**: `videoPlayer.timeUpdateEventInterval = 0.1` → `0.2` 또는 `0.25`로 변경
- **효과**: 리렌더 횟수가 초당 10회 → 4~5회로 감소
- **부작용**: 스켈레톤 갱신이 약간 느려질 수 있으나, 0.6배속 기본 재생에서는 체감 차이 미미

#### 1-3. 관절 포인트 렌더링 최소화

- **파일**: `SkeletonOverlay.tsx`
- **내용**: `idx <= 10` 필터를 더 공격적으로 적용 (예: 손끝, 발끝 등 세밀한 관절 스킵)
- **효과**: Circle 렌더링 개수 감소

---

### Phase 2: 구조 개선 (난이도 중)

#### 2-1. 재생 중 / 일시정지 모드 분리

- **내용**:
  - **재생 중**: 뼈대(Line)만 렌더링 (교정 화살표, 관절 Circle 생략)
  - **일시정지**: 전체 스켈레톤 + 교정 화살표 + 각도 텍스트 모두 렌더링
- **효과**: 재생 중 렌더링 부하 대폭 감소, 일시정지 시에는 기존과 동일한 정보 제공

#### 2-2. 프레임 데이터 사전 인덱싱

- **내용**: 컴포넌트 마운트 시 `frames` 배열을 `time_sec` 기준 Map/인덱스로 미리 변환
- **효과**: 매 프레임마다 배열 전체를 순회(`for` loop으로 closest 찾기)하는 O(n) 비용 제거

---

### Phase 3: 근본 해결 (난이도 높음)

#### 3-1. Reanimated SharedValue 기반 애니메이션으로 전환

- **내용**: `currentTime`을 React State 대신 `useSharedValue`로 관리하고, Skia의 `useDerivedValue`를 사용하여 JS 스레드를 우회
- **효과**: JS 브리지를 거치지 않으므로 네이티브에 가까운 부드러운 렌더링 가능
- **주의**: 기존 `useMemo` 로직을 Reanimated/Skia worklet으로 재작성해야 하므로 공수가 큼

---

## 추천 적용 순서

1. **Phase 1 전체 적용** → 체감 성능 즉시 개선 (작업 시간: 약 10분)
2. **Phase 2-1 적용** → 재생/일시정지 모드 분리로 UX 최적화 (작업 시간: 약 30분)
3. Phase 3은 위 단계로 충분하지 않을 때만 검토
