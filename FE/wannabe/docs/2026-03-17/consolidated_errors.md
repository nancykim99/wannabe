# Consolidated Error Logs

## File: backend_connection_issue.md

Date: 2026-03-17

# 화면 출력 후 백엔드(API) 연결이 안 되는 원인 분석

현재 병합(Merge)된 후 화면은 정상적으로 출력되지만, 백엔드(`http://70.12.246.92:8080`)와의 데이터 연결이 실패하는 원인을 정상 접속되던 이전 코드(`c:\Users\SSAFY\Desktop\0312\wannabe`)와 비교하여 정리한 내용입니다.

## 🔍 원인 요약: API 기본 주소(Base URL) 중복 문제

Swagger 주소 기준 백엔드 서버는 `http://70.12.246.92:8080`에서 동작 중입니다.
하지만 병합 후 `.env` 파일과 내부 API 엔드포인트 코드가 맞지 않아, 실제 API 요청 시 **/api/v1 경로가 두 번 중복해서 들어가는 문제**가 생겼습니다.

이로 인해 백엔드는 존재하지 않는 경로(`http://70.12.246.92:8080/api/v1/api/v1/...`)로 요청을 받게 되어 연결 실패(404 Not Found 등)가 발생합니다.

---

## 🛠️ 상세 분석

### 1. 이전 버전 (정상 작동)

정상적으로 연결되던 `c:\Users\SSAFY\Desktop\0312\wannabe`의 코드를 확인해보면 아래와 같이 올바르게 맵핑되어 있었습니다.

- **`.env` 설정**: `EXPO_PUBLIC_API_BASE_URL=http://70.12.246.92:8080`
- **API 호출 (예시)**: `client.get('/api/v1/analyses/...');`
- **👉 실제 전송되는 주소**: `http://70.12.246.92:8080/api/v1/analyses/...` (정상 작동)

### 2. 현재 버전 (에러 발생)

현재 작업 중인 `c:\Users\SSAFY\Desktop\0312\S14P21A405\FE\wannabe` 환경의 코드는 다음과 같이 변경되어 있습니다.

- **변경된 `.env` 설정**: `EXPO_PUBLIC_API_BASE_URL=http://70.12.246.92:8080/api/v1`
- **API 호출 (동일함)**: `client.get('/api/v1/analyses/...');`
- **👉 실제 전송되는 주소**: `http://70.12.246.92:8080/api/v1/api/v1/analyses/...` ❌ **(오류)**

---

## 💡 해결 방법 (택 1)

위 문제를 해결하기 위해서는 두 가지 방법 중 하나를 선택하여 코드를 일치시켜야 합니다.

**방법 A) `.env` 파일 수정 (가장 권장되며 간단한 방법)**
`.env` 파일에서 끝에 붙은 `/api/v1`을 제거하여 이전과 동일하게 수정합니다.

```env
# 수정 전
EXPO_PUBLIC_API_BASE_URL=http://70.12.246.92:8080/api/v1

# 수정 후
EXPO_PUBLIC_API_BASE_URL=http://70.12.246.92:8080
```

**방법 B) 모든 API 엔드포인트의 호출 경로 수정**
`.env` 파일을 그대로 유지하고 싶다면, 모든 API 호출 파일(`src/services/api/*.ts`)에서 `/api/v1` 부분을 삭제합니다.

```typescript
// 수정 전 (src/services/api/analysis.ts 등)
client.get(`/api/v1/analyses/${analysisId}`);

// 수정 후
client.get(`/analyses/${analysisId}`);
```

빠르고 안전한 해결을 위해 **방법 A**를 적용하여 `.env` 파일을 이전처럼 되돌린 후 앱을 다시 빌드(`npx expo start --clear` 등)하는 것을 추천합니다.

---

## 🔍 추가 원인 요약: 403 Forbidden 에러 (분석 상세 페이지)

터미널 로그에 나타난 `loadAnalysisPageData error: [AxiosError: Request failed with status code 403]` 에러는 분석 상세 조회(`src/app/analysis/[id].tsx`) 시 발생하는 권한(Forbidden) 에러입니다.

이는 프론트엔드에서 API 통신 시 백엔드에 보내는 **사용자 식별자(UUID)가 유효하지 않거나 등록되지 않아 발생하는 문제입니다.**

### 🛠️ 상세 분석

