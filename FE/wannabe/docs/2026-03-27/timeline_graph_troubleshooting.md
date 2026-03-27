# 현재 Skia Area Graph가 보이지 않는 현상(Invisible Issue) 원인 분석 보고서

해당 현상은 React Native 환경에서 Skia 캔버스를 `absolute` 포지셔닝으로 주입할 때 흔히 발생하는 렌더링 계층(Layer) 및 데이터 동기화 문제일 확률이 매우 높습니다. 코드를 수정하지 않고 분석한 유력한 4가지 원인과 그에 대한 검증 포인트를 아래에 정리해 드립니다.

## 1. 최상위 원인: `zIndex: -1`로 인한 배경 먹힘 현상 (가장 유력)

```tsx
<View style={{ position: 'absolute', ..., zIndex: -1 }}>
  <Canvas style={{ flex: 1 }}>
```

- **원인:** React Native (특히 Android 타겟) 특성상, `<View>` 스택 계층에서 음수의 `zIndex(-1)`를 주면, 자신을 감싸고 있는 부모 컨테이너(`styles.phaseTabsOverlay`, `styles.videoCard` 등)의 **불투명한 배경색(Solid Background Color) 아래로 아예 가라앉아버립니다.**
- **검증:** 상위 컨테이너들에 `backgroundColor: '#1B1D21'` 처럼 어두운 불투명 배경이 지정되어 있다면 Skia 그래프가 그 뒤판으로 완전히 숨어버린 상태입니다. `zIndex: 0`으로 올리고 형제 노드(버튼 레이어)들의 `zIndex`를 `1` 이상으로 높이는 정방향 스태킹이 안전합니다.

## 2. 데이터 비동기 로딩으로 인한 초기화 실패 (Null Return)

```tsx
const graphData = useMemo(() => {
  if (!angleDiffCache || angleDiffCache.length === 0 || !timelineDurationMs) return null;
...
```

- **원인:** 화면이 처음 부트스트랩될 때 `angleDiffCache` 데이터 배열이나 `timelineDurationMs` 값이 아직 API에서 패치되지 않았거나, 부모(`AnalysisVideoSection`)에서 정상적으로 프롭스(Props)에 바인딩되어 내려오지 않았을 수 있습니다.
- **검증:** 컴포넌트 내부에서 `console.log(angleDiffCache?.length)`를 찍었을 때 `undefined`나 `0`이 찍히는 채로 방치되는지 점검이 필요합니다. 값이 없다면 그래프 자체를 그리지 않는 `return null;` 방어 로직에 걸려 렌더링 노드 자체가 아예 생성되지 않습니다.

## 3. 절대 위치 및 사이즈 제약 충돌 (Absolute Flex)

```tsx
<View style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: canvasHeight, zIndex: -1 }}>
  <Canvas style={{ flex: 1 }}>
```

- **원인:** `ServePhaseTimeline`의 최상위 `<View style={styles.container}>` 컴포넌트가 부모(`phaseTabsOverlay`) 안에서 충분한 Height와 너비(Width) 공간을 점유하고 있지 않을 수 있습니다.
- **검증:** 부모(`styles.container`)의 높이가 작거나(예: 딱 텍스트 영역만큼만 차지함) 패딩 구역 바깥의 `overflow: 'hidden'` 설정에 의해 세로 높이 `60px` 짜리 캔버스가 전부 크롭되어 잘려나가는(Crop) 중일 수 있습니다.

## 4. `width` 수치 불일치 (useWindowDimensions)

- **원인:** 화면을 가득 채우기 위해 `useWindowDimensions().width`를 사용했지만, 만약 `ServePhaseTimeline` 자체가 좌우 패딩/마진이 들어간 컨테이너 박스 안에 있다면, 그래프가 스크린 영역 밖 우측으로 크게 치우쳐서 찌그러지거나 잘려 보일 수 있습니다. 부모 영역 전용 `onLayout` 기능을 이용해 상대 좌표 너비를 계산하는 것이 더 정교합니다.

---

### 💡 디버깅 추천 액션:

1. `ServePhaseTimeline.tsx` 코드에서 임시로 **`zIndex: -1`을 `zIndex: 0`으로** 슬쩍 바꿔보고 에뮬레이터를 리로드하여 화면 위에 강제로 돌출되는지 먼저 확인해 보세요.
2. 만약 그래도 안 보인다면, 최상단에 `console.log("Graph Data:", graphData)`를 출력하여 데이터 자체가 도착했는지 여부를 터미널에서 1차 검증하시길 권장합니다.
