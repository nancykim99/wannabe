import React, { useMemo, useState } from 'react';
import { View, LayoutChangeEvent, StyleSheet } from 'react-native';
import { Canvas, Line, Circle, vec } from '@shopify/react-native-skia';
import type { MotionFrame } from '@/entities/analysis/types/analysis';
import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
import { findAngleDiffsAtTime } from '@/features/analysis-detail/hooks/useFrameAngleDiffs';

// MediaPipe 33 Landmark Connections (Simplified for main body)
const POSE_CONNECTIONS = [
  // Torso
  [11, 12],
  [11, 23],
  [12, 24],
  [23, 24],
  // Right Arm
  [12, 14],
  [14, 16],
  [16, 18],
  [16, 20],
  [16, 22],
  [18, 20],
  // Left Arm
  [11, 13],
  [13, 15],
  [15, 17],
  [15, 19],
  [15, 21],
  [17, 19],
  // Right Leg
  [24, 26],
  [26, 28],
  [28, 30],
  [28, 32],
  [32, 30],
  // Left Leg
  [23, 25],
  [25, 27],
  [27, 29],
  [27, 31],
  [29, 31],
];

// Map jointIdx to the joint definition names used in JOINT_ANGLE_DEFS
const IDX_TO_JOINT_NAME: Record<number, string> = {
  11: '왼어깨',
  12: '오른어깨',
  13: '왼팔꿈치',
  14: '오른팔꿈치',
  15: '왼손목',
  16: '오른손목',
  23: '왼엉덩이',
  24: '오른엉덩이',
  25: '왼무릎',
  26: '오른무릎',
  27: '왼발목',
  28: '오른발목',
};

type Props = {
  frames?: MotionFrame[];
  currentTimeSec: number;
  angleDiffCache?: FrameAngleDiffs[];
};

export default function SkeletonOverlay({ frames, currentTimeSec, angleDiffCache }: Props) {
  const [layout, setLayout] = useState({ width: 0, height: 0 });

  // Find the closest frame matching currentTimeSec
  const currentFrame = useMemo(() => {
    if (!frames || frames.length === 0) return null;

    let closest = frames[0];
    let minDiff = Math.abs(frames[0].time_sec - currentTimeSec);

    for (let i = 1; i < frames.length; i++) {
      const t = frames[i].time_sec;
      const diff = Math.abs(t - currentTimeSec);
      if (diff < minDiff) {
        minDiff = diff;
        closest = frames[i];
      }
    }
    return closest;
  }, [frames, currentTimeSec]);

  const frameDiffs = useMemo(() => {
    if (!angleDiffCache || angleDiffCache.length === 0) return null;
    return findAngleDiffsAtTime(angleDiffCache, currentTimeSec);
  }, [angleDiffCache, currentTimeSec]);

  const handleLayout = (e: LayoutChangeEvent) => {
    setLayout({
      width: e.nativeEvent.layout.width,
      height: e.nativeEvent.layout.height,
    });
  };

  if (!layout.width || !layout.height || !currentFrame) {
    return (
      <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none" />
    );
  }

  const { width, height } = layout;

  const hasError = (idx: number) => {
    if (!frameDiffs) return false;
    const jointName = IDX_TO_JOINT_NAME[idx];
    if (!jointName) return false;
    const joint = frameDiffs.joints.find((j) => j.jointIdx === idx);
    return joint ? joint.diff > 15 : false;
  };

  return (
    <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none">
      <Canvas style={StyleSheet.absoluteFillObject}>
        {/* Draw Bones (Lines) */}
        {POSE_CONNECTIONS.map(([startIdx, endIdx], idx) => {
          const start = currentFrame.landmarks[startIdx];
          const end = currentFrame.landmarks[endIdx];
          if (!start || !end) return null;

          const p1 = vec(start.x * width, start.y * height);
          const p2 = vec(end.x * width, end.y * height);

          // Highlight Red if error > 15
          const isErrorLine = hasError(startIdx) || hasError(endIdx);

          return (
            <Line
              key={`bone-${idx}`}
              p1={p1}
              p2={p2}
              color={isErrorLine ? 'rgba(255, 50, 50, 0.9)' : 'rgba(0, 255, 200, 0.8)'}
              strokeWidth={isErrorLine ? 5 : 3}
            />
          );
        })}

        {/* Draw Joints (Circles) */}
        {currentFrame.landmarks.map((landmark, idx) => {
          if (!landmark) return null;
          // Skip drawing facial landmarks to keep it clean, typically 0-10
          if (idx <= 10) return null;

          const cx = landmark.x * width;
          const cy = landmark.y * height;
          const isErrorJoint = hasError(idx);

          return (
            <Circle
              key={`joint-${idx}`}
              cx={cx}
              cy={cy}
              r={isErrorJoint ? 6 : 4}
              color={isErrorJoint ? 'rgba(255, 50, 50, 1)' : 'rgba(0, 255, 200, 1)'}
            />
          );
        })}
      </Canvas>
    </View>
  );
}
