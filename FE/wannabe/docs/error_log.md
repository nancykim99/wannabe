# 로컬 UI 테스트 실행 오류 로그 & 해결 리포트

**문서 작성 일시**: 2026년 3월 12일 13:26
이 문서는 백엔드 연동을 우회하고 로컬 빌드로 UI 테스트를 시도했을 때 발생(재발)하는 원인을 상세히 기록한 에러 분석 로그입니다.

---

## 🛑 [오류 1] `TypeError: Cannot read property 'time_sec' of undefined`

*   **최초 발생 및 확인 시간**: 2026-03-12 13:26:09
*   **발생 위치**: `src/components/analysis/AvatarOverlay.tsx` (useEffect 내부)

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
  : (MOTION_DATA?.data || MOTION_DATA?.default || []);

// -------------------------------------------------------------
// 👇 이 부분(아래 4줄)이 누락되어 에러가 났습니다. 반드시 추가해주세요! 👇
if (!motionArray || motionArray.length === 0) {
  console.warn("AvatarOverlay: 모션 데이터가 없습니다. 렌더링을 대기합니다.");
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

*   **최초 발생 및 확인 시간**: 2026-03-12 13:30:30
*   **발생 위치**: `src/components/analysis/AvatarOverlay.tsx` (콘솔 경고창)

### 🔍 경고 발생 상세 원인
앱이 더 이상 죽지는 않지만, 화면에 아바타가 그려지지 않고 계속 데이터가 없다고 뜨는 이유는 **불러온 JSON 파일(`02.json`)의 내부 구조가 웹 버전을 만들 때와 다르게 생겼기 때문**입니다.

*   구버전(웹 `skia` 프로젝트): JSON 파일 자체가 바로 뼈대 배열(`[ {frame:0...}, {frame:1...} ]`)로 시작했습니다.
*   신버전(`wannabe` 프로젝트): 파이썬이나 기타 다른 곳에서 새로 추출된 `02.json` 파일을 열어보면 아래처럼 객체 형태로 한 번 더 깊이 감싸져(Nested) 있습니다.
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
