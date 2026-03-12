# 🔌 백엔드 연동 원상복구 가이드 (로컬 UI 테스트 종료)

이 문서는 `local_ui_test_guide.md`를 참고하여 로컬 테스트용으로 임시 작성(주석 및 우회)했던 코드들을 다시 **원래 상태(백엔드 서버 API와 정상 통신하는 상태)**로 되돌리기 위해 작성된 상세 가이드입니다.

아래 가이드에 따라 주석을 단축키(`Ctrl + /` 또는 `Cmd + /`)로 해제하시고, 로컬 테스트용 코드를 지워주시면 됩니다.

---

## 1. `src/app/analysis/[id].tsx` (API 호출 되살리기)

가장 핵심이 되는 파일입니다. 백엔드에서 비디오 URL과 분석 결과(JSON)를 다시 정상적으로 받아오도록 주석을 풉니다.

**[수정 방법]**

```tsx
// ----------------------------------------------------------------------------------
// ❌ 1. 아래 로컬 테스트용(더미 데이터) 코드를 찾아서 지우거나 주석 처리하세요.
// ----------------------------------------------------------------------------------
/* (이 부분을 지우세요)
setVideoUrl(require('../../../assets/video/yellow.mp4') as any); 
setRequiredHeaders({});
setPhases([]);
*/

// ----------------------------------------------------------------------------------
// ✅ 2. 아래 API 호출 코드를 찾아서 주석을 해제(Uncomment) 하세요.
// ----------------------------------------------------------------------------------
const [videoResult, analysisResult] = await Promise.all([
  fetchVideoDownloadUrl(analysisId),
  fetchAnalysisDetail(analysisId),
]);

setVideoUrl(videoResult.presignedUrl);
setRequiredHeaders(videoResult.requiredHeaders);
setPhases(analysisResult.phases);
// ----------------------------------------------------------------------------------
```

---

## 2. `src/components/analysis/VideoAreaSection.tsx` (비디오 URL 객체 타입 복구)

로컬 `require(...)` 파일을 `expo-video` 플레이어에 밀어 넣기 위해 달아두었던 타입 검사 분기(`typeof videoUrl === 'string'`)를 제거하고 원래 코드로 되돌립니다.

**[수정 방법]**

```tsx
// src/components/analysis/VideoAreaSection.tsx 내부

// ----------------------------------------------------------------------------------
// ❌ 1. 로컬 테스트를 위해 수정했던 이 부분을 지우세요.
// ----------------------------------------------------------------------------------
/* (이 부분을 지우세요)
const player = useVideoPlayer(
  videoUrl
    ? (typeof videoUrl === 'string' 
        ? { uri: videoUrl, headers: requiredHeaders } 
        : videoUrl)
    : null,
...
*/

// ----------------------------------------------------------------------------------
// ✅ 2. 원래 형태였던 이 코드로 덮어쓰기(되돌리기) 하세요.
// ----------------------------------------------------------------------------------
const player = useVideoPlayer(
  videoUrl ? { uri: videoUrl, headers: requiredHeaders } : null,
  (videoPlayer) => {
    videoPlayer.loop = true;
    videoPlayer.timeUpdateEventInterval = 0.1;
  },
);
// ----------------------------------------------------------------------------------
```

---

## 3. `src/components/analysis/AvatarOverlay.tsx` (선택 사항)

이 파일의 경우, 우리가 추가했던 **방어막 코드(Null 체크 및 `MOTION_DATA?.pose_2d?.frames` 탐색)**는 로컬 테스트뿐만 아니라 백엔드에서 넘어오는 실제 데이터가 비어있거나 이상한 형식일 때 앱이 터지는 것(Red Screen)을 막아주는 안전장치 역할을 합니다.

**따라서 이 파일은 원래대로 되돌리지 않고, 수정된 안전한 코드를 그대로 유지하는 것을 강력히 권장합니다.**

```tsx
// (이 코드는 백엔드 통신 시에도 유효하고 안전하므로 지우지 말고 그대로 두는 것을 권장합니다.)

const motionArray = Array.isArray(MOTION_DATA)
  ? MOTION_DATA
  : MOTION_DATA?.pose_2d?.frames || MOTION_DATA?.data || MOTION_DATA?.default || [];

if (!motionArray || motionArray.length === 0) {
  console.warn('AvatarOverlay: 모션 데이터가 없습니다. 렌더링을 대기합니다.');
  return;
}
```

---

## 🚀 복구 완료 확인

위 코드 수정을 완료하셨다면 터미널에서 아래 명령어로 앱을 재실행합니다.

`npx expo start -c` (캐시를 지우고 깔끔하게 재실행)

만약 이 가이드대로 수정한 직후 `사용자 등록 실패: [AxiosError: Network Error]` 같은 빨간 줄 에러가 터미널에 뜬다면,

1. 백엔드 서버(`localhost:8080`)가 실제로 무사히 켜져 있는지 확인
2. 켜져 있다면, `.env` 파일의 `EXPO_PUBLIC_API_BASE_URL` 값이 현재 내 컴퓨터 IP나 `http://10.0.2.2:8080` (안드로이드 에뮬레이터의 경우) 등으로 올바르게 설정되어 있는지 체크해주시면 됩니다.
