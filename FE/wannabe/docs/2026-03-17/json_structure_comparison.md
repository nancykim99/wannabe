# 백엔드 API JSON 데이터와 로컬 Mock 데이터(02.json) 비교 분석

현재 백엔드에서 내려주는 실제 `resultJson` 데이터와, 화면 테스트를 위해 쓰이고 있던 가짜 데이터(`assets/motion/02.json`)의 구조적 차이를 표로 정리한 문서입니다.

## 1. 최상위(Root) 키 구성 비교

| 항목             | `02.json` (로컬 Mock) | `resultJson` (백엔드 API 응답) | 비고                                 |
| :--------------- | :-------------------- | :----------------------------- | :----------------------------------- |
| **`timeline`**   | 🟢 존재함             | 🟢 존재함                      | 영상 단계별 시간 정보                |
| **`pose_2d`**    | 🟢 존재함             | 🟢 존재함                      | 3D 아바타 관절용 XYZ 데이터          |
| **`meta`**       | ❌ 없음               | 🟢 존재함                      | 생성 날짜, 스키마 버전 등            |
| **`video`**      | ❌ 없음               | 🟢 존재함                      | S3 영상 접근 URL 정보                |
| **`similarity`** | ❌ 없음               | 🟢 존재함                      | 전문가 모션과의 유사도 점수와 피드백 |

### 요약

기존에 프론트엔드에서 하드코딩해 쓰던 `02.json`은 모션 렌더링에 필요한 **최소한의 데이터(`timeline`, `pose_2d`)만 들어있는 축소 버전**입니다. 반면 백엔드에서 실제로 받는 데이터에는 영상 URL, 버전 정보, 종합적인 AI 분석 결과(피드백, 점수)가 모두 추가되어 있습니다.

---

## 2. 하위 상세 데이터 구조 비교

### 💡 `timeline` 객체 내부

- **공통점**: `fps`, `total_frames`, `total_duration_ms`, `start_frame`, `end_frame`, `phases`, `frame_times_ms` 등의 키가 똑같은 포맷으로 들어있습니다.
- **차이점**: `02.json`에는 `phases` 배열이 비어있는(`[]`) 경우가 있지만, 백엔드 API 데이터의 `phases` 배열 안에는 `"toss"`, `"cocking"` 같은 실제 구간(Phase)별 시작/끝 프레임 인덱스 및 시간 데이터가 꽉 차 있습니다.

### 💡 `pose_2d` 객체 내부

- **공통점**:
  - `type: "mediapipe_pose_landmarks"`
  - `landmark_count: 33`
  - `frames` 배열 내부에 객체들(frame_index, time_sec, time_ms, phase, landmarks[33개])이 존재하는 완벽히 동일한 스펙을 가집니다.
- **불일치 위험 없음**: 구조가 100% 동일하므로 API에서 받은 `pose_2d.frames`를 `AvatarOverlay` 컴포넌트에 넘겨주면 아무 수정 없이 기존 코드에서도 오류 없이 아바타가 그려집니다.

---

## 3. 결과 및 권장 방향

**"데이터 스키마(구조)의 호환성에는 문제가 없습니다."**
기존 프론트코드(`AvatarOverlay.tsx`, `NeonSkeletonSkia.tsx`)가 `pose_2d` 데이터 구조를 소비하도록 이미 잘 설계되어 있기 때문입니다.

---

## 4. 🚨 아바타가 뒤집히고 작게 나오는 현상의 원인 (좌표계 차이)

데이터의 "구조(키 이름, 배열 형태 등)"는 100% 동일하지만, 그 안에 들어있는 **"좌표값(숫자)의 스케팅 및 스펙"이 다릅니다!**

- **기존 `02.json`**: 이미 화면 픽셀이나 특정 비율에 맞게 **한 번 가공(음수화, 스케일링 등)이 완료된** 정체불명의 커스텀 좌표계였습니다. (예: `x`값이 `-0.9 ~ -0.4`, `y`값이 `-1.1 ~ +0.3` 등으로 모두 0 이하 거나 혼재되어 있음)
- **현재 API의 `resultJson`**: MediaPipe가 비전 모델에서 추출한 **정확한 원본 Normalized 좌표계 (0.0 ~ 1.0)** 그대로를 정직하게 보내주고 있습니다. (영상 좌측상단이 0.0, 우측하단이 1.0)

### 💡 문제 발생 지점: `NeonSkeletonSkia.tsx`의 강제 하드코딩 수식

현재 3D 아바타를 그리는 `src/components/analysis/NeonSkeletonSkia.tsx` 파일을 보시면, **과거 `02.json`의 기괴한 음수 좌표계를 억지로 화면에 맞추기 위해 짠 "하드코딩된 마법의 수식(음수 변환 및 곱하기)"** 이 들어있습니다.

```tsx
// src/components/analysis/NeonSkeletonSkia.tsx의 363번 라인 부근
const mapToScreenOffset = (lm: Landmark): Pt => {
  // ❌ 문제의 원인: 기존 02.json의 음수 좌표를 양수로 뒤집으려고 -를 곱하고,
  // 알 수 없는 /4 비율과 +0.5 오프셋을 강제로 먹인 상태임.
  const rawScreenX = (-lm.x / 4 + 0.5) * width * SCALE * RATIO_X;
  const rawScreenY = (-lm.y / 4 + 0.5) * height * SCALE;

  return {
    /* ... */
  };
};
```

