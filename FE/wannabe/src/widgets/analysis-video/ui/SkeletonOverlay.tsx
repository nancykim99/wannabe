import type { MotionFrame } from '@/entities/analysis/types/analysis';
import { Canvas, Circle, Line, Path, Skia, vec } from '@shopify/react-native-skia';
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

// [Phase 1-3] 재생 중 렌더링할 핵심 관절만 필터 (어깨, 팔꿈치, 손목, 엉덩이, 무릎, 발목)
const ESSENTIAL_JOINTS = new Set([11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]);

type Props = {
  frames?: MotionFrame[];
  currentTimeSec: number;
  refFrame?: MotionFrame | null;
  // [Phase 2-1] 재생 상태에 따라 렌더링 모드를 분리하기 위한 prop
  isPlaying?: boolean;
};

export default function SkeletonOverlay({
  frames,
  currentTimeSec,
  refFrame,
  isPlaying = false,
}: Props) {
  const [layout, setLayout] = useState({ width: 0, height: 0 });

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

  const zoomX = useCallback((x: number) => x * width, [width]);
  const zoomY = useCallback((y: number) => y * height, [height]);

  // ── 레퍼런스 스켈레톤 오프셋 + X/Y 분리 스케일 계산 ──
  const refTransform = useMemo(() => {
    if (!currentFrame || !refFrame) return null;
    const userHipL = currentFrame.landmarks[23];
    const userHipR = currentFrame.landmarks[24];
    const userShoulderL = currentFrame.landmarks[11];
    const userShoulderR = currentFrame.landmarks[12];
    const refHipL = refFrame.landmarks[23];
    const refHipR = refFrame.landmarks[24];
    const refShoulderL = refFrame.landmarks[11];
    const refShoulderR = refFrame.landmarks[12];
    if (!userHipL || !userHipR || !userShoulderL || !userShoulderR) return null;
    if (!refHipL || !refHipR || !refShoulderL || !refShoulderR) return null;

    const userHipCenterX = (userHipL.x + userHipR.x) / 2;
    const userHipCenterY = (userHipL.y + userHipR.y) / 2;
    const refHipCenterX = (refHipL.x + refHipR.x) / 2;
    const refHipCenterY = (refHipL.y + refHipR.y) / 2;

    const userShoulderWidth = Math.abs(userShoulderR.x - userShoulderL.x);
    const refShoulderWidth = Math.abs(refShoulderR.x - refShoulderL.x);
    const scaleX = refShoulderWidth > 0.001 ? userShoulderWidth / refShoulderWidth : 1;

    const userShoulderCenterY = (userShoulderL.y + userShoulderR.y) / 2;
    const refShoulderCenterY = (refShoulderL.y + refShoulderR.y) / 2;
    const userTorsoHeight = Math.abs(userShoulderCenterY - userHipCenterY);
    const refTorsoHeight = Math.abs(refShoulderCenterY - refHipCenterY);
    const scaleY = refTorsoHeight > 0.001 ? userTorsoHeight / refTorsoHeight : 1;

    return { refHipCenterX, refHipCenterY, userHipCenterX, userHipCenterY, scaleX, scaleY };
  }, [currentFrame, refFrame]);

  const refX = useCallback(
    (x: number) => {
      if (!refTransform) return zoomX(x);
      const { refHipCenterX, userHipCenterX, scaleX } = refTransform;
      return zoomX(userHipCenterX + (x - refHipCenterX) * scaleX);
    },
    [zoomX, refTransform],
  );
  const refY = useCallback(
    (y: number) => {
      if (!refTransform) return zoomY(y);
      const { refHipCenterY, userHipCenterY, scaleY } = refTransform;
      return zoomY(userHipCenterY + (y - refHipCenterY) * scaleY);
    },
    [zoomY, refTransform],
  );

  // ── 뼈대별 차이 면적 (bone-gap quad) — 일시정지 시에만 계산 ──
  // 각 본(bone) 연결마다 유저_시작→유저_끝→레퍼런스_끝→레퍼런스_시작 사각형 생성
  // 자세가 같으면 면적=0(안 보임), 다르면 차이만큼 색칠됨
  const gapPaths = useMemo(() => {
    if (isPlaying || !currentFrame || !refFrame || !refTransform) return [];

    return POSE_CONNECTIONS.map(([startIdx, endIdx], idx) => {
      const uS = currentFrame.landmarks[startIdx];
      const uE = currentFrame.landmarks[endIdx];
      const rS = refFrame.landmarks[startIdx];
      const rE = refFrame.landmarks[endIdx];
      if (!uS || !uE || !rS || !rE) return null;

      const path = Skia.Path.Make();
      // 유저 시작 → 유저 끝 → 레퍼런스 끝 → 레퍼런스 시작 → 닫기
      path.moveTo(zoomX(uS.x), zoomY(uS.y));
      path.lineTo(zoomX(uE.x), zoomY(uE.y));
      path.lineTo(refX(rE.x), refY(rE.y));
      path.lineTo(refX(rS.x), refY(rS.y));
      path.close();

      return { idx, path };
    }).filter(Boolean) as { idx: number; path: ReturnType<typeof Skia.Path.Make> }[];
  }, [currentFrame, refFrame, refTransform, zoomX, zoomY, refX, refY, isPlaying]);

  if (!width || !height || !currentFrame) {
    return (
      <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none" />
    );
  }

  return (
    <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none">
      <Canvas style={StyleSheet.absoluteFillObject}>
        {/* 뼈대별 차이 면적 — 일시정지 시에만 렌더링 (뼈대 아래에 깔리도록 먼저 렌더) */}
        {gapPaths.map((g) => (
          <Path key={`gap-${g.idx}`} path={g.path} color="rgba(255, 2, 2, 0.7)" style="fill" />
        ))}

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
          if (isPlaying && !ESSENTIAL_JOINTS.has(idx)) return null;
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

        {/* 레퍼런스 뼈대 */}
        {refFrame &&
          refTransform &&
          POSE_CONNECTIONS.map(([startIdx, endIdx], idx) => {
            const start = refFrame.landmarks[startIdx];
            const end = refFrame.landmarks[endIdx];
            if (!start || !end) return null;
            return (
              <Line
                key={`ref-bone-${idx}`}
                p1={vec(refX(start.x), refY(start.y))}
                p2={vec(refX(end.x), refY(end.y))}
                color="rgba(255, 80, 80, 0.7)"
                strokeWidth={2}
              />
            );
          })}

        {/* 레퍼런스 관절 — 일시정지 시에만 렌더링 */}
        {!isPlaying &&
          refFrame &&
          refTransform &&
          refFrame.landmarks.map((landmark, idx) => {
            if (!landmark || idx <= 10) return null;
            return (
              <Circle
                key={`ref-joint-${idx}`}
                cx={refX(landmark.x)}
                cy={refY(landmark.y)}
                r={3}
                color="rgba(255, 80, 80, 0.9)"
              />
            );
          })}
      </Canvas>
    </View>
  );
}
