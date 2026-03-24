# 영상 크기 불일치 및 검은색 여백 발생 문제 분석

본 문서는 현재 앱 내에서 비디오 재생 시 휴대폰 화면과 사이즈가 맞지 않아 좌우 및 아래쪽에 검은색 공백(프레임 여백)이 생기는 현상에 대한 원인 분석 및 해결 방안을 담고 있습니다.

## 1. 원인 파악 (Cause Analysis)

현재 프로젝트의 `src/widgets/analysis-video/ui/AnalysisVideoSection.tsx` 파일에서 영상을 렌더링하기 위해 `expo-video` 모듈의 `<VideoView>` 컴포넌트를 사용하고 있습니다. 여백이 생기는 주된 원인은 이 컴포넌트의 화면 맞춤 속성 설정에 있습니다.

### 핵심 원인: `contentFit="contain"` 속성

```tsx
// AnalysisVideoSection.tsx 내부 코드 발췌
<VideoView
  player={player}
  style={styles.video} // width: '100%', height: '100%'
  nativeControls={false}
  contentFit="contain" // <-- 여백 발생의 원인
  surfaceType="textureView"
/>
```

1. **`contain` 속성의 동작 방식**: 원본 비디오의 화면비(Aspect Ratio)를 그대로 유지하면서 지정된 영역(`styles.video` 컨테이너) 안에 영상 전체가 100% 다 보이도록 강제로 축소시킵니다.
2. **디바이스와 영상의 화면비 불일치**: 최근 스마트폰의 화면비율은 대체로 세로로 매우 긴 형태(예: 19.5:9, 21:9)입니다. 반면 전송받거나 촬영된 원본 영상이 16:9 등의 стандарт 비율일 경우, 영상이 화면에 온전히 들어가려다 보면 부득이하게 위/아래 혹은 좌/우에 빈 공간이 남게 됩니다.
3. **블랙바(Black Bar) 노출**: 빈 공간에는 `AnalysisVideoSection.styles.tsx`에 정의된 `videoCard` 컨테이너의 배경색인 `backgroundColor: '#000000ff'`(검은색)가 노출되어 "검은색 공백"으로 보이게 됩니다.

---

## 2. 해결 방안 (Solutions)

화면 테두리에 생기는 여백 문제를 해결하기 위한 두 가지 접근 방안을 제시합니다.

### 방안 A. 화면에 꽉 차도록 확장하기 (`contentFit="cover"`) - ⭐️ 권장 방안

여백 없이 스마트폰 전체 화면을 활용하는 가장 직관적이고 보편적인 해결책입니다. `contain` 대신 `cover` 속성을 부여합니다.

- **적용 방법**: `AnalysisVideoSection.tsx`에서 `<VideoView>`의 `contentFit` 속성을 `"cover"`로 변경합니다.
  ```tsx
  <VideoView
    player={player}
    style={styles.video}
    nativeControls={false}
    contentFit="cover" // 변경됨
    surfaceType="textureView"
  />
  ```
- **장점**: 영상이 좌우/상하 검은색 여백 없이 화면 비율에 맞춰 꽉 채워집니다 (Full Screen 효과). 틱톡, 릴스 등 최신 숏폼 앱에서 주로 사용하는 방식입니다.
- **주의점**: 디바이스 화면비에 영상을 억지로 채우다 보니, 영상의 비율에 따라 좌/우 (혹은 상/하) 약간의 화면 외곽 부분이 잘려나갈 수(Crop) 있습니다.

### 방안 B. 영상 비율 자체를 컨테이너에 강제 적용하기

만약 영상 정보가 조금이라도 잘리는 것(Crop)이 분석에 크리티컬한 영향을 미쳐서 절대 피해야 한다면, `<VideoView>` 부모 컨테이너의 비율 자체를 16:9 같은 영상 고유의 비율에 맞도록 고정해야 합니다.

- **장애 요소**: 이 경우 물리적인 화면 크기와 영상 크기가 다르기 때문에 여전히 상/하단 여백이 존재하게 됩니다.
- **적용 방법**: 검은색 여백 대신, 백그라운드에 동일한 영상을 블러(Blur) 처리하여 크게 깔아주거나, 해당 여백 공간을 비디오 컨트롤러 및 분석 데이터 그래프 뷰 영역으로 명시적으로 분리해 디자인적으로 해결(`UI/UX 개선`)해야 합니다.

### 📝 결론

사용자 모바일 앱 내에서 몰입도 있는 영상 시청 환경을 구축하고 "부자연스러운 검은 공백"을 제거하려면 **방안 A (`contentFit="cover"`)** 로 `AnalysisVideoSection.tsx` 코드를 수정하는 것을 가장 추천합니다.
