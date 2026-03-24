import type { MotionFrame } from '@/entities/analysis/types/analysis';
import { JOINT_ANGLE_DEFS, calcAngleDeg } from '@/entities/analysis/lib/jointAngle';
import { Canvas, Circle, Line, Path, Skia, Text as SkText, vec } from '@shopify/react-native-skia';
import React, { useCallback, useMemo, useState } from 'react';
import { LayoutChangeEvent, StyleSheet, View } from 'react-native';

// MediaPipe 33 Landmark Connections (Simplified for main body)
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

// ─── 스켈레톤 위치·크기 조절 상수 ───
const ZOOM_X = 6;
const ZOOM_Y = 2;
const OFFSET_X = -40;
const OFFSET_Y = -150;

// 교정 화살표 표시 임계값 (°)
const ARROW_THRESHOLD = 5;

type Props = {
  frames?: MotionFrame[];
  currentTimeSec: number;
  refFrame?: MotionFrame | null;
};

export default function SkeletonOverlay({ frames, currentTimeSec, refFrame }: Props) {
  const [layout, setLayout] = useState({ width: 0, height: 0 });
  const font = useMemo(() => {
    try {
      return Skia.Font(undefined, 11);
    } catch {
      return null;
    }
  }, []);

  const currentFrame = useMemo(() => {
    if (!frames || frames.length === 0) return null;
    let closest = frames[0];
    let minDiff = Math.abs(frames[0].time_sec - currentTimeSec);
    for (let i = 1; i < frames.length; i++) {
      const diff = Math.abs(frames[i].time_sec - currentTimeSec);
      if (diff < minDiff) {
        minDiff = diff;
        closest = frames[i];
      }
    }
    return closest;
  }, [frames, currentTimeSec]);

  const handleLayout = (e: LayoutChangeEvent) => {
    setLayout({ width: e.nativeEvent.layout.width, height: e.nativeEvent.layout.height });
  };

  const { width, height } = layout;

  const hipL = currentFrame?.landmarks[23];
  const hipR = currentFrame?.landmarks[24];
  const centerX = hipL && hipR ? (hipL.x + hipR.x) / 2 : 0.5;
  const centerY = hipL && hipR ? (hipL.y + hipR.y) / 2 : 0.5;

  const zoomX = useCallback(
    (x: number) => (centerX + (x - centerX) * ZOOM_X) * width + OFFSET_X,
    [centerX, width],
  );
  const zoomY = useCallback(
    (y: number) => (centerY + (y - centerY) * ZOOM_Y) * height + OFFSET_Y,
    [centerY, height],
  );

  // 교정 화살표 데이터 계산
  const corrections = useMemo(() => {
    if (!refFrame || !currentFrame) return [];
    const results: {
      name: string;
      bx: number;
      by: number;
      diff: number;
      arrowEndX: number;
      arrowEndY: number;
      color: string;
    }[] = [];

    for (const [name, aIdx, bIdx, cIdx] of JOINT_ANGLE_DEFS) {
      const uA = currentFrame.landmarks[aIdx];
      const uB = currentFrame.landmarks[bIdx];
      const uC = currentFrame.landmarks[cIdx];
      const rA = refFrame.landmarks[aIdx];
      const rB = refFrame.landmarks[bIdx];
      const rC = refFrame.landmarks[cIdx];
      if (!uA || !uB || !uC || !rA || !rB || !rC) continue;

      const userAng = calcAngleDeg(uA, uB, uC);
      const refAng = calcAngleDeg(rA, rB, rC);
      const diff = Math.abs(userAng - refAng);
      if (diff < ARROW_THRESHOLD) continue;

      const bx = zoomX(uB.x),
        by = zoomY(uB.y);
      const cx = zoomX(uC.x),
        cy = zoomY(uC.y);

      const userAngleBC = Math.atan2(cy - by, cx - bx);
      const refAngleBC = Math.atan2(rC.y - rB.y, rC.x - rB.x);
      const userAngleBCRaw = Math.atan2(uC.y - uB.y, uC.x - uB.x);
      const deltaAngle = refAngleBC - userAngleBCRaw;

      const arrowLen = 25;
      const arrowAngle = userAngleBC + deltaAngle * 0.5;
      const arrowEndX = cx + Math.cos(arrowAngle) * arrowLen;
      const arrowEndY = cy + Math.sin(arrowAngle) * arrowLen;

      const color = diff > 15 ? 'rgba(239, 68, 68, 0.9)' : 'rgba(250, 204, 21, 0.9)';

      results.push({ name, bx, by, diff, arrowEndX, arrowEndY, color });
    }
    return results;
  }, [currentFrame, refFrame, zoomX, zoomY]);

  if (!width || !height || !currentFrame) {
    return (
      <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none" />
    );
  }

  return (
    <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none">
      <Canvas style={StyleSheet.absoluteFillObject}>
        {/* 유저 뼈대 */}
        {POSE_CONNECTIONS.map(([startIdx, endIdx], idx) => {
          const start = currentFrame.landmarks[startIdx];
          const end = currentFrame.landmarks[endIdx];
          if (!start || !end) return null;
          return (
            <Line
              key={`bone-${idx}`}
              p1={vec(zoomX(start.x), zoomY(start.y))}
              p2={vec(zoomX(end.x), zoomY(end.y))}
              color="rgba(0, 255, 200, 0.8)"
              strokeWidth={3}
            />
          );
        })}

        {/* 유저 관절 */}
        {currentFrame.landmarks.map((landmark, idx) => {
          if (!landmark || idx <= 10) return null;
          return (
            <Circle
              key={`joint-${idx}`}
              cx={zoomX(landmark.x)}
              cy={zoomY(landmark.y)}
              r={4}
              color="rgba(0, 255, 200, 1)"
            />
          );
        })}

        {/* 교정 화살표 + 각도 텍스트 */}
        {corrections.map((c) => {
          const path = Skia.Path.Make();
          path.moveTo(c.bx, c.by);
          path.lineTo(c.arrowEndX, c.arrowEndY);

          const angle = Math.atan2(c.arrowEndY - c.by, c.arrowEndX - c.bx);
          const headLen = 8;
          const h1x = c.arrowEndX - headLen * Math.cos(angle - 0.4);
          const h1y = c.arrowEndY - headLen * Math.sin(angle - 0.4);
          const h2x = c.arrowEndX - headLen * Math.cos(angle + 0.4);
          const h2y = c.arrowEndY - headLen * Math.sin(angle + 0.4);
          const headPath = Skia.Path.Make();
          headPath.moveTo(c.arrowEndX, c.arrowEndY);
          headPath.lineTo(h1x, h1y);
          headPath.lineTo(h2x, h2y);
          headPath.close();

          const diffText = `${Math.round(c.diff)}°`;

          return (
            <React.Fragment key={`arrow-${c.name}`}>
              <Circle cx={c.bx} cy={c.by} r={8} color={c.color.replace('0.9', '0.25')} />
              <Path path={path} color={c.color} style="stroke" strokeWidth={2.5} />
              <Path path={headPath} color={c.color} style="fill" />
              {font && (
                <SkText x={c.bx + 10} y={c.by - 10} text={diffText} font={font} color={c.color} />
              )}
            </React.Fragment>
          );
        })}
      </Canvas>
    </View>
  );
}
