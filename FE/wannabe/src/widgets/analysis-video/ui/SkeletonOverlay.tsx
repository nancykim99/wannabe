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

// [Phase 1-3] 재생 중 렌더링할 핵심 관절만 필터 (어깨, 팔꿈치, 손목, 엉덩이, 무릎, 발목)
const ESSENTIAL_JOINTS = new Set([11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]);

// 교정 화살표 표시 임계값 (°) — 일시정지 시에만 사용
const ARROW_THRESHOLD = 5;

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
  // [Phase 2-1] 폰트는 일시정지(교정 화살표 표시) 시에만 필요하므로 조건부 생성
  const font = useMemo(() => {
    if (isPlaying) return null;
    try {
      return Skia.Font(undefined, 11);
    } catch {
      return null;
    }
  }, [isPlaying]);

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

    // 골반 중심 계산
    const userHipCenterX = (userHipL.x + userHipR.x) / 2;
    const userHipCenterY = (userHipL.y + userHipR.y) / 2;
    const refHipCenterX = (refHipL.x + refHipR.x) / 2;
    const refHipCenterY = (refHipL.y + refHipR.y) / 2;

    // scaleX: 어깨 너비(좌우 폭) 기준 — 가로 비율 보정
    const userShoulderWidth = Math.abs(userShoulderR.x - userShoulderL.x);
    const refShoulderWidth = Math.abs(refShoulderR.x - refShoulderL.x);
    const scaleX = refShoulderWidth > 0.001 ? userShoulderWidth / refShoulderWidth : 1;

    // scaleY: 몸통 높이(골반~어깨 수직 거리) 기준 — 세로 비율 보정
    const userShoulderCenterY = (userShoulderL.y + userShoulderR.y) / 2;
    const refShoulderCenterY = (refShoulderL.y + refShoulderR.y) / 2;
    const userTorsoHeight = Math.abs(userShoulderCenterY - userHipCenterY);
    const refTorsoHeight = Math.abs(refShoulderCenterY - refHipCenterY);
    const scaleY = refTorsoHeight > 0.001 ? userTorsoHeight / refTorsoHeight : 1;

    return {
      refHipCenterX,
      refHipCenterY,
      userHipCenterX,
      userHipCenterY,
      scaleX,
      scaleY,
    };
  }, [currentFrame, refFrame]);

  // 레퍼런스 좌표를 유저 골반 위치로 이동 + X/Y 개별 스케일 보정하여 화면 좌표로 변환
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

  // [Phase 2-1] 교정 화살표 데이터 계산 — 일시정지 시에만 실행
  const corrections = useMemo(() => {
    // [Phase 1-1 + 2-1] 재생 중에는 교정 화살표 계산을 완전히 스킵하여 연산 부하 제거
    if (isPlaying) return [];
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
  }, [currentFrame, refFrame, zoomX, zoomY, isPlaying]);

  if (!width || !height || !currentFrame) {
    return (
      <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none" />
    );
  }

  return (
    <View style={StyleSheet.absoluteFillObject} onLayout={handleLayout} pointerEvents="none">
      <Canvas style={StyleSheet.absoluteFillObject}>
        {/* 유저 뼈대 — 재생/일시정지 모두 항상 렌더링 */}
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

        {/* [Phase 2-1] 유저 관절 — 일시정지 시에만 전체 렌더, 재생 중에는 핵심 관절만 */}
        {currentFrame.landmarks.map((landmark, idx) => {
          if (!landmark || idx <= 10) return null;
          // [Phase 1-3] 재생 중에는 핵심 관절(어깨, 팔꿈치, 손목, 엉덩이, 무릎, 발목)만 렌더링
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

        {/* ── 레퍼런스 뼈대 (빨간색) — 유저 골반 위치에 정렬하여 렌더링 ── */}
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

        {/* [Phase 2-1] 교정 화살표 + 각도 텍스트 — 일시정지 시에만 렌더링 (재생 중 corrections는 빈 배열) */}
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