현재 병합된 코드에는 **"디바이스 UUID 생성 및 서버 등록([FE-67])"** 기능이 추가되었습니다. 이로 인해 앱 실행 시 로컬에 저장된 UUID를 읽어와 서버에 등록(User Init API)하고, 모든 API 요청 시 `X-User-Id` 헤더에 해당 UUID를 실어 보내도록 `axios client` 인터셉터가 구성되어 있습니다.

그러나 `src/app/analysis/[id].tsx` 파일을 확인해 보면 다음과 같이 옛날 테스트용 식별자가 **하드코딩(Hardcoding)** 되어 있습니다.

```typescript
// 현재 백엔드 테스트에 사용하는 고정 식별자
const STATIC_USER_ID = 'eb3246ac-9747-4216-b5cb-103231611cca';
const STATIC_SUB_ANALYSIS_ID = 'dddddddd-0000-0000-0000-000000000001';
```

로그에 출력된 올바른 현재 사용자의 UUID는 `7bf8ba84-699e-41b0-94c1-21b9417e48d2` (정상 등록됨)인데, 막상 분석 데이터는 존재하지도 않거나 권한이 없는 `eb3246ac-9747-4216-b5cb-103231611cca` 아이디로 요청하고 있어 백엔드에서 403 에러로 요청을 거부하는 것입니다.

### 💡 해결 방법 (택 1)

현재 테스트 목적으로 `STATIC_USER_ID`(`eb3246ac...`)가 **반드시 백엔드와 연결되게 하려면**, 두 가지 방식 중 하나를 직접 코드에 적용하셔야 합니다. (원하시는 방식을 선택해 수정하세요.)

#### 방법 A: API 인터셉터가 지정된 헤더를 덮어쓰지 못하게 방어하기 (권장)

현재 `src/services/api/client.ts`의 request interceptor는 컴포넌트에서 무엇을 보내든 무조건 기기 로컬 UUID(`getUserId()`)로 덮어쓰고 있습니다. 이를 **"이미 `X-User-Id`가 세팅되어 있다면 덮어쓰지 않도록"** 변경합니다.

```typescript
// 대상 파일: src/services/api/client.ts

client.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    const userId = await getUserId();

    // 수정됨: 이미 컴포넌트에서 강제로 셋업한 헤더가 없을 때만 userId를 추가
    if (userId && !config.headers.has('X-User-Id')) {
      config.headers.set('X-User-Id', userId);
    }

    return config;
  },
  // ...
);
```

이렇게 수정하면 `[id].tsx`에서 옵션으로 넘긴 `{ headers: { 'X-User-Id': STATIC_USER_ID } }` 가 무시되지 않고 100% 백엔드로 전달됩니다.

#### 방법 B: 임시로 `getUserId()` 유틸리티 함수 로직 자체를 고정하기 (테스트 전용)

`src/utils/userId.ts` 파일에서 UUID를 불러오는 로직을 잠시 막고, 무조건 `STATIC_USER_ID` 값을 리턴하도록 강제합니다. 이렇게 하면 앱 전체의 모든 API 통신이 해당 유저로 고정됩니다.

```typescript
// 대상 파일: src/utils/userId.ts

export async function getUserId(): Promise<string | null> {
  // 원래 로직 주석 처리
  // return AsyncStorage.getItem(USER_ID_KEY);

  // 테스트용 고정 식별자로 강제 반환
  return 'eb3246ac-9747-4216-b5cb-103231611cca';
}
```

> **참고**: 향후 실제 운영/배포 시점에는 방법 B와 같은 하드코딩된 로직은 제거되고, 앞서 언급한 것처럼 찐 유저의 UUID(`7bf8ba84...`)로 동적 호출되도록 `[id].tsx`의 `STATIC` 변수들을 모두 정리해주어야 합니다.

---

## File: backend_reconnection_guide.md

Date: 2026-03-12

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

---

## File: error_log.md

Date: 2026-03-12

# 로컬 UI 테스트 실행 오류 로그 & 해결 리포트

**문서 작성 일시**: 2026년 3월 12일 13:26
이 문서는 백엔드 연동을 우회하고 로컬 빌드로 UI 테스트를 시도했을 때 발생(재발)하는 원인을 상세히 기록한 에러 분석 로그입니다.

---

## 🛑 [오류 1] `TypeError: Cannot read property 'time_sec' of undefined`

- **최초 발생 및 확인 시간**: 2026-03-12 13:26:09
- **발생 위치**: `src/components/analysis/AvatarOverlay.tsx` (useEffect 내부)