새로 받는 API 데이터는 이처럼 강제로 `-` 기호를 붙여 뒤집거나 `/4`로 비정상적으로 축소할 필요가 없는 **깨끗한 0.0 ~ 1.0 좌표계**입니다. 따라서 저 마법의 수식이 **오히려 정상 데이터를 망가뜨려 (뒤집고 축소시켜)** 화면에 작고 거꾸로 나오게 만들고 있는 것입니다.

### 🛠️ 해결 방법 (스케일 수식 정상화)

`src/components/analysis/NeonSkeletonSkia.tsx` 파일 내에 있는 **모든 좌표 변환 수식을 MediaPipe 정규 좌표계(0.0~1.0)에 맞게 다음과 같이 정상적으로 되돌려야 합니다.**

```tsx
// 1. rootRawX, rootRawY 계산 부분 (342 라인 부근) 수정
// 기존:
// const rootRawX = (landmarks[23].x + landmarks[24].x) / 2;
// const rootRawY = ...
//
// 변경후 (수식 제거):
// const rootRawX = (landmarks[23].x + landmarks[24].x) / 2;
// const rootRawY = (landmarks[23].y + landmarks[24].y) / 2;
// const rootScreenX = rootRawX * width * SCALE * RATIO_X;
// const rootScreenY = rootRawY * height * SCALE;

// 2. mapToScreenOffset 함수 내부 (363 라인 부근) 수정
const mapToScreenOffset = (lm: Landmark): Pt => {
  // 기존의 복잡한 -lm.x / 4 + 0.5 치환을 제거하고,
  // 0.0~1.0인 좌표에 스크린 크기와 배율만 깔끔하게 곱합니다.
  const rawScreenX = lm.x * width * SCALE * RATIO_X;
  const rawScreenY = lm.y * height * SCALE;

  return {
    x: rawScreenX + offsetX,
    y: rawScreenY + offsetY,
    z: lm.z,
  };
};
```

---

## 5. 🚨 영상과 아바타 모션의 싱크 불일치 현상 원인 및 해결방안

**증상:**
영상은 느리게(혹은 1프레임 단위 슬로우 모션 느낌으로) 재생되는데, JSON 뼈대(아바타)는 혼자서 너무 빠르게 움직이며 영상보다 먼저 앞으로 가버리는 현상.

### 💡 원인 분석

서브(Serve)나 스윙(Swing) 같은 스포츠 영상은 보통 **슬로우 모션 (고프레임, 예: 120fps/240fps)으로 촬영**되어 재생 시간이 길어집니다(예: 실제론 1초 동작인데 영상은 4초짜리 길이).

- API의 `resultJson.pose_2d.frames`에 있는 `time_sec`은 슬로우 모션이 아닌 **"실제 현실(Real-time) 기준 시간"** (또는 타임라인 맵핑 시간)으로 오고 있습니다.
- 하지만 현재 `VideoAreaSection.tsx`가 `[id].tsx`를 거쳐 `AvatarOverlay`로 넘겨주는 `currentTime`은 **아직 보정되지 않은 영상 자체의 늘어난 RAW 재생시간(Video Time)**입니다.

즉, 아바타는 "아, 벌써 1초 지났네" 하고 1초 위치로 가버리지만, 실제 영상은 슬로우 모션이라 아직 0.25초 위치를 재생하고 있어서 아바타가 너무 빠르게 느껴지는 것입니다!

**※ 참고:** `VideoAreaSection.tsx` 내부를 보면 하단의 `Timeline(프로그레스 바)` UI를 그릴 때는 이미 `mapVideoTimeToTimelineTimeSec` 함수를 통해 이 슬로우 모션 비율을 정규화(`syncedTimelineTime`)하여 싱크를 맞춘 똑똑한 로직이 존재합니다. 단지, 이 정규화된 시간을 `AvatarOverlay`까지 내보내지 않아서 발생한 차이입니다.

### 🛠️ 해결 방법 (`VideoAreaSection.tsx` 수정)

`src/components/analysis/VideoAreaSection.tsx` 파일 내에서 이벤트를 올려보내는 부분을 찾아, 타임라인처럼 비디오 재생 시간에 정규화된(Scaled) 시간 정보를 올려주도록 1줄 변경해야 합니다.

```tsx
// 대상 파일: src/components/analysis/VideoAreaSection.tsx

// ... (중략) ...

useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
  setCurrentTime(nextCurrentTime);

  // ❌ 기존 코드: onTimeUpdate?.(nextCurrentTime); <- 동영상 자체 시간을 그대로 줘버려서 아바타가 폭주함

  // ✅ 변경 후 코드:
  // timelineDurationMs와 player.duration를 활용하여
  // 슬로우 모션 비율에 맞춰진 "아바타 맞춤형 시간"으로 보정하여 부모에게 전달합니다.
  const videoDurationSec = typeof player?.duration === 'number' ? player.duration : null;
  const syncedTimeForAvatar = mapVideoTimeToTimelineTimeSec(
    nextCurrentTime,
    videoDurationSec,
    timelineDurationMs,
  );

  // 정규화된 진짜 싱크 시간을 올려줍니다!
  onTimeUpdate?.(syncedTimeForAvatar);
});

// ... (이하 동일) ...
```

위와 같이 `useEventListener` 부분의 `onTimeUpdate` 파라미터만 `nextCurrentTime`에서 `syncedTimeForAvatar`로 계산해서 넘겨주시게 바꾸면, 무거운 1프레임 슬로우 모션 영상 위에 아바타가 놀라울 정도로 딱 맞게 천천히 동기화되어 그려지게 될 것입니다!
