# `[id].tsx` 코드 리뷰 및 리팩토링 포인트

최근 `[id].tsx` 에 적용된 변경 사항(API 업데이트, 상태 관리 구조 변경, 상수 분리 등)을 바탕으로 한 코드 리뷰 내용입니다. 팀 내 코드 리뷰나 PR(Pull Request) 코멘트로 활용할 수 있습니다.

## 1. 긍정적인 변화 (Good Points)

### 👍 테스트용 식별자의 상수화 및 분리

```typescript
// 현재 백엔드 테스트에 사용하는 고정 식별자
const STATIC_USER_ID = 'eb3246ac-9747-4216-b5cb-103231611cca';
const STATIC_SUB_ANALYSIS_ID = 'dddddddd-0000-0000-0000-000000000001';
```

- 기존에는 컴포넌트 내부 `useEffect` 안에서 하드코딩된 ID(`2a1f9e0d-...`)를 사용했지만, 이를 **컴포넌트 외부의 명시적인 상수(Upper Snake Case)**로 분리한 점이 매우 좋습니다.
- 불필요한 렌더링마다 상수가 재할당되는 것을 방지하고, 어떤 목적의 식별자인지 파악하기 훨씬 쉬워졌습니다.

### 👍 API 및 데이터 구조의 구체화

- `fetchAnalysisDetail`에서 `fetchSubAnalysisDetail`로 변경되면서, `AnalysisTimelineDto` 타입의 `timeline` 상태가 추가되었습니다. 데이터를 더 세분화된 스펙(타임라인 기반)에 맞게 처리하려는 의도로 보입니다.
- 더 이상 사용하지 않는 `requiredHeaders` 상태를 깔끔하게 제거하여 상태 관리를 단순화했습니다.

### 👍 안전한 데이터 처리 (Optional Chaining & Null Coalescing)

```typescript
setPhases(subAnalysisResult.timeline?.phases ?? []);
```

- API 응답에서 `timeline`이나 `phases`가 비어있을 수 있는 상황을 대비해 `?.`와 `??` 연산자를 사용하여 어플리케이션이 뻗지 않도록(Crash) 안전하게 처리한 점이 훌륭합니다.

### 👍 단계적 개발을 위한 API 호출 분리

- 아직 준비되지 않은 전체 분석 API(`fetchAnalysisDetail`)를 주석 처리해 두고, 우선적으로 필요한 `fetchSubAnalysisDetail`만 호출하도록 분리했습니다. 이를 통해 블로킹 없이 프론트엔드 UI 개발과 테스트를 원활하게 진행할 수 있도록 한 점이 좋습니다.

### 👍 깔끔해진 JSX 셀프 클로징 태그

```tsx
<View style={styles.phaseTabsOverlay} />
```

- 내부 요소가 없는 `<View></View>` 태그를 셀프 클로징(Self-closing) 태그로 변경하여 코드를 훨씬 간결하고 읽기 쉽게 다듬었습니다.

---

## 2. 개선 및 고민해볼 점 (Recommendations)

### 💡 테스트용 데이터에 대한 TODO 주석 남기기

현재는 테스트 목적으로 고정된 `STATIC_USER_ID`와 `STATIC_SUB_ANALYSIS_ID`를 사용 중입니다. 추후 백엔드 연동이 완료되어 실제 라우트 파라미터(`id`)나 전역 상태의 유저 정보를 사용하게 될 때 깜빡하고 넘어가지 않도록, 리팩토링 시점을 명시하는 주석을 남기는 것을 권장합니다.

```typescript
// TODO: 백엔드 API 연동 최종 완료 후, 실제 auth 정보와 라우트 파라미터(id)로 교체해야 함
const STATIC_USER_ID = '...';
```

### 💡 연관된 상태 병합 고려 (렌더링 최적화)

현재 컴포넌트의 상태가 여러 개로 나뉘어져 있습니다.

```typescript
const [timeline, setTimeline] = useState<AnalysisTimelineDto | null>(null);
const [phases, setPhases] = useState<AnalysisPhaseDto[]>([]);
```