### 🔍 오류 발생 상세 원인

현재 단말기 실행 시 나타나는 레드스크린(Crash)의 주범은 `AvatarOverlay.tsx`에서 모션 데이터 JSON 배열의 길이를 읽을 때 발생하는 **배열 참조 오류**입니다.

1. 이전 [UI 테스트 우회 가이드]에서 JSON 파싱 에러 방어로직을 작성해드렸을 때, `motionArray`가 비어있을 경우 렌더링을 조기 종료시키는 **방어막 코드(`if (!motionArray || motionArray.length === 0) return;`)가 실제 코드 반영 과정에서 누락**되었습니다.
2. 기존에 임시로 막아두었던 주석 (`//if (!MOTION_DATA || MOTION_DATA.length === 0) return;`) 마저 제거 및 주석 처리 되었습니다.
3. 앱이 처음 켜질 때 혹은 모종의 이유로 로컬 JSON 파일이 잠시 빈 배열(`[]`)로 평가되는 순간이 발생합니다.
4. 방어막이 없기 때문에 코드는 `motionArray.length - 1` (즉, `0 - 1 = -1`) 인덱스를 계산해버립니다.
5. `motionArray[-1]` 은 자바스크립트에서 존재하지 않으므로 `undefined`를 반환하며, 곧바로 `undefined.time_sec`을 참조하려다 앱이 치명적인 에러를 뿜으며 강제 종료됩니다.

### 💡 해결 방안

`src/components/analysis/AvatarOverlay.tsx` 파일 내부에 누락된 `if ~ return` 방어막 코드를 딱 4줄만 추가해주시면 즉시 해결됩니다.

**[수정해야 할 위치]**

```tsx
// src/components/analysis/AvatarOverlay.tsx (수정 가이드)

const motionArray = Array.isArray(MOTION_DATA)
  ? MOTION_DATA
  : MOTION_DATA?.data || MOTION_DATA?.default || [];

// -------------------------------------------------------------
// 👇 이 부분(아래 4줄)이 누락되어 에러가 났습니다. 반드시 추가해주세요! 👇
if (!motionArray || motionArray.length === 0) {
  console.warn('AvatarOverlay: 모션 데이터가 없습니다. 렌더링을 대기합니다.');
  return;
}
// -------------------------------------------------------------

// 이 아래부터는 문제없이 안전하게 실행됩니다.
const totalTime = motionArray[motionArray.length - 1].time_sec;
let elapsed = currentTime % totalTime;
// ...
```

위의 방어막 코드를 삽입한 뒤, 터미널에서 `r`키를 눌러 앱을 리로드(Reload) 하시면 에러 없이 노란색 로컬 비디오 위에서 부드럽게 돌아가는 Skia 아바타를 확인하실 수 있을 것입니다.

---

## 🚸 [오류 2] `AvatarOverlay: 모션 데이터가 없습니다. 렌더링을 대기합니다.` (경고 무한 루프)

- **최초 발생 및 확인 시간**: 2026-03-12 13:30:30
- **발생 위치**: `src/components/analysis/AvatarOverlay.tsx` (콘솔 경고창)

### 🔍 경고 발생 상세 원인

앱이 더 이상 죽지는 않지만, 화면에 아바타가 그려지지 않고 계속 데이터가 없다고 뜨는 이유는 **불러온 JSON 파일(`02.json`)의 내부 구조가 웹 버전을 만들 때와 다르게 생겼기 때문**입니다.

- 구버전(웹 `skia` 프로젝트): JSON 파일 자체가 바로 뼈대 배열(`[ {frame:0...}, {frame:1...} ]`)로 시작했습니다.
- 신버전(`wannabe` 프로젝트): 파이썬이나 기타 다른 곳에서 새로 추출된 `02.json` 파일을 열어보면 아래처럼 객체 형태로 한 번 더 깊이 감싸져(Nested) 있습니다.
  ```json
  {
    "timeline": { "fps": 30, ... },
    "pose_2d": {
       "frames": [ /* 👈 우리가 진짜 필요한 랜드마크 배열은 바로 여기 숨어있습니다! */ ]
    }
  }
  ```

즉, 우리가 만든 `AvatarOverlay.tsx`는 맨 겉 포장지만 보고 "배열이 아니네?" 하고 렌더링을 중단(`return`) 해버린 것입니다.

