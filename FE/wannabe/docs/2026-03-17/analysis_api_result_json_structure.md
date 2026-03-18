# 분석 상세 (Sub-Analysis) API JSON 데이터 구조 분석

현재 프론트엔드가 백엔드(Sub-Analysis API)로부터 영상 URL과 함께 수신하고 있는 `resultJson` 데이터의 전체 구조를 확인한 결과입니다. 영상 데이터뿐만 아니라 모션 평가 및 좌표 데이터(JSON)도 정상적으로 함께 들어오고 있습니다.

## 📦 `resultJson` 최상위 구조체

응답받은 JSON은 크게 5가지 키(`meta`, `video`, `pose_2d`, `timeline`, `similarity`)로 이루어져 있습니다.

```json
{
  "meta": { ... },
  "video": { ... },
  "pose_2d": { ... },
  "timeline": { ... },
  "similarity": { ... }
}
```

---

### 1. `meta` (메타데이터)

분석 결과가 생성된 시간 및 버전을 포함합니다.

- `generated_at`: "2026-03-13T05:57:58.916Z"
- `schema_version`: "1.3.0"

### 2. `video` (영상 정보)

영상 접근 경로를 포함합니다.

- `user_serve_video_s3_uri`: 영상 경로 문자열

### 3. `pose_2d` (3D 아바타 렌더링용 관절 좌표)

Mediapipe 기반의 Frame별 **XYZ 관절 좌표 데이터**가 담겨있어, 화면에 3D 아바타(`NeonSkeletonSkia.tsx` 등)를 렌더링하는 핵심 데이터입니다.

- `type`: "mediapipe_pose_landmarks"
- `frames`: 배열이며 1프레임당 아래 정보를 가짐
  - `phase`: 현재 단계 (예: "toss")
  - `time_ms`: 밀리초 단위 시간
  - `time_sec`: 초 단위 시간
  - `landmarks`: 33개의 x, y, z 좌표 객체 배열
  - `frame_index`: 현재 프레임 인덱스

### 4. `timeline` (타임라인 및 페이즈 정보)

영상의 구간별 단계(Phase)를 나누어주는 데이터로, 하단 UI의 프로그레스 바(Timeline) 표시에 사용됩니다.

- `fps`: 영상의 FPS
- `total_frames`: 전체 프레임 수
- `total_duration_ms`: 전체 영상 길이(ms)
- `phases`: 단계 정보 배열
  - 각 phase별 `name`, `start_frame`, `end_frame`, `start_ms`, `end_ms` 정보 포함

### 5. `similarity` (비교 분석 결과 및 피드백)

전문가(또는 정답) 모션과 사용자의 모션을 비교하여 유사도 점수와 피드백을 제공하는 데이터입니다.

- `total_score`: 전체 종합 점수
- `worst_phase`: 가장 자세가 안 좋았던 단계 (예: "toss")
- `worst_joint`: 가장 자세가 안 좋았던 관절
- `feedback_message`: 사용자에게 보여줄 피드백 메세지 내용
- `joint_errors_by_phase`: 각 단계(Phase)별로 어떤 관절에 에러(편차)가 있었는지 세부 수치를 포함하는 객체

---

## 🎯 결론 및 현재 화면 출력 상태 분석

현재 백엔드 분석 상세 API에서 **영상 위치(`presignedUrl`), 타임라인 단계(`timeline`), 3D 뼈대 데이터(`pose_2d`), 유사도 평가 결과(`similarity`)** 등 모든 데이터가 프론트엔드로 **정상적으로 수신**되고 있습니다.

---

### 🚨 현재 화면의 아바타(JSON) 데이터 하드코딩 여부

하지만 **현재 화면에 출력되어 움직이는 3D 아바타(스켈레톤)는 백엔드에서 받은 실제 API 데이터가 아니라 로컬 파일로 하드코딩된 가짜(Mock) 데이터**입니다.

`src/components/analysis/AvatarOverlay.tsx` 컴포넌트를 확인해보면, 백엔드 데이터를 전혀 전달받지 않고 아래와 같이 로컬의 `02.json` 파일을 직접 Import해서 렌더링하고 있습니다.

