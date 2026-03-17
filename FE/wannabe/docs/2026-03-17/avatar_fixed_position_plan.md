# 아바타 위치 고정 및 이동 모션 제거 계획 (Root-Motion 제어)

## 📌 목표

현재 아바타가 비디오 상의 인물 위치를 따라 화면 전체를 이동하고 있습니다(Global Translation). 이를 개선하여, **아바타의 위치는 화면 오른쪽(우측 50% 영역의 중앙, 즉 가로 75% 지점)에 고정된 채로 제자리에서 모션만 수행**(Walk-in-place 효과)하도록 변경합니다.

## 🔍 구현 원리 (Root-Relative Animation)

모바일 기기나 3D 그래픽에서 캐릭터를 제자리에 고정하려면 **기준점(Root)**을 잡고 그 기준점의 이동량을 모든 관절에서 빼주면 됩니다.

1.  **기준점(Root) 설정**: 사람의 몸에서 가장 안정적인 무게중심인 **골반의 중심**(왼쪽 골반 23번, 오른쪽 골반 24번의 중간값)을 기준점(Root)으로 계산합니다.
2.  **고정할 목표 위치(Target) 설정**: 화면 오른쪽 50% 영역의 중앙이 목표이므로, `X좌표 = 화면 너비의 75% (width * 0.75)`로 잡습니다. Y좌표는 적당히 화면 중앙~하단인 `height * 0.6` 부근으로 잡습니다.
3.  **오프셋 연산**: 아바타의 골반이 이동하려는 스크린 좌표를 구한 뒤, 우리가 원하는 목표 위치(Target)와의 차이(Offset)를 구합니다. 이 오프셋을 모든 관절의 스크린 좌표에 일괄적으로 더해주면, 골반이 항상 화면 75% 위치에 말뚝처럼 박히게 됩니다.

## 🛠️ 수정 대상 파일 및 변경점

**수정 파일**: `src/components/analysis/NeonSkeletonSkia.tsx`

**구체적인 코드 변경 (수정 전 가이드):**
현재의 `useMemo` 블록 내부에서 `mapToScreen` 함수를 단순히 화면 비율에 맞추던 로직에서, **기준점 기반 오프셋 이동 로직**으로 교체합니다.

```tsx
// NeonSkeletonSkia.tsx 변경 계획 스니펫

const elements = useMemo(() => {
  if (!landmarks || landmarks.length < 33) return null;

  // 1. 원본 기준점(Root - 골반 중심) 계산
  const rootRawX = (landmarks[23].x + landmarks[24].x) / 2;
  const rootRawY = (landmarks[23].y + landmarks[24].y) / 2;

  // 2. 화면에 투영했을 때의 원래 골반 좌표
  const rootScreenX = (-rootRawX / 4 + 0.5) * width;
  const rootScreenY = (-rootRawY / 4 + 0.5) * height;

  // 3. 우리가 아바타를 고정시키고 싶은 타겟 스크린 좌표
  // X: 화면 우측 50% 공간의 정중앙 (75% 지점)
  // Y: 화면 세로 60% 지점 (원하는 높이에 따라 0.5~0.7 조절 가능)
  const targetX = width * 0.75;
  const targetY = height * 0.6;

  // 4. 화면 이동 오프셋 (원래 위치에서 타겟 위치로 끌어오는 힘)
  const offsetX = targetX - rootScreenX;
  const offsetY = targetY - rootScreenY;

  // 5. 모든 관절을 타겟 위치로 끌어당기는 mapToScreen 함수 새롭게 정의
  const mapToScreen = (lm: Landmark): Pt => {
    const rawScreenX = (-lm.x / 4 + 0.5) * width;
    const rawScreenY = (-lm.y / 4 + 0.5) * height;

    return {
      x: rawScreenX + offsetX,
      y: rawScreenY + offsetY,
      z: lm.z,
    };
  };

  const pts = landmarks.map(mapToScreen);
  // ... 이후 뼈대 생성 로직은 동일 ...
```

## ✅ 기대 효과

이 로직을 적용하면 원본 비디오 속 사람이 카메라를 향해 다가오거나 좌우로 멀리 뛰어가는 영상을 넣더라도, **우측 화면에 고정된 채 러닝머신을 뛰는 것처럼 모션 자체에만 집중**할 수 있게 됩니다. UI 겹침 현상도 방지할 수 있습니다.

---

## 🧑‍💻 [추가 평가] 제안해주신 '전체 관절 평균(Average Center)' 로직에 대한 검토

제안해주신 코드는 33개 랜드마크의 x, y 좌표를 모두 합산하여 평균점(`bodyCenterX`, `bodyCenterY`)을 구하고, 이를 화면 정중앙(`width/2`, `height/2`)으로 일괄 이동시키는 방식입니다.

### 👍 장점

1. **타겟 위치**: 화면의 정중앙을 타겟으로 삼고 있기 때문에, 아바타를 화면 한가운데 배치하려는 목적에 아주 잘 맞습니다.
2. **단순함**: 특정 관절 인덱스 번호를 몰라도 모든 점의 평균을 구하므로 로직이 직관적입니다.

### ⚠️ 단점 (주의사항)

- **부자연스러운 흔들림 (Jittering / Floating)**: 사람의 뼈대는 팔과 다리가 움직임에 따라 그 분포가 크게 달라집니다.
  - 예를 들어, 영상 속 인물이 양팔을 위로 번쩍 들게 되면 33개 점의 윗부분 비중이 늘어나면서 "평균 중심점" 자체가 위로 이동합니다.
  - 제안하신 코드는 이 이동한 평균점을 억지로 다시 화면 중앙으로 끌어내리게 되므로, **결과적으로 몸통 전체가 밑으로 훅 가라앉는(둥둥 떠다니는 듯한) 매우 어색한 움직임**이 발생하게 됩니다.
  - 인체가 걷거나 뛸 때마다 무게중심이 요동치기 때문에 캐릭터가 제자리에 고정되지 못하고 덜컹거립니다.

### 💡 최종 결론 및 권장 방안

가장 시각적으로 안정적인 '제자리 걷기(Walk-in-place)' 애니메이션을 만드시려면, **팔다리를 휘둘러도 절대 변하지 않는 인체의 안정적 축인 "골반(Root: 23번, 24번 관절)"을 기준으로 잡는 것이 정석**입니다.

따라서 제안해주신 로직의 **목표 위치(화면 중앙)** 아이디어와, 제가 위에서 작성한 **Root 기반 추적** 방식을 결합하여 쓰는 것을 추천합니다.

**가장 추천하는 코드 융합본 (골반을 화면 우측 50%나 정중앙에 안정적으로 고정):**

```tsx
// 1. 흔들리지 않는 중심축(골반) 스크린 좌표 파악
const rootRawX = (landmarks[23].x + landmarks[24].x) / 2;
const rootRawY = (landmarks[23].y + landmarks[24].y) / 2;
const rootScreenX = (-rootRawX / 4 + 0.5) * width;
const rootScreenY = (-rootRawY / 4 + 0.5) * height;

// 2. 원하는 타겟 위치 (원하시는 대로 수정 가능)
// 우측 50% 공간의 중앙이라면: const targetX = width * 0.75;
const targetX = width / 2; // 화면 정중앙이라면
const targetY = height / 2;

// 3. 흔들리지 않는 오프셋 계산 후 일괄 적용
const offsetX = targetX - rootScreenX;
const offsetY = targetY - rootScreenY;
const centeredPts = pts.map((p) => ({
  x: p.x + offsetX,
  y: p.y + offsetY,
  z: p.z,
}));
```