### 💡 해결 방안

`MOTION_DATA`에서 진짜 배열이 숨어있는 경로(`pose_2d.frames`)를 끄집어내도록 **방어 로직의 JSON 탐색 경로를 한 줄만 더 수정**하면 됩니다.

**[수정해야 할 위치]**

```tsx
// src/components/analysis/AvatarOverlay.tsx (수정 가이드)

// -------------------------------------------------------------
// 👇 기존의 배열 탐색 코드를 아래 코드로 과감히 덮어쓰기 해주세요! 👇
const motionArray = Array.isArray(MOTION_DATA)
  ? MOTION_DATA
  : (MOTION_DATA?.pose_2d?.frames || MOTION_DATA?.data || MOTION_DATA?.default || []);
// -------------------------------------------------------------

if (!motionArray || motionArray.length === 0) {
// ... 경고 및 return 코드는 그대로 둡니다 ...
```

위와 같이 `MOTION_DATA?.pose_2d?.frames` 를 탐색 경로에 끼워 넣어 주시면, 겉 포장지를 뜯고 알맹이(frames 배열)를 쏙 빼내서 정상적으로 스키아 아바타를 렌더링하게 됩니다!

---

## 🚫 [오류 3] `사용자 등록 실패: [AxiosError: Network Error]` (실루엣 미출력)

- **최초 발생 및 확인 시간**: 2026-03-12 15:26:51
- **발생 위치**: `npx expo start` 실행 후 터미널 및 단말기 화면

### 🔍 오류 발생 상세 원인

현재 화면에 실루엣(아바타)이 전혀 나오지 않고 터미널에 `[AxiosError: Network Error]`가 뜨는 이유는, **우리가 방금 백엔드 API 통신 코드(가이드의 1번, `Promise.all` 부분)의 주석을 해제하여 작동시켰지만, 실제로 연결할 백엔드 서버(`localhost:8080`)가 켜져 있지 않거나 연결할 수 없는 상태이기 때문**입니다.

과정을 자세히 설명하면 다음과 같습니다:

1. `[id].tsx` 파일에서 `fetchVideoDownloadUrl`, `fetchAnalysisDetail` 함수가 실행되며 백엔드로 네트워크 요청(Axios)을 보냅니다.
2. 하지만 서버가 응답하지 않으므로 네트워크 에러(`Network Error`)가 발생합니다.
3. 데이터를 가져오는 것을 실패했기 때문에 `videoUrl`과 `phases(모션 데이터)` 상태가 비어있게 됩니다.
4. 비디오 URL이 없으므로 영상도 재생되지 않고, 모션 데이터가 없으므로 저희가 만들어둔 방어막 코드(`if (!motionArray || motionArray.length === 0) return;`)에 의해 렌더링이 조기 종료되어 아바타가 그려지지 않는 것입니다.

### 💡 해결 방안

이 에러는 프론트엔드 코드의 결함이 아니라 "백엔드 부재"로 인한 일시적인 현상입니다.

**방법 A. 백엔드 서버 구동 (권장)**
로컬 컴퓨터나 지정된 서버에서 Spring Boot(혹은 해당 백엔드) 서버를 켜서 8080 포트를 열어주시면 에러가 사라지고 영상과 실루엣이 정상적으로 로드됩니다.

- 주의: 에뮬레이터(안드로이드 스튜디오 등)에서 테스트하실 경우, `localhost` 대신 `.env` 파일의 API 주소를 `http://10.0.2.2:8080` 으로 변경해야 로컬 백엔드망에 접근할 수 있습니다.

**방법 B. 다시 로컬 UI 테스트 모드로 전환**
만약 지금 당장 백엔드를 켤 수 없는 상황이라면, 다시 `docs/local_ui_test_guide.md` 파일 가이드에 적힌 내용대로 API 통신 코드를 ❌주석 처리 하시고 ➡️ 임시 더미 데이터(`require('yellow.mp4')` 활용)를 삽입하시면 다시 로컬 환경에서 단독으로 테스트가 가능합니다.

---

## 🦠 [오류 4] 테니스장 바닥에 미세한 파란색 조각(점)만 둥둥 떠다니는 현상

- **최초 발생 및 확인 시간**: 2026-03-12 15:40:18
- **발생 위치**: `src/components/analysis/NeonSkeletonSkia.tsx` (스케일 수식 오류)

### 🔍 오류 발생 상세 원인

