# 분석 비디오 배속 슬라이더 (최대 30배속) 구현 가이드

## 1. 구현 가능 여부 및 기술 검토

**결론: 구현 가능합니다.**

1. **배속 제어 (Playback Rate)**: 현재 프로젝트에서 사용하는 `expo-video`의 `player` 객체는 `playbackRate` 속성을 통해 동형 재생 속도를 조절할 수 있습니다 (예: `player.playbackRate = 1.5`).
2. **드래그(슬라이더) UI**: 프로젝트의 `package.json` 코어 의존성을 보면 `react-native-gesture-handler`와 `react-native-reanimated`가 포진되어 있어 디자인 커스텀이 자유로운 슬라이더를 애니메이션과 함께 구현할 수 있는 환경입니다.
3. **⚠️ 30배속 환경 제약 참고**: 네이티브 비디오 플레이어 특성상 30배속 같이 극단적으로 높은 배속에서는 오디오가 깨지거나 기기에 따라 프레임 스킵이 일어날 수 있습니다. 하지만 이는 모션 폼을 빠르게 넘겨보는 시각적 '분석 뷰어' 목적이므로, 소리를 무음 처리해 둔다면 목적에 완벽하게 부합합니다.

---

## 2. 코드 구현 방법 (Implementation Guide)

코드를 직접 수정하지 않고, 어떻게 `AnalysisVideoSection.tsx` 파일들에 반영할 수 있는지 구체적인 가이드를 제공합니다.

### Step 1: 슬라이더 라이브러리 추가 구축

가장 쉽고 네이티브와 호환성이 좋은 커뮤니티 슬라이더를 추가하는 것을 권장합니다.
(기존 `reanimated`를 활용해 직접 View를 끌어서(Dragging) 만드는 방법도 가능합니다.)

```bash
npx expo install @react-native-community/slider
```

### Step 2: 배속 상태(State) 및 Rate 조절 로직 추가

`AnalysisVideoSection.tsx` 상단에 컴포넌트 상태를 선언하고 드래그 시 `player.playbackRate`를 업데이트하도록 만듭니다.

```tsx
// AnalysisVideoSection.tsx 내

import { useState, useEffect } from 'react';
import Slider from '@react-native-community/slider'; // 패키지 사용 시

export default function AnalysisVideoSection({ ... }) {
  // 배속 상태 (기본 1배속)
  const [playbackRate, setPlaybackRate] = useState(1);

  // ... 기존 player 가져오기 로직 ...

  // 배속 값이 변경되면 expo-video player 속도에 즉시 동기화
  useEffect(() => {
    if (player) {
      player.playbackRate = playbackRate;
    }
  }, [playbackRate, player]);

  // 슬라이더 드래그 도중 혹은 완료 시 호출될 핸들러
  const handleRateChange = (rate: number) => {
    setPlaybackRate(rate);
  };
// ...
```

### Step 3: 기존 오버레이에 Slider 뷰(View) 추가

화면 하단 `ServePhaseTimeline` 근처에 슬라이더 막대를 포함하여 기존의 반투명 오버레이 UI 컨셉과 조화롭게 배치합니다.

```tsx
// AnalysisVideoSection.tsx 파일의 return 문 안쪽

<View style={styles.phaseTabsOverlay}>
  <ServePhaseTimeline
    progress={progress}
    currentPhase={pendingSeek?.phase ?? currentPhase}
    phases={phases}
    onPressPhase={handlePressPhase}
  />

  {/* 👇👇 배속 컨트롤러 UI 추가 영역 👇👇 */}
  <View style={styles.sliderContainer}>
    <Text style={styles.rateText}>{playbackRate.toFixed(1)}x</Text>

    <Slider
      style={{ width: 200, height: 40 }}
      minimumValue={1}
      maximumValue={30} // 드래그 가능한 최대 범위 30배속!
      step={0.5} // 변경 단위 (0.5배속 단위로 이동)
      value={playbackRate}
      onValueChange={handleRateChange}
      minimumTrackTintColor="#FFFFFF"
      maximumTrackTintColor="rgba(255, 255, 255, 0.3)"
      thumbTintColor="#EAB308" // 기존 형광/노란색 등 3D 아바타 테마 색상 추천
    />
  </View>
</View>
```

### Step 4: 스타일 병합 (Style)

`AnalysisVideoSection.styles.tsx` 파일에 방금 추가한 컴포넌트용 레이아웃 매핑 스타일을 넣어줍니다.

```tsx
// AnalysisVideoSection.styles.tsx

  sliderContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'rgba(0, 0, 0, 0.65)',
    borderRadius: 24,
    paddingHorizontal: 16,
    paddingVertical: 4,
    marginTop: 12,           // 타임라인 아래쪽으로 자연스럽게 공간 확보
    alignSelf: 'center',     // 컴포넌트를 가운데 정렬
  },
  rateText: {
    color: '#FFFFFF',
    fontWeight: '700',
    fontSize: 14,
    marginRight: 8,
    width: 44, // 글자가 깜빡일 때 너비 고정용
  },
```

### 💡 정리 및 팁

- 드래그 동작 자체가 부드럽길 원하면 `onValueChange` 이벤트를 그대로 활용합니다.
- 만약 모바일 성능이 저하되어 30배속 스크러빙에 버벅거림이 심하다면, 실시간 변경인 `onValueChange` 대신 사용자가 손을 뗐을 때만 배속을 적용하는 속성(`onSlidingComplete`)을 활용해 프레임 드랍을 원천 차단할 수도 있습니다.

---

## 3. 자주 발생하는 TypeScript 에러 해결 (Troubleshooting)

기존 컴포넌트에 위 코드를 병합하는 과정에서 다음과 같은 에러가 발생할 수 있습니다. 각 에러의 원인과 해결 방법을 확인해 주세요.

### 에러 1: `Cannot find name 'Slider'.`

- **원인**: `AnalysisVideoSection.tsx` 파일 상단에 `Slider` 컴포넌트를 가져오는 `import` 구문이 누락되었기 때문입니다.
- **해결 방안**: 파일의 최상단(다른 import들이 모여 있는 곳)에 아래 코드를 추가해주세요.
  ```tsx
  import Slider from '@react-native-community/slider';
  ```
  _(주의: 만약 패키지를 아직 설치하지 않으셨다면 터미널에서 `npx expo install @react-native-community/slider` 를 먼저 실행해야 합니다.)_

### 에러 2: `Property 'sliderContainer' / 'rateText' does not exist on type...`

- **원인**: `AnalysisVideoSection.styles.tsx` (스타일 파일) 내부에 `sliderContainer`와 `rateText`에 해당하는 스타일 객체가 아직 추가되지 않은 채 컴포넌트에서 `styles.sliderContainer` 등을 호출하려 했기 때문입니다.
- **해결 방안**: 가이드의 **Step 4** 영역에 있는 코드를 복사해서, `AnalysisVideoSection.styles.tsx` 파일 안의 `StyleSheet.create({ ... })` 내부에 확실히 포함되도록 쉼표(`,`)를 지켜서 붙여넣어 주세요.
