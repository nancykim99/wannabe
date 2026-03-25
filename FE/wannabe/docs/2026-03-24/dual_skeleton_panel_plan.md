# 듀얼 스켈레톤 미니 패널 구현 계획

배속 버튼과 SimilarityPanel 사이 우측 상단 영역에, **User vs Reference 스켈레톤을 나란히 실시간 비교**할 수 있는 소형 패널을 추가하는 계획입니다.

---

## 1. 패널 레이아웃

```
┌─────────────────────────┐
│   User    │  Reference  │
│  ┌─────┐  │  ┌─────┐    │
│  │  🟢 │  │  │  🔵 │    │
│  │ 스켈 │  │  │ 스켈 │    │
│  │ 레톤 │  │  │ 레톤 │    │
│  └─────┘  │  └─────┘    │
└─────────────────────────┘
```

- **크기**: `160×120` 고정, 가로 양분 (80×120 각각)
- **위치**: `position: 'absolute', top: 60, right: 8` (배속 버튼 아래, 점수 패널 위)
- **배경**: `rgba(15, 23, 42, 0.92)`, `borderRadius: 12`
- **라벨**: 상단에 "나" / "프로" 텍스트 (8pt, 흰색)

---

## 2. 방향 보정 (Mirror) 로직

Reference 영상과 User 영상의 촬영 방향이 다를 수 있으므로, **User 기준으로 Reference를 반전** 처리합니다.

### 판별 기준

```
User 방향:  왼어깨(11).x vs 오른어깨(12).x
Ref 방향:   왼어깨(11).x vs 오른어깨(12).x
```

### 반전 공식

```ts
function shouldMirror(userFrames: MotionFrame[], refFrames: MotionFrame[]): boolean {
  const uL = userFrames[0].landmarks[11].x;
  const uR = userFrames[0].landmarks[12].x;
  const rL = refFrames[0].landmarks[11].x;
  const rR = refFrames[0].landmarks[12].x;

  const userFacingRight = uL < uR;
  const refFacingRight = rL < rR;

  return userFacingRight !== refFacingRight;
}

// 반전이 필요하면 모든 ref 랜드마크에 적용:
landmark.x = 1 - landmark.x;
```

- 앱 로딩 시 **1회만 판별** → boolean 캐싱
- 반전된 좌표를 별도 배열로 프리프로세싱 (원본 훼손 방지)

---

## 3. 미니 Skia 캔버스 구조

각 스켈레톤은 독립된 `<Canvas>` 위에 그려집니다.

```tsx
<View style={styles.dualPanel}>
  {/* User 스켈레톤 */}
  <View style={styles.halfBox}>
    <Text style={styles.label}>나</Text>
    <Canvas style={styles.miniCanvas}>
      {/* userFrame의 landmarks로 Line/Circle 렌더링 */}
      {/* 색상: 민트 rgba(0, 255, 200, 0.9) */}
    </Canvas>
  </View>

  {/* 구분선 */}
  <View style={styles.divider} />

  {/* Reference 스켈레톤 */}
  <View style={styles.halfBox}>
    <Text style={styles.label}>프로</Text>
    <Canvas style={styles.miniCanvas}>
      {/* refFrame의 landmarks로 Line/Circle 렌더링 */}
      {/* 색상: 파랑 rgba(100, 149, 237, 0.9) */}
    </Canvas>
  </View>
</View>
```

### 좌표 매핑 (정규화 → 미니 캔버스)

JSON 좌표는 `0~1` 정규화이므로, 미니 캔버스(80×100) 크기에 곱하면 됩니다.

- `cx = landmark.x * canvasWidth`
- `cy = landmark.y * canvasHeight`
- 몸통 중심(`hip 중점`)을 캔버스 중앙에 오도록 오프셋 보정하면 더 보기 좋음

---

## 4. 데이터 흐름

```
useAnalysisDetail
  → motionFrames (user)
  → referenceFrames (ref)
       ↓
AnalysisDetailPage
  → shouldMirror 판별 (1회)
  → mirroredRefFrames 생성 (필요 시)
       ↓
AnalysisVideoSection
  → DualSkeletonPanel (새 컴포넌트)
     props: userFrames, refFrames, currentTimeSec
```

---

## 5. 구현 파일 목록

| 파일                                | 작업                                       |
| ----------------------------------- | ------------------------------------------ |
| `lib/mirrorFrames.ts` [NEW]         | `shouldMirror()`, `mirrorLandmarks()` 유틸 |
| `ui/DualSkeletonPanel.tsx` [NEW]    | 미니 듀얼 스켈레톤 패널 컴포넌트           |
| `AnalysisDetailPage.tsx` [MODIFY]   | mirror 판별 + mirroredRef 전달             |
| `AnalysisVideoSection.tsx` [MODIFY] | DualSkeletonPanel 배치                     |

---

## 6. 성능 고려

- 미니 캔버스는 **얼굴(0~10) 제외**, 몸통+팔+다리만 렌더링 (선 18개, 점 12개 × 2)
- 프레임 탐색은 기존 `findClosestFrame` 로직 재사용
- Mirror 프리프로세싱은 앱 로딩 시 1회 수행 (`useMemo`)