첨부해주신 스크린샷 우측 하단을 보면, 사람이 아니라 아주 작은 파란색 삼각형(조각) 하나만 떠 있습니다. 놀랍게도 저 작은 점 하나가 **아바타 뼈대 전체가 구겨져서 뭉쳐있는 모습**입니다!

이 현상은 이전 가이드(`avatar_scaling_plan.md`)의 코드를 복사해서 붙여넣고 수정하실 때, **`width` 와 `height` 를 곱해주어야 할 자리에 실수로 `SCALE`을 덮어씌워버렸기 때문에 발생**했습니다.

- 제공해드린 공식: `((-rootRawX / 4 + 0.5) * width) * SCALE` (화면 길이에 비례해서 넓힌 다음 스케일 증폭)
- 현재 작성하신 코드: `(-rootRawX / 4 + 0.5) * SCALE` (`width`가 통째로 날아감)

원래 `(-lm.x / 4 + 0.5)`의 결과값은 0.3 ~ 0.7 사이의 아주 작은 소수점입니다. 여기에 스마트폰 가로 픽셀(예: `400`)을 곱해서 스크린 위로 펼쳐야 하는데, 이를 날려버리고 고작 `1.5`(SCALE)만 곱하게 되니 **아바타의 머리부터 발끝까지 모든 x, y 좌표가 모바일 화면의 0픽셀 ~ 1.5픽셀 사이의 한 점으로 모두 구겨져버린 것**입니다.

### 💡 해결 방안

`NeonSkeletonSkia.tsx` 파일 내에서 좌표를 계산하는 `rootScreenX, Y` 와 `rawScreenX, Y` 변수에 날아간 `width`와 `height`를 다시 곱해주시면 마법처럼 아바타 전체가 다시 거대한 스키아 아바타로 활짝 펼쳐질 것입니다. 괄호 치는 것을 잊지 마세요!

**[수정해야 할 위치]**

```tsx
// src/components/analysis/NeonSkeletonSkia.tsx

// -------------------------------------------------------------
// ❌ 현재 작성된 잘못된 코드 (모든 관절이 1.5픽셀 안에 뭉침)
// const rootScreenX = (-rootRawX / 4 + 0.5) * SCALE;
// const rootScreenY = (-rootRawY / 4 + 0.5) * SCALE;
// ...
// const rawScreenX = (-lm.x / 4 + 0.5) * SCALE;
// const rawScreenY = (-lm.y / 4 + 0.5) * SCALE;
// -------------------------------------------------------------

// -------------------------------------------------------------
// 👇 아래처럼 width와 height를 꼭 다시 넣어주세요! 👇
// -------------------------------------------------------------

// 2. 화면에 투영했을 때의 원래 골반 좌표
const rootScreenX = (-rootRawX / 4 + 0.5) * width * SCALE;
const rootScreenY = (-rootRawY / 4 + 0.5) * height * SCALE;

const targetX = width * 0.75;
const targetY = height * 0.6;

const offsetX = targetX - rootScreenX;
const offsetY = targetY - rootScreenY;

// 5. 모든 관절을 타겟 위치로 끌어당기는 mapToScreen 함수 새롭게 정의
const mapToScreen = (lm: Landmark): Pt => {
  const rawScreenX = (-lm.x / 4 + 0.5) * width * SCALE;
  const rawScreenY = (-lm.y / 4 + 0.5) * height * SCALE;

  return {
    x: rawScreenX + offsetX,
    y: rawScreenY + offsetY,
    z: lm.z,
  };
};
```

위와 같이 `width`와 `height`를 다시 복구해주시면 뭉쳐있던 파란색 점이 다시 거대한 스키아 아바타로 활짝 펼쳐질 것입니다!

---

## ❌ [오류 5] `npm error could not determine executable to run` (Expo 실행 오류)

- **최초 발생 및 확인 시간**: 2026-03-12 17:01 (npx start expo 오타)
- **발생 위치**: 터미널 (명령어 입력 창)

### 🔍 오류 발생 상세 원인

터미널에서 Expo 프로젝트를 실행할 때, 앱 구동 명령어를 `npx start expo`라고 **반대로(순서를 섞어서) 타이핑했기 때문에 발생하는 npm 기본 에러**입니다.
NPM(Node Package Manager)은 `start`라는 이름의 커스텀 실행 패키지를 찾으려고 시도하다가 실패하여 해당 에러 로그를 출력한 것입니다.

