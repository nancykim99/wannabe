import React, { useEffect, useState } from 'react';
import { View, LayoutChangeEvent } from 'react-native';
import { styles } from '@/components/analysis/AvatarOverlay.styles';
import NeonSkeletonSkia from '@/components/analysis/NeonSkeletonSkia';
import type { Landmark } from '@/components/analysis/NeonSkeletonSkia';
import type { MotionFrame } from '@/entities/analysis/model/analysis';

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

  //방어 변수 safeTotalTime을 사용하여 0으로 나눌때 발생하는 오류를 방지
  const safeTotalTime = totalTime > 0 ? totalTime : 1;

  useEffect(() => {
    // 5. 모션 데이터 배열을 원본 배열(motionArray)이 아닌 Props(motionFrames)로 모두 변경\
    //이전 currentLandmarks를 방어
    if (motionFrames.length === 0) {
      setCurrentLandmarks([]);
      return;
    }
    if (!isPlaying) return;

    const elapsed = currentTime % safeTotalTime;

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
