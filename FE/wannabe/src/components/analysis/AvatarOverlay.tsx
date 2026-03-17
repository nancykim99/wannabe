import React, { useEffect, useState } from 'react';
import { View, LayoutChangeEvent } from 'react-native';
import { styles } from '@/components/analysis/AvatarOverlay.styles';
import NeonSkeletonSkia from '@/components/analysis/NeonSkeletonSkia';
import type { Landmark } from '@/components/analysis/NeonSkeletonSkia';

// JSON 데이터 구조에 맞게 타입 정의
// TS 에러 픽스: [id].tsx에서도 이 타입을 쓸 수 있도록 export 키워드를 추가했습니다.
export interface MotionFrame {
  time_sec: number;
  landmarks: Landmark[];
  [key: string]: unknown; // 기타 알 수 없는 속성 허용
}

// interface MotionDataFormat {
//   pose_2d?: { frames: MotionFrame[] };
//   data?: MotionFrame[];
//   default?: MotionFrame[];
// }

interface OverlayProps {
  isPlaying: boolean;
  currentTime?: number; // 비디오의 실제 재생시간 (부모로부터 주입받음)
  motionFrames?: MotionFrame[]; // 백엔드에서 받은 실제 프레임 데이터를 받을 Prop
}

// Props에 기본값으로 빈 배열을 주어 undefined 에러 방지
export default function AvatarOverlay({
  isPlaying,
  currentTime = 0,
  motionFrames = [],
}: OverlayProps) {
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

  const onLayout = (e: LayoutChangeEvent) => {
    setContainerSize({
      width: e.nativeEvent.layout.width,
      height: e.nativeEvent.layout.height,
    });
  };

  return (
    <View pointerEvents="none" style={styles.container} onLayout={onLayout}>
      {currentLandmarks.length > 0 && containerSize.width > 0 ? (
        <NeonSkeletonSkia
          landmarks={currentLandmarks}
          width={containerSize.width}
          height={containerSize.height}
        />
      ) : null}
    </View>
  );
}
