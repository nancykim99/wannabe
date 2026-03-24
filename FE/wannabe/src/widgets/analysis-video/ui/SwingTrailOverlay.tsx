import type { MotionFrame } from '@/entities/analysis/types/analysis';
import { Canvas, Circle, Line, vec } from '@shopify/react-native-skia';
import React, { useMemo } from 'react';
import { StyleSheet, View } from 'react-native';

const TRAIL_LENGTH = 15; // 잔상 프레임 수
const WRIST_IDX = 16; // 오른손 손목 (라켓 손)

type Props = {
  frames: MotionFrame[];
  currentTimeSec: number;
  width: number;
  height: number;
};

function findClosestFrame(frames: MotionFrame[], timeSec: number): MotionFrame | null {
  if (frames.length === 0) return null;
  let closest = frames[0];
  let minD = Math.abs(frames[0].time_sec - timeSec);
  for (let i = 1; i < frames.length; i++) {
    const d = Math.abs(frames[i].time_sec - timeSec);
    if (d < minD) {
      minD = d;
      closest = frames[i];
    }
  }
  return closest;
}

export default function SwingTrailOverlay({ frames, currentTimeSec, width, height }: Props) {
  // 프레임 간격 추정
  const frameDuration = useMemo(() => {
    if (frames.length < 2) return 0.033;
    return (frames[frames.length - 1].time_sec - frames[0].time_sec) / (frames.length - 1);
  }, [frames]);

  // 과거 N프레임의 손목 좌표 수집
  const trailPoints = useMemo(() => {
    const points: { x: number; y: number; t: number }[] = [];
    for (let i = TRAIL_LENGTH; i >= 0; i--) {
      const trailTime = currentTimeSec - i * frameDuration;
      if (trailTime < 0) continue;
      const frame = findClosestFrame(frames, trailTime);
      if (!frame) continue;
      const wrist = frame.landmarks[WRIST_IDX];
      if (!wrist) continue;
      points.push({ x: wrist.x, y: wrist.y, t: i });
    }
    return points;
  }, [frames, currentTimeSec, frameDuration]);

  if (trailPoints.length < 2) return null;

  return (
    <View style={StyleSheet.absoluteFillObject} pointerEvents="none">
      <Canvas style={StyleSheet.absoluteFillObject}>
        {/* 궤적 선분 — 오래될수록 투명+가늘게 */}
        {trailPoints.map((pt, idx) => {
          if (idx === 0) return null;
          const prev = trailPoints[idx - 1];
          const opacity = 1 - pt.t / TRAIL_LENGTH;
          const sw = 2 + 3 * opacity; // 2~5px

          return (
            <Line
              key={`trail-${idx}`}
              p1={vec(prev.x * width, prev.y * height)}
              p2={vec(pt.x * width, pt.y * height)}
              color={`rgba(255, 255, 100, ${opacity.toFixed(2)})`}
              strokeWidth={sw}
            />
          );
        })}

        {/* 현재 위치 — 밝은 원 */}
        {(() => {
          const last = trailPoints[trailPoints.length - 1];
          return (
            <Circle
              cx={last.x * width}
              cy={last.y * height}
              r={6}
              color="rgba(255, 255, 100, 0.95)"
            />
          );
        })()}
      </Canvas>
    </View>
  );
}