- API 응답이 왔을 때 `setTimeline`과 `setPhases`를 거의 동시에 업데이트하게 될 가능성이 높습니다. (React 18의 Auto Batching 덕분에 한 번의 렌더링으로 처리되긴 하지만) 만약 이 데이터들이 항상 함께 취급되어야 하는 "분석 데이터 세트"라면, 하나의 상위 객체로 상태를 합치는 것도 응집도 측면에서 좋을 수 있습니다.
- 예시: `const [analysisData, setAnalysisData] = useState<AnalysisData | null>(null);`

### 💡 비디오 시간(`currentTime`) 업데이트 방식 변경 고려 (화면 버벅임 방지)

```typescript
const [currentTime, setCurrentTime] = useState(0);
```

- **현재 문제점**: `useState`를 사용해 시간을 저장하게 되면 시간이 바뀔 때마다 **전체 화면(AnalysisDetailPage 컴포넌트 전체)을 다시 그리게 됩니다.** 비디오는 1초에도 수십 번씩 시간이 바뀌는데, 그때마다 무거운 화면 전체를 다시 그리면 앱이 뚝뚝 끊기거나 느려질 수 있습니다.
- **해결 방안 (`useRef` 도입)**: `useState` 대신 **`useRef`**를 사용해 보세요. `useRef`는 값이 바뀌어도 화면을 다시 그리지 않습니다. 비디오의 현재 시간을 `useRef`라는 주머니에 조용히 담아두기만 하고, 하위 컴포넌트인 `AvatarOverlay` 쪽에서 `requestAnimationFrame` 같은 애니메이션 전용 루프를 돌면서 주머니(`useRef`) 속의 시간을 필요할 때마다 슬쩍 꺼내 쓰도록 구조를 변경하면 화면이 훨씬 부드러워집니다.

### 💡 `VideoAreaSection` 하위 컴포넌트 props 전달 최적화

```tsx
<VideoAreaSection
  /* ... */
  phases={timeline?.phases ?? phases}
/>
```

- 컴포넌트에 props를 넘겨줄 때 삼항 연산자나 병합 연산자(`??`)를 사용하면, 부모 컴포넌트가 렌더링될 때마다 매번 **새로운 배열 참조**가 생성될 수 있습니다. (특히 왼쪽 값이 undefined여서 `phases`가 넘어가는 경우 등)
- 이미 위에서 `setPhases(subAnalysisResult.timeline?.phases ?? [])`를 통해 상태를 안전하게 저장하고 있으므로, JSX 안에서는 계산식 없이 단순히 상태 값만 넘겨주는 것이 더 깔끔하고 안전합니다.
  - **제안**: `phases={phases}`

### 💡 디버깅용 콘솔 로그(`console.log`) 정리

```typescript
console.log('loadAnalysisPageData request: ...');
console.log('AnalysisDetailPage timeline: ...');
```

- 개발 과정에서는 유용하지만, 프로덕션이나 운영 환경에 배포할 때는 이런 로그들이 성능을 저하시키거나 불필요한 정보 노출을 일으킬 수 있습니다.
- 작업이 마무리되는 시점에는 이 로그들을 지워주시거나, `if (__DEV__)` 혹은 별도의 커스텀 로거를 사용해 개발 모드에서만 보이도록 처리해 주는 것이 좋습니다.

---

## 요약

- **매우 좋은 점**: 깔끔한 네이밍 규칙을 통한 상수 추출, 미사용 상태 제거 등 전반적인 가독성과 유지보수성이 나아졌습니다.
- **다음 스텝**: 하드코딩 부분들을 추후 실제 데이터로 대체할 계획 세우기 (`TODO` 마킹) 및 비디오/애니메이션이 돌아갈 때 불필요한 전체 렌더링이 발생하지 않게 상태 업데이트 최적화 점검하기.

---

# `ServePhaseTimeline.styles.ts` 코드 리뷰

스타일 정의 파일(`ServePhaseTimeline.styles.ts`)에서 변경된 내역을 바탕으로 한 코드 리뷰입니다.