### 💡 해결 방안

어순을 바로잡아 `expo` 패키지의 `start` 스크립트를 실행하도록 터미널에 다시 정확히 입력해 주시면 됩니다.

**[정확한 명령어]**

```bash
npx expo start
```

위 명령어를 입력하시면 정상적으로 메트로 번들러(Metro Bundler)가 켜지고 QR 코드가 나타나게 됩니다!

---

## File: troubleshooting_api_500_error.md

Date: 2026-03-17

cd# TroubleShooting: API 500 Error (Internal Server Error) 분석

## 문제 상황

Expo 앱(`npx expo start`)을 실행했을 때, 다음 두 가지의 Axios 에러가 발생하고 있습니다.

1. `ERROR  사용자 등록 실패: [AxiosError: Request failed with status code 500]` (앱 초기 진입 시 `_layout.tsx`에서 발생)
2. `ERROR  loadAnalysisPageData error: [AxiosError: Request failed with status code 500]` (`analysis/[id].tsx` 페이지 진입 시 발생)

## 원인 분석: 환경 설정(env) 연결 문제가 아닙니다! 🚨

현재 에러는 `.env` 파일과 백엔드가 **연결되지 않아서 발생하는 문제가 아닙니다.**
오히려, 프론트엔드와 백엔드는 **정상적으로 연결(통신)되어 있습니다.**

1. **상태 코드(Status Code) 500의 의미**
   - HTTP 500 코드는 **Internal Server Error(서버 내부 오류)**를 의미합니다.
   - 즉, Expo 앱에서 `http://70.12.246.92:8080/api/v1/...` 주소(env 서버)로 요청을 무사히 보냈고, 백엔드 서버가 요청을 받았으나 **백엔드 서버 내부 로직에서 에러(예외)가 발생하여 처리하지 못하고 500 에러 코드를 반환**한 것입니다.
   - 만약 IP가 틀리거나 서버가 완전히 죽어서 연결조차 불가능했다면 `Network Error`, `Timeout`, 또는 `ECONNREFUSED` 에러가 발생했을 것입니다.

2. **직전의 대규모 백엔드 병합(Merge) 여파**
   - 조금 전에 진행된 `git merge develop`에서 무수히 많은 백엔드 관련 파일(`BE/wannabe/src/...`)과 AI 코드가 병합되었습니다.
   - 이때 기존 프론트엔드에서 찌르던 API 엔드포인트(`POST /api/v1/users`, `GET /api/v1/analyses/...`)와 연결된 **백엔드의 컨트롤러(Controller)나 서비스(Service) 로직, 혹은 DB 스키마에 변동사항이 생기면서 에러(예: NullPointerException 등)가 발생**하고 있을 확률이 매우 높습니다.

## 해결 방법 (Next Step)

프론트엔드 측 파일(.env, tsx 파일 등)은 수정할 필요가 없습니다. **백엔드 팀원과 로깅을 확인해야 합니다.**

1. **백엔드 서버 로그 확인**
   - 프론트엔드가 앱을 켜서 500 에러를 유발하는 시점에, `70.12.246.92` 백엔드 서버(Spring Boot 등)의 콘솔 터미널 로그를 확인해야 합니다.
   - 서버 로그에 어떤 에러 줄(Stack Trace, 예: `NullPointerException`, `SQLSyntaxErrorException` 등)이 찍히는지 확인하여 백엔드 코드를 수정해야 합니다.

2. **API 스펙 변경 확인**
   - `develop` 브랜치 병합 과정에서 Request / Response 양식(DTO)이 변경되었거나, 헤더(`X-User-Id` 등) 요구사항이 추가되었는지 백엔드 팀원과 교차 검증이 필요합니다.

---

## File: troubleshooting_eslint_no_explicit_any.md

Date: 2026-03-17

# TroubleShooting: ESLint `@typescript-eslint/no-explicit-any` 에러 및 `no-unused-vars` 에러 해결 방법

## 문제 상황

이전 가이드를 참고하여 `interface`와 `type`을 추가해주셨으나, 파일 내에 **기존 코드와 혼용**되면서 두 가지 에러가 동시에 발생했습니다.

1. `'MotionImportType' is defined but never used`: 기껏 정의해둔 타입을 실제 변환에 사용하지 않아서 발생한 에러입니다.
2. `Unexpected any. Specify a different type`: 기존의 `as any` 코드가 지워지지 않고 그대로 남아있어서 발생한 에러입니다.

