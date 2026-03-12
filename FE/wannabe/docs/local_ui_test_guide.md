# 🛠️ 백엔드 연동 전 임시 UI 테스트 (API 우회 가이드)

백엔드 서버(`localhost:8080`)가 아직 준비되지 않은 상태에서, UI와 Skia 렌더링 애니메이션만 단독으로 테스트하기 위해 잠시 주석 처리하고 우회해야 할 코드들을 정리한 가이드입니다. 

에러 창(`TypeError: Cannot read property 'time_sec' of undefined`)은 JSON 데이터 형식이 배열이 아니거나 비어있을 때 발생하는 에러이며, 비디오 로딩 에러로 인해 정상적인 재생루프가 안돌아가기 때문에 발생하기도 합니다. 이를 모두 잡기 위한 임시 수정 방안입니다.

---

## 1. `src/app/analysis/[id].tsx` (API 호출 우회 및 로컬 비디오 띄우기)

`try-catch` 내부의 백엔드 통신(API) 부분을 주석 처리하고, 임시로 로컬 비디오 파일과 빈 단계를 설정합니다.

```tsx
// 1. (수정 전) 기존 API 호출 코드 (주석 처리 하세요)
/*
const [videoResult, analysisResult] = await Promise.all([
  fetchVideoDownloadUrl(analysisId),
  fetchAnalysisDetail(analysisId),
]);

setVideoUrl(videoResult.presignedUrl);
setRequiredHeaders(videoResult.requiredHeaders);
setPhases(analysisResult.phases);
*/

// 2. (수정 후) 아래의 "더미 데이터 삽입 코드"를 대신 입력하세요
// (주의: require 경로는 프로젝트의 실제 비디오 에셋 경로에 맞게 맞춰주세요)
// expo-video는 로컬 asset도 지원하므로 임시 통과가 가능합니다.

setVideoUrl(require('../../../assets/video/yellow.mp4') as any); // 로컬 비디오로 강제 지정
setRequiredHeaders({});
setPhases([]); // 페이즈(단계)는 빈 배열로 임시 우회
```

*(참고)*: 만약 TS 에러가 난다면 `videoUrl`상태 타입을 `useState<any>(null)`로 임시 변경할 수 있습니다.

---

## 2. `src/components/analysis/AvatarOverlay.tsx` (`time_sec` 에러 방지)

`TypeError: Cannot read property 'time_sec' of undefined` 에러는 `MOTION_DATA`가 제대로 된 배열(Array) 형태로 불러와지지 않았을 때 길이를 찾지 못해 터지는 에러입니다. 이를 방어하기 위해 예외 처리를 강화합니다.

```tsx
// 기존 코드:
// if (!MOTION_DATA || MOTION_DATA.length === 0) return;

// 0.변경할 코드 (에러 방어 로직 강화):
// 1. 배열인지 명확히 확인
// 2. 내부 구조가 { data: [...] } 처럼 감싸져있는 JSON일 경우를 대비해 실제 배열을 타겟팅
const motionArray = Array.isArray(MOTION_DATA) 
  ? MOTION_DATA 
  : (MOTION_DATA?.data || MOTION_DATA?.default || []);

if (!motionArray || motionArray.length === 0) {
  console.warn("AvatarOverlay: 모션 데이터가 없습니다. 렌더링을 중단합니다.");
  return null; // 데이터가 없을때 그려지면 안됨 (TypeError 방어!)
}

// 이후 로직에서는 MOTION_DATA 대신 motionArray 를 사용합니다.
const totalTime = motionArray[motionArray.length - 1].time_sec;
let elapsed = currentTime % totalTime; 

// ... 이 아래부터 나오는 MOTION_DATA 도 전부 motionArray 로 교체해주시면 됩니다.
```

---

## 3. `src/components/analysis/VideoAreaSection.tsx` (로컬 비디오 호환)

가장 상위(`[id].tsx`)에서 넘기는 임시 로컬 비디오 source(`require(...)`)를 `expo-video` 플레이어가 그대로 먹을 수 있도록 `uri` 분기 처리를 살짝만 더해줍니다.

```tsx
// 기존 코드:
/*
const player = useVideoPlayer(
  videoUrl
    ? { uri: videoUrl, headers: requiredHeaders }
    : null,
  ...
);
*/

// 변경할 코드 (로컬 require 호환 추가):
const player = useVideoPlayer(
  videoUrl
    ? (typeof videoUrl === 'string' 
        ? { uri: videoUrl, headers: requiredHeaders } 
        : videoUrl) // require(...) 로 넘긴 객체는 그대로 통과
    : null,
  (videoPlayer) => {
    videoPlayer.loop = true;
    videoPlayer.timeUpdateEventInterval = 0.1;
  }
);
```

위 3가지 항목을 임시로 주석 & 수정하시면 백엔드 서버가 내려가 있어도(Localhost:8080 연결 실패), 모바일 단말기 안에서 로컬 비디오 영상 + Skia 실루엣 애니메이션 렌더링 로직의 UI 싱크 테스트가 가능해집니다. 백엔드가 복구되면 주석을 풀고 원래 코드로 돌아가시면 됩니다!