## 1. 긍정적인 변화 (Good Points)

### 👍 `StyleSheet.absoluteFillObject` 활용을 통한 간결한 오버레이 처리

```typescript
  touchOverlay: {
    ...StyleSheet.absoluteFillObject,
    flexDirection: 'row',
  },
```

- 기존에 `position: 'absolute', top: 0, bottom: 0, left: 0, right: 0` 등 길게 나열해야 하는 속성을 React Native 구조에서 제공하는 `StyleSheet.absoluteFillObject`를 활용해 단 한 줄로 깔끔하게 축약한 점이 매우 좋습니다. 코드가 훨씬 간결해졌습니다.

### 👍 일관된 상수 기반 색상 및 위치 제어

```typescript
  point: {
    width: POINT_SIZE,
    height: POINT_SIZE,
    borderRadius: POINT_RADIUS,
    backgroundColor: INACTIVE_COLOR,
  },
```

- 컴포넌트 내부에서 하드코딩된 사이즈나 색상 값 대신 `POINT_SIZE`, `INACTIVE_COLOR` 등 상수로 분리된 값들을 일관성 있게 참조하여 스타일링 객체를 유지함으로써, 추후 디자인 시스템 변경 시 빠르고 안전하게 대응할 수 있는 구조를 구축했습니다.

### 👍 Flexbox를 활용한 간결한 레이아웃 구성

```typescript
  labelItem: {
    flex: 1,
    alignItems: 'center',
    paddingVertical: 8,
  },
  touchSegment: {
    flex: 1,
  },
```

- 라벨 아이템과 터치 영역(`touchSegment`) 모두에서 `flex: 1`을 사용하여 각 구간이 동일한 너비로 균등하게 분배되도록 깔끔하게 설계되었습니다. 불필요한 고정 너비 지정보다 유연한 UI 대응이 가능합니다.

---

## 2. 개선 및 고민해볼 점 (Recommendations)

### 💡 매직 넘버(Magic Number) 상수화 검토

```typescript
  baseTrack: {
    position: 'absolute',
    top: 15, // <-- 매직 넘버
    // ...
  },
  labelRow: {
    flexDirection: 'row',
    marginTop: 18, // <-- 매직 넘버
  },
```

- `POINT_SIZE`나 `ACTIVE_COLOR`처럼 크기나 색상은 상수로 잘 관리되고 있지만, `top: 15`, `marginTop: 18` 같은 특정 간격이나 위치 값(매직 넘버)이 그대로 노출되어 있습니다.
- 이런 값들도 상단에서 `TRACK_TOP_OFFSET = 15;`, `LABEL_MARGIN_TOP = 18;` 등으로 상수로 정의해두면 나중에 여백이나 레이아웃을 일괄 수정해야 할 때 관리하기가 훨씬 편리합니다.

---

# `ServePhaseTimeline.tsx` 코드 리뷰

## 1. 긍정적인 변화 (Good Points)

### 👍 `useMemo`를 활용한 렌더링 최적화

```typescript
const phaseRatios = useMemo(() => getServePhaseRatios(phases), [phases]);
const phaseRatioMap = useMemo(/* ... */);
const pointRatios = useMemo(/* ... */);
```

- `phases` 배열이 주어졌을 때 이를 기반으로 계산해야 하는 `ratios`, `Map`, `points` 데이터들을 `useMemo`로 감싸서 불필요한 재연산을 훌륭하게 방지했습니다.
- `progress` 같이 자주 변하는 상태(애니메이션 진행도)가 리렌더링을 유발할 때마다 무거운 배열 탐색 연산이 반복되는 것을 막아주는 핵심적인 최적화 구조입니다.

### 👍 안전한 데이터 렌더링 제어 (가변 폭 대응)

```tsx
style={[
  styles.touchSegment,
  phaseRatio
    ? { flex: Math.max(phaseRatio.endRatio - phaseRatio.startRatio, 0.01) }
    : null,
]}
```

