import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Canvas, Line, Circle, vec } from '@shopify/react-native-skia';
import type { MotionFrame } from '@/entities/analysis/types/analysis';

const POSE_CONNECTIONS = [
  [11, 12],
  [11, 23],
  [12, 24],
  [23, 24],
  [12, 14],
  [14, 16],
  [16, 18],
  [16, 20],
  [16, 22],
  [18, 20],
  [11, 13],
  [13, 15],
  [15, 17],
  [15, 19],
  [15, 21],
  [17, 19],
  [24, 26],
  [26, 28],
  [28, 30],
  [28, 32],
  [32, 30],
  [23, 25],
  [25, 27],
  [27, 29],
  [27, 31],
  [29, 31],
];

type Props = {
  jointIdx: number;
  refFrame: MotionFrame;
  width: number;
  height: number;
};

/**
 * 자동 일시정지 시점에 프로의 전체 스켈레톤을 코발트블루로 오버레이.
 * 문제 관절(jointIdx)은 더 크고 밝게 강조 표시.
 */
export default function ProJointGuide({ jointIdx, refFrame, width, height }: Props) {
  return (
    <View style={StyleSheet.absoluteFillObject} pointerEvents="none">
      <Canvas style={StyleSheet.absoluteFillObject}>
        {/* 프로 뼈대 (코발트블루) */}
        {POSE_CONNECTIONS.map(([startIdx, endIdx], idx) => {
          const start = refFrame.landmarks[startIdx];
          const end = refFrame.landmarks[endIdx];
          if (!start || !end) return null;
          return (
            <Line
              key={`ref-bone-${idx}`}
              p1={vec(start.x * width, start.y * height)}
              p2={vec(end.x * width, end.y * height)}
              color="rgba(100, 149, 237, 0.7)"
              strokeWidth={3}
            />
          );
        })}

        {/* 프로 관절 (코발트블루) — 문제 관절은 크게 강조 */}
        {refFrame.landmarks.map((lm, idx) => {
          if (!lm || idx <= 10) return null;
          const isTarget = idx === jointIdx;
          return (
            <Circle
              key={`ref-joint-${idx}`}
              cx={lm.x * width}
              cy={lm.y * height}
              r={isTarget ? 8 : 4}
              color={isTarget ? 'rgba(255, 255, 100, 0.95)' : 'rgba(100, 149, 237, 0.8)'}
            />
          );
        })}
      </Canvas>
    </View>
  );
}