현재 `AvatarOverlay.tsx`의 작성된 코드를 살펴보면 다음과 같이 되어 있습니다.

```typescript
// 가져온 JSON은 배열일 수도 있고, 위 객체 포맷일 수도 있음
type MotionImportType = MotionFrame[] | MotionDataFormat;

// 문제 발생 원인!
// 이전 코드인 'as any'가 그대로 남아있습니다.
const rawMotionData = MOTION_DATA as any;
const motionArray = Array.isArray(rawMotionData)
  ? rawMotionData
  : rawMotionData?.pose_2d?.frames || rawMotionData?.data || rawMotionData?.default || [];
```

## 해결 방법

정의하신 타입이 올바르게 작동하려면 기존 `as any`가 포함된 4줄의 코드를 **완전히 삭제하고** 새로운 코드로 **교체(Replace)**해야 합니다.

`AvatarOverlay.tsx` 파일에서 아래의 삭제할 코드 부분을 찾아 새로운 코드로 완전히 바꿔주세요.

### ❌ 삭제해야 할 기존 코드

```typescript
// 모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const rawMotionData = MOTION_DATA as any;
const motionArray = Array.isArray(rawMotionData)
  ? rawMotionData
  : rawMotionData?.pose_2d?.frames || rawMotionData?.data || rawMotionData?.default || [];
```

### ✅ 추가해야 할 올바른 코드

위 삭제한 자리에 아래 코드를 그대로 복사해서 붙여넣어 주세요. 정의하신 `MotionImportType`을 비로소 사용하게 되며 `any` 에러도 사라집니다.

```typescript
// 모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const rawMotionData = MOTION_DATA as unknown as MotionImportType;

const motionArray: MotionFrame[] = Array.isArray(rawMotionData)
  ? rawMotionData
  : (rawMotionData as MotionDataFormat)?.pose_2d?.frames ||
    (rawMotionData as MotionDataFormat)?.data ||
    (rawMotionData as MotionDataFormat)?.default ||
    [];
```

이와 같이 기존 `as any` 코드를 지우고 타입이 캐스팅된 코드로 교체해주시면 사용하지 않았다는 에러(no-unused-vars)와 any 에러(no-explicit-any)가 동시에 해결됩니다!
(요청하신 대로 소스 코드는 직접 수정하지 않았습니다. 복사-붙여넣기만 해주시면 됩니다.)

---

## File: troubleshooting_git_path_errors.md

Date: 2026-03-17

# Git 경로 에러(pathspec error) 발생 원인 분석

현재 명령어들이 실패한 핵심 원인은 **현재 터미널의 작업 디렉토리(경로) 위치**와 **입력한 파일 경로**가 맞지 않기 때문입니다.

현재 터미널 프롬프트를 보면 위치가 다음과 같습니다:
`~/Desktop/0312/S14P21A405/FE/wannabe`

Git 명령어에 입력하는 경로는 **현재 내가 있는 폴더를 기준**으로 파일을 탐색(상대 경로)합니다. 각 명령어별 실패 원인을 분석해 드립니다.

---

## 1. `git restore BE/wannabe/bin/main/application-dev.yml`

- **원인**: 현재 위치가 이미 `FE/wannabe` 폴더 안인데, 그 안에서 `BE/wannabe/...` 폴더를 찾으려고 시도했기 때문입니다. (즉, 컴퓨터는 `FE/wannabe/BE/wannabe/...`를 찾으려다 실패한 것입니다.)
- **올바른 방법**: BE 폴더의 파일을 조작하려면, 터미널 위치를 프로젝트 최상위(`S14P21A405`)로 이동한 뒤 실행하거나, `../../BE/wannabe/bin/main/application-dev.yml` 처럼 상대경로로 상위 폴더로 이동해야 합니다.

## 2. `git add FE/wannabe/src/components/analysis/AvatarOverlay.tsx`

- **원인**: 에러 메시지(`could not open directory 'FE/wannabe/FE/wannabe/...'`)에 정확한 이유가 나와 있습니다. 이미 `FE/wannabe` 폴더에 들어와 있는데 파일 경로를 또 `FE/wannabe`로 시작했기 때문입니다.
- **올바른 명령어**: 현재 폴더 하위의 `src`부터 시작해야 합니다.
  👉 `git add src/components/analysis/AvatarOverlay.tsx`