- 각 단계의 길이(`endRatio - startRatio`)를 계산하여 `flex` 값으로 영역 너비를 동적 할당한 아이디어가 매우 직관적이고 훌륭합니다.
- 특히 `Math.max(..., 0.01)` 처리를 통해 특정 페이즈 구간이 비정상적으로 짧거나 0일 경우 화면에서 아예 클릭 영역이 소실되는 버그를 방어한 점이 UI/UX 관점에서 아주 섬세하고 좋은 처리입니다.

### 👍 안전한 진행률(Progress) 클램핑 처리

```typescript
const clampedProgress = Math.max(0, Math.min(progress, 1));
```

- 부모 컴포넌트에서 넘어오는 `progress` 값이 예외적인 상황(예: 백그라운드 전환 후 타이머 오차, 버그 등)으로 인해 `0`보다 작거나 `1`보다 커질 때, UI 레이아웃이 뷰포트를 벗어나 깨지는 현상을 방어하기 위해 클램핑(`clamp`) 로직을 넣어 안전장치를 마련한 점이 좋습니다.

---

## 2. 개선 및 고민해볼 점 (Recommendations)

### 💡 `Array.prototype.map`에서 고유(Key) 값 사용 주의사항

```tsx
<View style={styles.pointRow}>
  {pointRatios.map((pointRatio, index) => {
    // ...
    return <View key={`${pointRatio}-${index}`} ... />
  })}
</View>
```

- `React`에서 리스트를 렌더링할 때 `index`를 `key`에 포함시키는 것은 리스트 요소의 순서가 바뀌거나 항목이 추가/삭제될 때 예기치 못한 렌더링 이슈나 성능 저하를 일으킬 수 있습니다.
- 현재 타임라인의 점(`points`) 개수나 순서가 사용자 상호작용에 의해 중간에 동적으로 바뀌는 구조가 아니라면 크게 문제는 없으나, 가급적이면 데이터가 가진 고유의 고유 식별자(ID)를 분리해서 사용하는 것이 리액트의 `Key` 규칙에 더 부합합니다.

### 💡 `trackWidth` 계산 시점

```typescript
const handleTrackLayout = (e: LayoutChangeEvent) => {
  setTrackWidth(e.nativeEvent.layout.width);
};
```

- `React`에서 리스트를 렌더링할 때 `index`를 `key`에 포함시키는 것은 리스트 요소의 순서가 바뀌거나 항목이 추가/삭제될 때 예기치 못한 렌더링 이슈나 성능 저하를 일으킬 수 있습니다.
- 현재 타임라인의 점(`points`) 개수나 순서가 사용자 상호작용에 의해 중간에 동적으로 바뀌는 구조가 아니라면 크게 문제는 없으나, 가급적이면 데이터가 가진 고유의 고유 식별자(ID)를 분리해서 사용하는 것이 리액트의 `Key` 규칙에 더 부합합니다.

### 💡 `trackWidth` 계산 시점

```typescript
const handleTrackLayout = (e: LayoutChangeEvent) => {
  setTrackWidth(e.nativeEvent.layout.width);
};
```

- 컴포넌트 마운트 초기에는 `trackWidth`가 `0`이므로, 첫 렌더링 시점에 인디케이터 뷰들의 위치나 폭이 일시적으로 `0`으로 그려지는 짧은 깜빡임(Flicker) 현상이 있을 수 있습니다.
- 스타일링 요구사항이나 화면 로딩 상태에 따라 다르지만, 컨테이너의 크기를 알기 전까지는 `opacity: 0`으로 숨겨두거나, React Native의 화면 크기(`useWindowDimensions` 등)를 기반으로 고정 패딩을 제외한 폭을 사전 계산하는 기법을 고민해볼 수도 있습니다.

---

# `services/api/analysis.ts` (API 레이어) 코드 리뷰

마지막으로 첨부해주신 API 호출 모듈 파일의 변경점에 대한 코드 리뷰입니다.

## 1. 긍정적인 변화 (Good Points)

### 👍 안전한 데이터 정규화(Normalization) 과정