```tsx
// src/components/analysis/AvatarOverlay.tsx 내부 원본 코드
import NeonSkeletonSkia from '@/components/analysis/NeonSkeletonSkia';
import MOTION_DATA from '../../../assets/motion/02.json'; // ❌ 로컬 하드코딩

// ...
const rawMotionData = MOTION_DATA as unknown as MotionImportType;
const motionArray: MotionFrame[] = Array.isArray(rawMotionData); /* ... 하드코딩 파싱 ... */
```

### 💡 실제 API 데이터(resultJson)와 연결되게 수정하는 방법

실제 사용자의 분석 결과를 화면에 렌더링하려면 `AvatarOverlay`가 로컬 파일 대신 부모 컴포넌트(`[id].tsx`)로부터 `pose_2d` 데이터를 Props로 내려받도록 구조를 변경해야 합니다.

아래의 두 파일을 순서대로 수정해주시면 됩니다.

#### 1. `AvatarOverlay.tsx` 수정 (Props로 데이터 받기)

기존에 하드코딩된 `MOTION_DATA` 임포트를 지우고, 대신 부모 컴포넌트에서 프레임 배열(`frames`)을 전달받도록 수정합니다.

현재 에러(`Cannot find name 'rawMotionData'` 등)가 발생하는 이유는 기존의 하드코딩 잔재 코드가 남아있기 때문입니다. **파일 상단의 `rawMotionData`와 `motionArray`, `totalTime` 변수 선언 부분을 모두 완전히 삭제**하셔야 합니다.

```tsx
// 대상 파일: src/components/analysis/AvatarOverlay.tsx

import React, { useEffect, useState } from 'react';
import { View, LayoutChangeEvent } from 'react-native';
import { styles } from '@/components/analysis/AvatarOverlay.styles';
import NeonSkeletonSkia from '@/components/analysis/NeonSkeletonSkia';
import type { Landmark } from '@/components/analysis/NeonSkeletonSkia';

// 1. 기존의 MOTION_DATA 임포트는 삭제됨
// 2. ❌ 파일 상단에 있던 아래 3개의 변수(잔재)를 완전히 지우세요!
// type MotionImportType = ...
// const rawMotionData = ...
// const motionArray = ...
// const totalTime = ...

interface MotionFrame {
  time_sec: number;
  landmarks: Landmark[];
  [key: string]: unknown;
}

interface OverlayProps {
  isPlaying: boolean;
  currentTime?: number;
  motionFrames?: MotionFrame[]; // 3. 백엔드에서 받은 실제 데이터를 받을 Prop 추가
}

// Props에 기본값으로 빈 배열을 주어 undefined 에러 방지
export default function AvatarOverlay({ isPlaying, currentTime = 0, motionFrames = [] }: OverlayProps) {
  const [currentLandmarks, setCurrentLandmarks] = useState<Landmark[]>([]);
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });

  // 4. 추가: 전체 재생 시간 계산 (의존성을 motionArray에서 motionFrames로 변경)
  const totalTime = motionFrames.length > 0 ? motionFrames[motionFrames.length - 1].time_sec : 1;

  useEffect(() => {
    // 5. 모션 데이터 배열을 원본 배열(motionArray)이 아닌 Props(motionFrames)로 모두 변경
    if (motionFrames.length === 0) return;
    if (!isPlaying) return;

    const elapsed = currentTime % totalTime;

    let idx = 0;
    while (idx < motionFrames.length - 1 && motionFrames[idx + 1].time_sec <= elapsed) {
      idx++;
    }

    if (idx < motionFrames.length - 1) {
      const curr = motionFrames[idx];
      const next = motionFrames[idx + 1];
      const timeDiff = next.time_sec - curr.time_sec;
      const t = timeDiff > 0 ? (elapsed - curr.time_sec) / timeDiff : 0;

      const lerped = curr.landmarks.map((lm: Landmark, i: number) => {
        const nl = next.landmarks[i];
        if (!nl) return lm;
        return {
          x: lm.x + (nl.x - lm.x) * t,
          y: lm.y + (nl.y - lm.y) * t,
          z: lm.z + (nl.z - lm.z) * t,
        };
      });
      setCurrentLandmarks(lerped);
    } else {
      setCurrentLandmarks(motionFrames[idx].landmarks);
    }
  }, [currentTime, isPlaying, motionFrames, totalTime]); // 의존성 배열에 motionFrames, totalTime 추가

  // ... 이하 onLayout 및 return 부분 동일
```