## 3. `git restore application-dev.yml`

- **원인**: 파일명만 적으면 **현재 위치한 폴더(`FE/wannabe`) 바로 안**에서 해당 파일을 찾습니다. `application-dev.yml` 파일이 현재 위치에 없기 때문에 에러가 발생합니다.

## 4. `git add AvatarOverLay.tsx`

- **원인**: 이 명령어 역시 현재 폴더(`FE/wannabe`) 바로 안에 `AvatarOverLay.tsx` 파일이 있다고 가정하고 추가하려 한 것입니다. 해당 파일은 `src/components/analysis/` 폴더 깊숙한 곳에 있습니다. (추가로 대소문자 오타 `OverLay` -> `Overlay` 도 있습니다.)
- **올바른 명령어**: 파일의 정확한 전체 상대 경로를 적어주어야 합니다.
  👉 `git add src/components/analysis/AvatarOverlay.tsx`

---

### 💡 요약 핵심 팁!

터미널에서 Git 명령어를 사용할 때는 자신이 현재 **어느 디렉토리에 위치해 있는지** 확인하고, 그 **현재 위치를 출발점으로 하여 대상 파일까지의 경로(상대 경로)**를 정확히 적어주어야 합니다. 만약 경로 입력이 헷갈린다면 명령어 입력 중 `Tab` 키를 눌러 자동완성 기능을 활용해 보는 것을 추천합니다.

---

## File: troubleshooting_json_import_type_error.md

Date: 2026-03-17

# TroubleShooting: JSON Import Type Error

## 문제 상황

ESLint의 `@typescript-eslint/no-require-imports` 규칙(`A require() style import is forbidden`)을 해결하기 위해, 기존의 `require` 구문을 `import` 구문으로 변경했습니다.

- 기존: `const MOTION_DATA = require('../../../assets/motion/02.json');`
- 변경: `import MOTION_DATA from '../../../assets/motion/02.json';`

이 과정에서 TypeScript에서 객체 타입 추론 문제로 인해 `AvatarOverlay.tsx` 파일에서 다음과 같은 에러가 발생했습니다.

- `Property 'pose_2d' does not exist on type '{}'.`
- `Property 'data' does not exist on type '{}'.`
- `Property 'default' does not exist on type '{}'.`

## 원인

`require`를 사용할 때는 리턴 타입이 `any`로 취급되어 타입 검사를 엄격하게 하지 않으므로 속성 객체에 자유롭게 접근할 수 있었습니다.
하지만 ES6 `import`를 사용하여 `json` 모듈을 불러올 경우, TypeScript가 해당 JSON 파일의 구성을 바탕으로 타입을 추론하거나 기본적으로 `{}` 등 빈 객체로 취급하게 됩니다.
기존 코드에서는 에셋마다 다를 수 있는 JSON 구조에 유연하게 대처하려고 옵셔널 체이닝(`?.`)을 이용해 여러 속성(`pose_2d`, `data`, `default` 등)에 접근하려 했습니다. TypeScript 컴파일러 입장에서는 가져온 JSON 모듈 내에 이런 속성이 명시되어 있지 않았기 때문에 타입 에러를 뿜어낸 것입니다.

## 해결 방법

다양한 JSON 에셋 구조에 대한 폴백(Fallback) 처리를 기존처럼 간편하게 유지하면서도 TypeScript 오류를 해결하기 위해, 가져온 `MOTION_DATA`를 `any` 타입으로 단언(Type Assertion)하는 방식을 적용했습니다.

**수정 전:**

```tsx
import MOTION_DATA from '../../../assets/motion/02.json';

const motionArray = Array.isArray(MOTION_DATA)
  ? MOTION_DATA
  : MOTION_DATA?.pose_2d?.frames || MOTION_DATA?.data || MOTION_DATA?.default || [];
```

**수정 후:**

```tsx
import MOTION_DATA from '../../../assets/motion/02.json';

// 모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const rawMotionData = MOTION_DATA as any; // any로 타입 단언(Type Assertion)
const motionArray = Array.isArray(rawMotionData)
  ? rawMotionData
  : rawMotionData?.pose_2d?.frames || rawMotionData?.data || rawMotionData?.default || [];
```

이렇게 수정하면 `A require() style import is forbidden` ESLint 린트 규칙도 만족하면서 TypeScript의 컴파일 타임 에러도 안정적으로 돌아가게 됩니다.

---