```typescript
function normalizeTimelinePhases(phases: AnalysisPhaseDto[] | undefined): AnalysisPhaseDto[] {
  // ... (방어 처리 부분)
  return phases
    .map((phase) => ({ ...phase, name: phase.name.trim().toLowerCase() }))
    .sort((left, right) => left.start_ms - right.start_ms);
}
```

- 백엔드에서 전달받은 날것의 데이터(Raw Data)를 UI 컴포넌트가 렌더링하기 가장 편안한 형태이자 순서가 보장된 상태로 미리 가공(정규화 및 정렬)하는 계층을 둔 점이 핵심적으로 훌륭합니다. 이로 인해 프론트엔드 비즈니스 로직과 뷰(View) 단의 코드가 훨씬 가벼워졌습니다.

### 👍 백엔드 응답 컨벤션 파편화(Edge Case) 방어

```typescript
const resultJson = data.resultJson ?? data.result_json;
const subAnalysisId = data.subAnalysisId ?? data.sub_analysis_id ?? '';
```

- API 서버 혹은 문서나 데이터 구조 변경에 의해, 백엔드로부터 응답되는 JSON 키가 `camelCase`나 `snake_case` 형태로 혼재되어 올 수 있는 불안정한 엣지 케이스를 프론트엔드 단에서 강력한 방어 로직으로 구축한 점이 매우 모범적입니다. UI 로직에서 발생할 수 있는 잠재적인 `undefined` 크러시를 효과적으로 원천 차단했습니다.

### 👍 명확하고 풍부한 단위별 로깅 (Observability)

```typescript
console.log('fetchSubAnalysisDetail success:', {
  subAnalysisId: subAnalysisDetail.subAnalysisId,
  // ...
  hasPresignedUrl: Boolean(subAnalysisDetail.presignedUrl),
});
```

- API가 떨어뜨리는 응답의 거대한 구조(shape) 전체를 화면에 무작정 찍는 것이 아니라, 디버깅 시 정말 확인해야 하는 필수 필드 존재 여부(Boolean)와 길이 등을 예쁘게 스키마화하여 출력하도록 구성하여, 이슈 추적을 매우 쉽게 만든 점이 좋습니다.

---

## 2. 개선 및 고민해볼 점 (Recommendations)

### 💡 API 네이밍 컨벤션 백엔드 협의 안건 (Long-term)

- 현재 코드 단에서 `data.resultJson ?? data.result_json` 처럼 방어 로직을 촘촘히 짠 점은 매우 좋지만, 이런 코드가 쌓일수록 프론트엔드 코드의 복잡도(보일러플레이트)가 올라갑니다.
- 추후 시간이 되실 때 **백엔드 팀과 협의하여 API 통신의 기본 JSON 키 포맷을 `camelCase` 혹은 `snake_case` 둘 중 하나로 완전히 통일**해달라고 요청(Contract 정의)하시는 것을 권장합니다. 그러면 향후 이 방어 코드들을 깔끔하게 드러낼 수 있습니다.

### 💡 배포 시 `console.log` 분기 처리 또는 제거

(이전 리뷰에서도 언급되었던 내용과 동일합니다)

- API 응답이 빈번하고 로그 덩치가 크다면 운영 환경에서 브라우저/디바이스의 메모리를 잡고 있거나, 민감할 수 있는 데이터 구조가 사용자 측에 노출될 수 있습니다.
- 프로덕션(릴리즈) 배포 전에는 이러한 콘솔 로그들을 `if (__DEV__)`로 감싸서 개발 빌드에서만 동작하게 하거나, 추후 삭제해 주시면 완벽합니다.

---

# `utils/serveTimeline.ts` 코드 리뷰

마지막으로 주신 타임라인 관련 유틸리티 함수(`serveTimeline.ts`)들에 대한 코드 리뷰입니다.

## 1. 긍정적인 변화 (Good Points)

### 👍 `Type Guard`를 활용한 타입 안전성 확보

