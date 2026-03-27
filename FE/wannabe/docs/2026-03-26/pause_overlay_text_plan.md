# 일시정지 시 오버레이 텍스트 표시 계획

## 목표

일시정지 시 화면 **오른쪽**에 인스타그램 스토리처럼 **테두리 없이 흰색 텍스트 + 그림자**만으로 분석 정보를 표시한다.

## 표시 항목 (위→아래 순서)

1. **정지 시간** — `"0:02.340"` 형태의 타임스탬프
2. **오차가 가장 큰 범위** — bone-gap 면적이 가장 큰 영역 (예: `"왼팔"`)
3. **오차가 가장 큰 관절 + 각도 차이** — (예: `"왼팔꿈치 23°"`)
4. **피드백 메시지** — 각도 차이 기반 코멘트 (예: `"팔꿈치를 더 펴세요"`)

## 구현 대상 파일

### [MODIFY] [SkeletonOverlay.tsx](file:///c:/Users/SSAFY/Desktop/0324/S14P21A405/FE/wannabe/src/widgets/analysis-video/ui/SkeletonOverlay.tsx)

기존 Skia Canvas **바깥**에 React Native `<Text>` 컴포넌트로 오버레이 텍스트 추가.

> [!NOTE]
> Skia `SkText`는 한글 폰트 문제가 있으므로 RN `<Text>`를 Canvas 위에 `position: absolute`로 배치한다.

#### 추가 로직

1. **Props 확장**: `currentTimeSec`은 이미 있음 (정지 시간용)
2. **오차 가장 큰 범위 계산**: 기존 `gapPaths`에서 각 bone-gap quad의 면적을 계산, 신체 부위별(팔/다리/상체) 그룹핑 후 최대값 추출
3. **오차 가장 큰 관절 계산**: `JOINT_ANGLE_DEFS` + `calcAngleDeg`로 12개 관절 각도 비교 → 최대 diff 관절 추출 (기존 코드 재사용)
4. **피드백 생성**: 최대 diff 관절명 + 각도 방향에 따라 간단한 한글 피드백 문자열 생성

#### 스타일

```tsx
const overlayTextStyle = {
  position: 'absolute',
  right: 16,
  top: '30%', // 화면 우측 상단~중간부
  color: '#FFFFFF',
  fontSize: 13,
  fontWeight: '600',
  textShadowColor: 'rgba(0,0,0,0.7)',
  textShadowOffset: { width: 1, height: 1 },
  textShadowRadius: 3,
};
```

#### 렌더링 구조

```tsx
{
  /* Canvas 바깥, View 안쪽 */
}
{
  !isPlaying && currentFrame && refFrame && (
    <View style={styles.overlayTextContainer}>
      <Text style={styles.overlayText}>⏱ {formatTime(currentTimeSec)}</Text>
      <Text style={styles.overlayText}>📍 오차 최대: {maxErrorRegion}</Text>
      <Text style={styles.overlayText}>
        🔴 {worstJoint.name} {worstJoint.diff}°
      </Text>
      <Text style={styles.overlayText}>💡 {feedbackMessage}</Text>
    </View>
  );
}
```

## 데이터 흐름

```
currentFrame + refFrame
    │
    ├─► gapPaths (이미 존재) → 면적 계산 → 최대 오차 범위
    │
    └─► JOINT_ANGLE_DEFS + calcAngleDeg → 12개 관절 각도 diff → 최대 오차 관절
                                                                    │
                                                                    └─► 피드백 메시지 생성
```

## 피드백 규칙 — 관절 각도 기반

| 관절   | 조건                 | 피드백                   |
| ------ | -------------------- | ------------------------ |
| 팔꿈치 | userAngle < refAngle | "팔꿈치를 더 펴세요"     |
| 팔꿈치 | userAngle > refAngle | "팔꿈치를 더 구부리세요" |
| 무릎   | userAngle < refAngle | "무릎을 더 펴세요"       |
| 어깨   | diff > 15°           | "어깨 각도를 맞춰주세요" |

## 피드백 규칙 — 오차 면적 기반 (추가 계획)

오차 최대 범위(`maxRegion`)에 대한 **위치 보정 피드백**을 별도로 생성한다.
각도 피드백이 "관절을 어떻게 움직여라"라면, 면적 피드백은 "해당 부위를 어디로 이동해라"에 해당한다.

### 판단 기준

각 영역의 유저/레퍼런스 **중심점 위치 차이**로 방향을 결정한다:

```
유저 영역 중심 vs 레퍼런스 영역 중심
→ dx, dy 계산 → 이동 방향 판단
```

### 피드백 규칙

| 범위            | 조건                         | 피드백                        |
| --------------- | ---------------------------- | ----------------------------- |
| 왼팔/오른팔     | 유저가 레퍼런스보다 위       | "팔을 더 내리세요"            |
| 왼팔/오른팔     | 유저가 레퍼런스보다 아래     | "팔을 더 올리세요"            |
| 왼팔/오른팔     | 유저가 레퍼런스보다 왼쪽     | "팔을 더 오른쪽으로"          |
| 왼다리/오른다리 | 유저가 레퍼런스보다 앞(위)   | "다리를 더 뒤로 빼세요"       |
| 왼다리/오른다리 | 유저가 레퍼런스보다 뒤(아래) | "다리를 더 앞으로 내세요"     |
| 상체            | dx가 큼                      | "상체를 더 왼쪽/오른쪽으로"   |
| 상체            | dy가 큼                      | "상체를 더 숙이세요/세우세요" |

### 구현 방법

1. 각 `BODY_REGION`에 속하는 랜드마크의 **유저 중심점**과 **레퍼런스 중심점** 계산
2. `dx = 유저중심.x - 레퍼중심.x`, `dy = 유저중심.y - 레퍼중심.y`
3. `|dx| > |dy|`면 좌우 피드백, `|dy| > |dx|`면 상하 피드백
4. 임계값 이하면 "위치 양호 👍"

### 렌더링 (업데이트)

```tsx
<Text style={overlayStyles.text}>📍 오차 최대: {maxRegion}</Text>
<Text style={overlayStyles.text}>📐 {regionFeedback}</Text>    {/* ← 추가 */}
<Text style={overlayStyles.text}>🔴 {worstJoint} {worstDiff}°</Text>
<Text style={overlayStyles.text}>💡 {angleFeedback}</Text>
```

## 성능 영향

- 일시정지 시에만 계산 → **재생 성능 영향 없음**
- RN `<Text>`는 Canvas 밖이므로 Skia 렌더링과 독립적
