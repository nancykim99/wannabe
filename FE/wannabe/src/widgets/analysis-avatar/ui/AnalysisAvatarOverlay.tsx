import React, { useEffect, useState } from 'react';
import { LayoutChangeEvent, View } from 'react-native';

import NeonSkeletonSkia from '@/widgets/analysis-video/ui/NeonSkeletonSkia';
import type { Landmark } from '@/widgets/analysis-video/ui/NeonSkeletonSkia';
import type { MotionFrame } from '@/entities/analysis/types/analysis';
import { styles } from '@/widgets/analysis-avatar/ui/AnalysisAvatarOverlay.styles';

interface OverlayProps {
  isPlaying: boolean;
  currentTime?: number;
  motionFrames?: MotionFrame[];
}

export default function AnalysisAvatarOverlay({
  isPlaying,
  currentTime = 0,
  motionFrames = [],
}: OverlayProps) {
  const [currentLandmarks, setCurrentLandmarks] = useState<Landmark[]>([]);
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });

  const firstFrameTime = motionFrames.length > 0 ? motionFrames[0].time_sec : 0;
  const lastFrameTime =
    motionFrames.length > 0 ? motionFrames[motionFrames.length - 1].time_sec : firstFrameTime;
  const totalDuration = Math.max(lastFrameTime - firstFrameTime, 0);

  useEffect(() => {
    if (motionFrames.length === 0) {
      setCurrentLandmarks([]);
      return;
    }

    const clampedTime =
      totalDuration > 0
        ? Math.min(Math.max(currentTime, firstFrameTime), lastFrameTime)
        : firstFrameTime;

    let idx = 0;
    while (idx < motionFrames.length - 1 && motionFrames[idx + 1].time_sec <= clampedTime) {
      idx++;
    }

    if (idx < motionFrames.length - 1) {
      const curr = motionFrames[idx];
      const next = motionFrames[idx + 1];
      const timeDiff = next.time_sec - curr.time_sec;
      const t = timeDiff > 0 ? (clampedTime - curr.time_sec) / timeDiff : 0;

      const lerped = curr.landmarks.map((lm: Landmark, landmarkIndex: number) => {
        const nextLandmark = next.landmarks[landmarkIndex];
        if (!nextLandmark) {
          return lm;
        }

        return {
          x: lm.x + (nextLandmark.x - lm.x) * t,
          y: lm.y + (nextLandmark.y - lm.y) * t,
          z: lm.z + (nextLandmark.z - lm.z) * t,
        };
      });

      setCurrentLandmarks(lerped);
      return;
    }

    setCurrentLandmarks(motionFrames[idx].landmarks);
  }, [currentTime, firstFrameTime, isPlaying, lastFrameTime, motionFrames, totalDuration]);

  const onLayout = (event: LayoutChangeEvent) => {
    setContainerSize({
      width: event.nativeEvent.layout.width,
      height: event.nativeEvent.layout.height,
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