```typescript
export function isPhaseKey(value: string): value is PhaseKey {
  return value === 'toss' || value === 'backswing' || value === 'finish';
}
```

- API에서 넘어오는 단순 `string` 타입의 데이터를 프론트엔드에서 엄격하게 관리하는 `PhaseKey` 타입으로 단언(Type Assertion)할 때 강제로 `as PhaseKey`를 쓰지 않고, 명시적인 타입 가드(Type Guard) 함수를 만들어 파싱 과정의 안정성을 크게 높였습니다.

### 👍 정돈된 상수 오더링 (Array.map 기반)

```typescript
const SERVE_PHASE_ORDER: PhaseKey[] = ['toss', 'backswing', 'finish'];

function getOrderedServePhases(phases: AnalysisPhaseDto[]): ... {
  return SERVE_PHASE_ORDER.map((key) => phases.find((phase) => phase.name === key))
}
```

- UI에 표현되어야 하는 Phase 순서를 하드코딩된 로직이 아니라 `SERVE_PHASE_ORDER`라는 배열로 분리하여 선언적으로 관리한 점이 훌륭합니다. 추후 테니스 서브 외에 다른 스포츠나 다른 순서의 페이즈가 추가되더라도 쉽게 확장할 수 있는 구조입니다.

### 👍 철저한 `Zero-Division` 방어 코드

```typescript
  if (totalDuration <= 0) { ... }
  if (!videoDurationSec || videoDurationSec <= 0) { ... }
```

- 비율을 구하거나(`getServePhaseRatios`), 타임라인 시간을 변환시킬 때(`mapVideoTimeToTimelineTimeSec`) 분모로 들어가는 값(`totalDuration`, `videoDurationSec` 등)이 `0`이 되거나 비정상적인 값일 경우 `Infinity`나 `NaN`이 반환되어 UI가 깨지는 것을 여러 곳에서 꼼꼼히 방어했습니다. 견고한 유틸 함수 작성의 정석입니다.

---

## 2. 개선 및 고민해볼 점 (Recommendations)

### 💡 `Array.prototype.find` 반복 호출 (성능 최적화 가능성)

```typescript
function getOrderedServePhases(phases: AnalysisPhaseDto[]): AnalysisPhaseDto[] {
  return SERVE_PHASE_ORDER.map((key) => phases.find((phase) => phase.name === key))...
}
```

- 현재 `phases`의 길이가 매우 짧다면(통상 3~4개) 성능에 전혀 무리가 없지만, 만약 `phases` 데이터가 엄청 많아진다면 매 map 마다 `.find` (O(N) 탐색)를 수행하게 됩니다.
- 데이터가 커질 가능성이 있다면 미리 `Map`이나 `Object`로 인덱싱(O(1))해 두고 꺼내어 쓰는 방식으로 고도화해 보는 것도 고려할 수 있습니다. (현재 스펙에서는 오버엔지니어링일 수 있으므로 참고만 해주세요.)

### 💡 `getCurrentServePhaseFromPhases` 의 반환 로직 일관성

```typescript
export function getCurrentServePhaseFromPhases(...) {
  ...
  return 'toss'; // <-- 매칭 데이터가 없거나, 에러 케이스 시 fallback
}
```

- 현재 시간에 맞는 Phase가 없을 경우, 기본값(Fallback)으로 특정 도메인의 텍스트인 `'toss'`가 하드코딩되어 강제로 반환되고 있습니다. 이 함수가 '테니스 서브용'이라는 컨텍스트에는 맞지만, 추후 범용적인 타임라인 유틸리티로 확장하기 위해서는 기본 반환값을 `null` 혹은 `PhaseKey[0]`(첫 번째 상수) 등으로 처리하여 호출하는 쪽에서 에러 핸들링을 위임받는 방식이 구조적으로 더 깔끔할 수 있습니다.

---

# `VideoAreaSection.tsx` 코드 리뷰

## 1. 긍정적인 변화 (Good Points)

### 👍 `surfaceType` 명시를 통한 안드로이드 렌더링 버그 해결

