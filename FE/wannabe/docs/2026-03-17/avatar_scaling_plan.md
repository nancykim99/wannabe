# 아바타 크기 확대 플랜 (Web VS Mobile)

사용자께서 첨부해주신 스크린샷 2장을 비교해본 결과, 왼쪽(웹)에서는 아바타가 화면에 꽉 차고 큼직하게 보이지만 오른쪽(모바일 앱)에서는 테니스장 영상 우측 하단에 상대적으로 작고 얇게(가늘게) 렌더링되고 있습니다.

이 이유는 현재 `NeonSkeletonSkia.tsx`의 스크린 투영 공식(Projection)이 웹 환경(`canvas` 크기)과 모바일 환경(`View` 크기)의 차이를 그대로 받아들이고 있기 때문입니다.

모바일 화면에서 웹처럼 아바타를 "크고 굵게" 키우기 위한 해결 방안 2가지를 제안합니다.

---

## 🔍 크기가 작게 나오는 이유 분석

현재 모든 랜드마크 스크린 좌표 파싱 코드는 아래와 같습니다.
`x: (-lm.x / 4 + 0.5) * width`
`y: (-lm.y / 4 + 0.5) * height`

1.  **화면 종횡비(Aspect Ratio) 차이**: 웹 브라우저는 가로로 넓고 세로가 짧은 반면, 모바일 폰은 가로가 좁고 세로가 매우 깁니다.
2.  **`width` 와 `height`의 한계**: 위의 공식은 폰의 가로/세로 길이를 곱해주는데, 폰의 가로 길이(`width`, 약 400px 내외)는 웹의 가로 길이(약 800~1920px)에 비해 훨씬 작습니다. 따라서 계산 결과로 나온 스크린 상의 점과 점 사이 거리(골반~어깨 길이 등)가 웹보다 훨씬 짧아집니다.
3.  **두께(Thickness) 연동성**: 뼈대 두께(`sw` 변수)를 어깨너비(점 사이의 거리) 비례식으로 구하고 있기 때문에, 아바타 전체 크기가 작아지면 뼈대 두께도 같이 모기 다리처럼 얇아지게 됩니다.

---

## 💡 해결 방안: 스케일링 계수(Scale Factor) 도입

단순히 x, y 좌표값에 곱하기 배수(Scale)를 주어 크기를 강제로 펌핑하는 방식입니다.

### [수정 파일] `src/components/analysis/NeonSkeletonSkia.tsx`

가장 확실하고 쉬운 방법은 우리가 만든 `root` 고정 오프셋 방식에 **크기 뻥튀기 변수(`SCALE`)**를 추가로 곱해주는 것입니다.

```tsx
// 1. 원하는 확대 배율을 설정합니다. (1.0 = 원본 크기, 1.5 = 1.5배, 2.0 = 2배)
// 웹 화면 체감상 1.5 ~ 1.8배 정도 키우면 비슷해질 것입니다.
const SCALE = 1.6;

const elements = useMemo(() => {
  if (!landmarks || landmarks.length < 33) return null;

  // 1. 원본 기준점(Root - 골반 중심) 계산
  const rootRawX = (landmarks[23].x + landmarks[24].x) / 2;
  const rootRawY = (landmarks[23].y + landmarks[24].y) / 2;

  // 2. 화면에 투영했을 때의 원래 골반 좌표 (여기에 스케일을 곱해줍니다)
  const rootScreenX = ((-rootRawX / 4 + 0.5) * width) * SCALE;
  const rootScreenY = ((-rootRawY / 4 + 0.5) * height) * SCALE;

  // 3. 고정할 타겟 스크린 좌표 (이건 화면 고정이니 스케일을 곱하지 않습니다)
  const targetX = width * 0.75;
  const targetY = height * 0.6;

  // 4. 화면 이동 오프셋 연산
  const offsetX = targetX - rootScreenX;
  const offsetY = targetY - rootScreenY;

  // 5. 모든 관절을 변환할 때 스케일을 먼저 곱한 후 오프셋으로 끌어당깁니다.
  const mapToScreen = (lm: Landmark): Pt => {
    // 여기에 SCALE을 곱해 위치 퍼짐 정도(크기)를 뻥튀기시킵니다.
    const rawScreenX = ((-lm.x / 4 + 0.5) * width) * SCALE;
    const rawScreenY = ((-lm.y / 4 + 0.5) * height) * SCALE;

    return {
      x: rawScreenX + offsetX,
      y: rawScreenY + offsetY,
      z: lm.z,
    };
  };

  const pts = landmarks.map(mapToScreen);

  // --- 기존 코드 유지 ---
  // 아래 Thickness(두께 sw)를 구하는 코드는 건드릴 필요가 없습니다.
  // 왜냐하면 pts 좌표들이 이미 SCALE 배율만큼 서로 멀어졌으므로, 어깨 너비(sw2D)도 알아서 크게 산출되어 두께도 자연스럽게 두꺼워집니다!
```

**[효과]**

1. 아바타의 골반(Root)은 계속 우측 50%, 세로 60% 영역에 말뚝처럼 고정되어 있습니다.
2. 하지만 골반을 기준으로 나머지 팔다리, 머리 관절들이 `SCALE` 배수만큼 더 뻗어나가기 때문에 아바타가 마치 진격의 거인처럼 제자리에서 덩치가 커지게 됩니다. (두께도 알아서 굵어짐)
3. `const SCALE` 숫자를 원하시는 만큼(1.5, 1.8, 2.0 등) 미세 조정하면서 웹 화면과 비슷한 크기를 직관적으로 맞춰주시면 됩니다.
