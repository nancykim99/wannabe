# 아바타 좌우 비율(체형) 조정 플랜

첨부해주신 사진을 확인했습니다. 현재 스마트폰 화면에서 아바타가 위아래로 길쭉하게 늘어나서, **살이 쏙 빠진 홀쭉이(또는 젓가락)처럼 비정상적으로 얇고 길게 보이는 현상**입니다.

## 🔍 원인 분석: 화변 비율(Aspect Ratio)의 불일치

이 현상의 핵심 원인은 **원본 영상(MediaPipe가 분석한 데이터)의 비율과 스마트폰 화면의 가로/세로 비율이 서로 다르기 때문**입니다.

- 영상은 보통 16:9 가로 모드입니다. (가로가 더 긺)
- 스마트폰 화면 세로 모드로 보고 계십니다. (세로가 훨씬 긺)

현재 `mapToScreen` 좌표 변환 함수를 보면 아래와 같이 작성되어 있습니다.

```tsx
const rawScreenX = (-lm.x / 4 + 0.5) * width * SCALE;
const rawScreenY = (-lm.y / 4 + 0.5) * height * SCALE;
```

여기서 `width`와 `height`는 **스마트폰의 화면 크기**입니다. MediaPipe가 내뱉는 정규화된 0~1 좌표(`lm.x`, `lm.y`)를 스마트폰 화면 크기에 그대로 욱여넣으려다 보니, 가로보다 세로가 훨씬 긴 스마트폰의 해상도 특성을 그대로 타게 되어 아바타가 **위아래로 쭉 늘어나 버린 것**입니다.

## 💡 해결 방안: 가로(X축) 스케일 강제 증폭

가장 직관적이고 쉬운 해결책은 **X축(가로) 길이에만 추가 가중치(Multiplier)를 곱해서 양옆으로 뚱뚱하게 늘려주는 것**입니다.

현재 위아래 비율은 마음에 드시지만 너무 얇은 게 문제이므로, X축 계산식에만 `1.5` 나 `2.0` 같은 **비율 보정 계수(RATIO_X)**를 걸어주면 자유롭게 어깨와 골반의 너비를 조절할 수 있습니다.

### 적용할 코드 구조 (예시)

기존 `SCALE = 1.5;` 아래에 가로 비율 조절용 변수를 하나 더 만듭니다.

```tsx
  // 전체적인 줌 인/아웃 크기
  const SCALE = 1.5;

  // 👉 좌우 뚱뚱이/홀쭉이 조절 변수 추가 (1.0 = 유지, 1.5 = 가로로 1.5배 퍼짐)
  const RATIO_X = 1.8;

  const elements = useMemo(() => {
    // ...
    // 2. 화면 투영 시 X축에만 RATIO_X를 곱해줌
    const rootScreenX = ((-rootRawX / 4 + 0.5) * width) * SCALE * RATIO_X;
    const rootScreenY = ((-rootRawY / 4 + 0.5) * height) * SCALE;
    // ...
    const mapToScreen = (lm: Landmark): Pt => {
      // 5. 뼈대 그릴 때도 X축에만 RATIO_X 곱하기
      const rawScreenX = ((-lm.x / 4 + 0.5) * width) * SCALE * RATIO_X;
      const rawScreenY = ((-lm.y / 4 + 0.5) * height) * SCALE;
      return {
        x: rawScreenX + offsetX,
        y: rawScreenY + offsetY,
        z: lm.z,
      };
    };
    // ...
```

---

> **💡 요약 및 다음 단계**
> 현재 아바타가 스마트폰의 세로로 긴 해상도 비율에 강제로 맞춰지면서 홀쭉해진 상태입니다. `X축` 길이를 강제로 늘려서 어깨빵을 키워주는 커스텀 변수(`RATIO_X`)를 추가하면 이 문제를 완벽하게 제어할 수 있습니다.
>
> 해당 코드를 제가 `NeonSkeletonSkia.tsx` 에 바로 반영해 드릴까요?
