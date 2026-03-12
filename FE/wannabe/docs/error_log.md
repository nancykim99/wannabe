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
