# 레퍼런스 스켈레톤 출력 계획 (유저 엉덩이 기준 정렬)

## 목표

유저 스켈레톤의 엉덩이(골반) 위치를 기준점으로 삼아, 레퍼런스(프로 선수) 스켈레톤을 **동일한 위치에 겹쳐** 출력한다. 이를 통해 사용자가 프로와 자신의 자세 차이를 직관적으로 비교할 수 있다.

---

## 현재 데이터 구조

### 사용 가능한 데이터

- **유저 프레임** (`motionFrames: MotionFrame[]`): `pose_2d_user`에서 추출
- **레퍼런스 프레임** (`referenceFrames: MotionFrame[]`): `pose_2d_reference`에서 추출
- 각 프레임은 `time_sec`과 33개 `landmarks` (x, y, z 정규화 좌표 0.0~1.0) 보유

### 기준점 (엉덩이/골반)

- MediaPipe 인덱스 **23**: 왼쪽 엉덩이
- MediaPipe 인덱스 **24**: 오른쪽 엉덩이
- **골반 중심**: `((landmarks[23].x + landmarks[24].x) / 2, (landmarks[23].y + landmarks[24].y) / 2)`

---

## 구현 계획

### Step 1: 레퍼런스 프레임 매칭

현재 시간(`currentTimeSec`)에 가장 가까운 레퍼런스 프레임을 찾는다.

```typescript
// 현재 SkeletonOverlay에서 이미 refFrame prop으로 전달받고 있음
// AnalysisVideoSection.tsx에서 closest 레퍼런스 프레임을 계산하여 넘겨주는 로직 이미 존재
```

### Step 2: 유저 골반 중심 좌표 계산

```typescript
const userHipL = currentFrame.landmarks[23];
const userHipR = currentFrame.landmarks[24];
const userHipCenter = {
  x: (userHipL.x + userHipR.x) / 2,
  y: (userHipL.y + userHipR.y) / 2,
};
```

### Step 3: 레퍼런스 골반 중심 좌표 계산

```typescript
const refHipL = refFrame.landmarks[23];
const refHipR = refFrame.landmarks[24];
const refHipCenter = {
  x: (refHipL.x + refHipR.x) / 2,
  y: (refHipL.y + refHipR.y) / 2,
};
```

### Step 4: 오프셋(이동량) 계산

레퍼런스 골반을 유저 골반 위치로 이동시키기 위한 차이값을 구한다.

```typescript
const offsetX = userHipCenter.x - refHipCenter.x;
const offsetY = userHipCenter.y - refHipCenter.y;
```

### Step 5: 레퍼런스 랜드마크에 오프셋 적용 후 렌더링

레퍼런스의 모든 관절 좌표에 오프셋을 더해 화면 좌표로 변환한다.

```typescript
// 레퍼런스 좌표 변환 함수
const refX = (x: number) => zoomX(x + offsetX);
const refY = (y: number) => zoomY(y + offsetY);
```

### Step 6: Skia Canvas에 레퍼런스 뼈대 추가 렌더링

유저 스켈레톤과 동일한 `POSE_CONNECTIONS`를 사용하되, **다른 색상**(예: 빨간색 계열)으로 구분한다.

```tsx
{
  /* 레퍼런스 뼈대 (빨간색) */
}
{
  POSE_CONNECTIONS.map(([startIdx, endIdx], idx) => {
    const start = refFrame.landmarks[startIdx];
    const end = refFrame.landmarks[endIdx];
    if (!start || !end) return null;
    return (
      <Line
        key={`ref-bone-${idx}`}
        p1={vec(refX(start.x), refY(start.y))}
        p2={vec(refX(end.x), refY(end.y))}
        color="rgba(255, 80, 80, 0.7)"
        strokeWidth={2}
      />
    );
  });
}
```

---

## 수정 대상 파일

### `SkeletonOverlay.tsx`

1. `refFrame`이 존재할 때 오프셋 계산 로직 추가 (`useMemo`)
2. Canvas 내부에 레퍼런스 뼈대 `Line` 렌더링 블록 추가
3. (선택) 레퍼런스 관절 `Circle`도 추가 (일시정지 시에만)

### `AnalysisVideoSection.tsx`

- 변경 불필요 (이미 `refFrame`을 계산하여 `SkeletonOverlay`에 전달 중)

---

## 성능 고려사항

- 재생 중(`isPlaying`)에는 **레퍼런스 뼈대(Line)만** 렌더링 (관절 Circle 생략)
- 일시정지 시에는 레퍼런스 관절 Circle + 교정 화살표까지 전체 렌더
- 오프셋 계산은 단순 덧셈 2회이므로 성능 영향 무시 가능

---

## 시각적 구분

| 요소      | 유저 스켈레톤                   | 레퍼런스 스켈레톤               |
| --------- | ------------------------------- | ------------------------------- |
| 뼈대 색상 | `rgba(0, 255, 200, 0.8)` (시안) | `rgba(255, 80, 80, 0.7)` (빨간) |
| 관절 색상 | `rgba(0, 255, 200, 1)` (시안)   | `rgba(255, 80, 80, 0.9)` (빨간) |
| 선 두께   | 3px                             | 2px                             |
| 관절 크기 | r=4                             | r=3                             |