#### 2. `[id].tsx` 수정 (API에서 받은 데이터를 전달하기)

현재 발생하고 있는 TypeScript 에러들은 복사/붙여넣기 과정에서 오타(괄호 위치 오류로 인한 `return` 밑에 코드 위치, 변수명 누락 등)와 타입 스크립트의 Null 강제 체킹 때문에 발생한 것입니다.

아래 코드로 `[id].tsx` 파일의 렌더링 부분을 완전히 덮어써주시면 모든 에러가 해결됩니다.

```tsx
// 대상 파일: src/app/analysis/[id].tsx

import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';

import VideoAreaSection from '@/components/analysis/VideoAreaSection';
import AvatarOverlay from '@/components/analysis/AvatarOverlay';
import OverlayHeader from '@/components/common/header/OverlayHeader';
import { fetchSubAnalysisDetail } from '@/services/api/analysis';
import type { AnalysisPhaseDto, AnalysisTimelineDto } from '@/types/analysis';

// 1. 기존 식별자 유지
const STATIC_USER_ID = 'eb3246ac-9747-4216-b5cb-103231611cca';
const STATIC_SUB_ANALYSIS_ID = 'dddddddd-0000-0000-0000-000000000001';

export default function AnalysisDetailPage() {
  const [isPlaying, setIsPlaying] = useState(true);
  const { id } = useLocalSearchParams<{ id: string }>();

  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<AnalysisTimelineDto | null>(null);
  const [phases, setPhases] = useState<AnalysisPhaseDto[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [currentTime, setCurrentTime] = useState(0);

  // 2. 프레임 상태 추가
  const [motionFrames, setMotionFrames] = useState<any[]>([]);

  const handleTogglePlay = () => {
    setIsPlaying((prev) => !prev);
  };

  useEffect(() => {
    if (!id) {
      setIsLoading(false);
      setErrorMessage('analysis id가 없습니다.');
      return;
    }

    let isMounted = true;

    const loadAnalysisPageData = async () => {
      try {
        setIsLoading(true);
        setErrorMessage(null);

        // 3. fetchSubAnalysisDetail 호출 (현재 STATIC 아이디 사용)
        const subAnalysisResult = await fetchSubAnalysisDetail(STATIC_SUB_ANALYSIS_ID, {
          userId: STATIC_USER_ID,
        });

        // 4. 에러 원인 해결: if (!isMounted) { return; } 괄호 블록 밖에 상태 저장 로직 비치!
        if (!isMounted) {
          return;
        }

        setVideoUrl(subAnalysisResult.presignedUrl);
        setTimeline(subAnalysisResult.timeline);
        setPhases(subAnalysisResult.timeline?.phases ?? []);

        // 5. 타입 에러 해결: Optional Chaining(?.) 적용
        if (subAnalysisResult.resultJson?.pose_2d?.frames) {
          setMotionFrames(subAnalysisResult.resultJson.pose_2d.frames);
        }

        if (subAnalysisResult.errorMessage) {
          setErrorMessage(subAnalysisResult.errorMessage);
        }
      } catch (error) {
        if (!isMounted) return;
        setErrorMessage('분석 정보를 불러오지 못했습니다.');
      } finally {
        if (isMounted) setIsLoading(false);
      }
    };

    loadAnalysisPageData();
    return () => {
      isMounted = false;
    };
  }, [id]);

  return (
    <View style={styles.container}>
      <VideoAreaSection
        isPlaying={isPlaying}
        onTogglePlay={handleTogglePlay}
        onTimeUpdate={(time) => setCurrentTime(time)}
        videoUrl={videoUrl}
        isLoading={isLoading}
        errorMessage={errorMessage}
        timeline={timeline}
        phases={timeline?.phases ?? phases}
      />

      {/* 6. 에러 원인 해결: 중복 선언된 <AvatarOverlay /> 삭제 후 motionFrames 연결 */}
      <AvatarOverlay isPlaying={isPlaying} currentTime={currentTime} motionFrames={motionFrames} />

      <OverlayHeader title="경기 분석" />
      <View style={styles.phaseTabsOverlay} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    position: 'relative',
    backgroundColor: '#0F172A',
  },
  phaseTabsOverlay: {
    position: 'absolute',
    bottom: 40,
    left: 0,
    right: 0,
    zIndex: 30,
  },
});
```