```tsx
<VideoView
  style={styles.video}
  surfaceType="textureView" // <-- Here
/>
```

- 안드로이드 환경에서 기본 `surfaceView` 위에 3D 오버레이(`AvatarOverlay`)나 다른 그래픽 요소가 겹쳐질 때 동영상 프레임이 아예 안 그려지는 고질적인 버그가 있는데, 이를 `textureView`로 명시해주어 선제적으로 렌더링 이슈를 방어해 준 점이 매우 훌륭합니다.

### 👍 정교해진 시간 정규화(Normalization) 및 분리된 훅/유틸 구조

```typescript
const syncedTimelineTime = useMemo(
  () => {
    /* ... */
    return mapVideoTimeToTimelineTimeSec(currentTime, videoDurationSec, timelineDurationMs);
  },
  [
    /* ... */
  ],
);
```

- 비디오의 "총 길이"와 분석 데이터의 "타임라인 시간"이 완벽하게 일치하지 않을 수 있다는 엣지 케이스를 고려하여 `mapVideoTimeToTimelineTimeSec` 와 같은 유틸 함수로 스케일을 "정규화"한 발상이 돋보입니다.
- 또한 이처럼 무겁고 복잡한 유틸성 로직들을 컴포넌트 내부에 두지 않고 `utils/serveTimeline` 같은 외부 파일로 잘 분리(Separation of Concerns)한 점도 모범적입니다.

### 👍 안전한 `useEffect` 클린업(의도치 않은 타이머 실행 방지)

```typescript
useEffect(() => {
  return () => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
  };
}, []);
```

- 컴포넌트가 언마운트(화면이 꺼지거나 이동됨)될 때, 아직 실행되지 않은 `setTimeout`이 뒤늦게 동작하여 React 상태(`setShowIndicator`)를 업데이트하려다 발생하는 메모리 누수(Memory Leak) 경고를 깔끔하게 잘 차단했습니다.

---

## 2. 개선 및 고민해볼 점 (Recommendations)

### 💡 `useVideoPlayer` 내부 이벤트 루프와 `currentTime` 갱신 빈도 최적화

```typescript
useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
  setCurrentTime(nextCurrentTime);
  onTimeUpdate?.(nextCurrentTime);
});
...
videoPlayer.timeUpdateEventInterval = 0.1;
```

- 비디오의 이벤트 인터벌을 `0.1`(초당 10번)로 설정해 두었으므로 `timeUpdate` 이벤트가 굉장히 자주 트리거됩니다.
- 이때마다 `setCurrentTime(nextCurrentTime)`으로 `VideoAreaSection` 전체 컴포넌트를 리렌더링 시키게 되는데, 이것이 화면 내의 과도한 연산(특히 여러 `useMemo` 계산 등)을 유발하여 프레임 드랍이 생기지는 않는지 한 번 체크가 필요해 보입니다. (가능하다면 앞선 리뷰에서 언급되었듯, 렌더링을 억제하면서 위치값만 참조하는 `useRef` + `requestAnimationFrame` 같은 루프 방식으로 전환하는 것을 권장합니다.)

### 💡 불필요한 이벤트 버블링 혹은 중복 제어 방지

```typescript
const handlePress = () => {
  /* ... 부모 쪽에 onTogglePlay() 전달 ... */
};
const handlePressPhase = (phase: PhaseKey) => {
  /* ... 비디오 seek 제어 ... */
};
```

- 전체 오버레이 터치(`handlePress`) 시에 재생/일시정지를 토글하도록 되어있습니다.
- 그 아래 `ServePhaseTimeline` 버튼 탭을 터치할 때 이벤트가 상위 오버레이까지 버블링(전파)되어 의도치 않은 비디오 멈춤 현상(재생 중일 때 누르면 특정 구간으로 이동함과 동시에 비디오가 멈춤)이 발생하지 않는지 확인이 필요합니다. 만약 겹쳐있다면 하위 컴포넌트의 터치 핸들러에서 알맞게 이벤트를 중지시키는 로직 구조가 더 안전할 수 있습니다.
