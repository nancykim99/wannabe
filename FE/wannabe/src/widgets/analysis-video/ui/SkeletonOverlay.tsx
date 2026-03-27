import { JOINT_ANGLE_DEFS, calcAngleDeg } from '@/entities/analysis/lib/jointAngle';
import type { MotionFrame } from '@/entities/analysis/types/analysis';
import { Canvas, Circle, Line, Path, Skia, vec } from '@shopify/react-native-skia';
import React, { useCallback, useMemo, useState } from 'react';
import { LayoutChangeEvent, StyleSheet, Text, View } from 'react-native';

import { overlayStyles } from './SkeletonOverlay.styles';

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

// bone index → 신체 부위 매핑 (최대 오차 범위 계산용)
const BONE_REGION: Record<string, string> = {
  '11-13': '왼팔',
  '13-15': '왼팔',
  '15-17': '왼팔',
  '15-19': '왼팔',
  '15-21': '왼팔',
  '17-19': '왼팔',
  '12-14': '오른팔',
  '14-16': '오른팔',
  '16-18': '오른팔',
  '16-20': '오른팔',
  '16-22': '오른팔',
  '18-20': '오른팔',
  '23-25': '왼다리',
  '25-27': '왼다리',
  '27-29': '왼다리',
  '27-31': '왼다리',
  '29-31': '왼다리',
  '24-26': '오른다리',
  '26-28': '오른다리',
  '28-30': '오른다리',
  '28-32': '오른다리',
  '32-30': '오른다리',
  '11-12': '상체',
  '11-23': '상체',
  '12-24': '상체',
  '23-24': '상체',
};

// 각도 피드백 방향 정의: [userAngle < refAngle 일 때, userAngle > refAngle 일 때]
const ANGLE_DIRECTION: Record<string, [string, string]> = {
  왼어깨: ['올리세요', '내리세요'],
  오른어깨: ['올리세요', '내리세요'],
  왼팔꿈치: ['펴세요', '굽히세요'],
  오른팔꿈치: ['펴세요', '굽히세요'],
  왼손목: ['접으세요', '펼쳐주세요'],
  오른손목: ['접으세요', '펼쳐주세요'],
  왼엉덩이: ['열어주세요', '닫아주세요'],
  오른엉덩이: ['열어주세요', '닫아주세요'],
  왼무릎: ['펴세요', '굽히세요'],
  오른무릎: ['펴세요', '굽히세요'],
  왼발목: ['열어주세요', '닫아주세요'],
  오른발목: ['열어주세요', '닫아주세요'],
};

// bone-gap 사각형 면적 계산 (Shoelace formula)
function quadArea(
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  x3: number,
  y3: number,
  x4: number,
  y4: number,
): number {
  return (
    0.5 * Math.abs(x1 * y2 - x2 * y1 + x2 * y3 - x3 * y2 + x3 * y4 - x4 * y3 + x4 * y1 - x1 * y4)
  );
}

// 영역별 랜드마크 인덱스 (중심점 계산용)
const REGION_LANDMARKS: Record<string, number[]> = {
  왼팔: [11, 13, 15],
  오른팔: [12, 14, 16],
  왼다리: [23, 25, 27],
  오른다리: [24, 26, 28],
  상체: [11, 12, 23, 24],
};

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

      // Shoelace formula로 사각형 면적 계산
      const area = quadArea(
        zoomX(uS.x),
        zoomY(uS.y),
        zoomX(uE.x),
        zoomY(uE.y),
        refX(rE.x),
        refY(rE.y),
        refX(rS.x),
        refY(rS.y),
      );

      return { idx, path, startIdx, endIdx, area };
    }).filter(Boolean) as {
      idx: number;
      path: ReturnType<typeof Skia.Path.Make>;
      startIdx: number;
      endIdx: number;
      area: number;
    }[];
  }, [currentFrame, refFrame, refTransform, zoomX, zoomY, refX, refY, isPlaying]);

  // ── 오버레이 텍스트 데이터 — 일시정지 시에만 계산 ──
  const overlayInfo = useMemo(() => {
    if (isPlaying || !currentFrame || !refFrame) return null;

    // 1. 오차 최대 범위 (부위별 면적 합산)
    const regionAreas: Record<string, number> = {};
    for (const g of gapPaths) {
      const key = `${g.startIdx}-${g.endIdx}`;
      const region = BONE_REGION[key] || '기타';
      regionAreas[region] = (regionAreas[region] || 0) + g.area;
    }
    let maxRegion = '';
    let maxArea = 0;
    for (const [region, area] of Object.entries(regionAreas)) {
      if (area > maxArea) {
        maxArea = area;
        maxRegion = region;
      }
    }

    // 2. 각 관절 각도 차이 + 화살표 데이터 수집
    const ARROW_THRESHOLD = 5;
    const arrows: {
      name: string;
      bx: number;
      by: number;
      arrowEndX: number;
      arrowEndY: number;
      diff: number;
      color: string;
    }[] = [];
    let worstName = '';
    let worstDiff = 0;
    let worstUserAng = 0;
    let worstRefAng = 0;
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
      if (diff > worstDiff) {
        worstDiff = diff;
        worstName = name;
        worstUserAng = userAng;
        worstRefAng = refAng;
      }
    }

    // 오차 최대 관절에만 화살표 생성
    if (worstDiff >= ARROW_THRESHOLD && worstName) {
      for (const [name, , bIdx, cIdx] of JOINT_ANGLE_DEFS) {
        if (name !== worstName) continue;
        const uB = currentFrame.landmarks[bIdx];
        const uC = currentFrame.landmarks[cIdx];
        const rB = refFrame.landmarks[bIdx];
        const rC = refFrame.landmarks[cIdx];
        if (!uB || !uC || !rB || !rC) break;
        const bx = zoomX(uB.x),
          by = zoomY(uB.y);
        const cx = zoomX(uC.x),
          cy = zoomY(uC.y);
        const userAngleBC = Math.atan2(cy - by, cx - bx);
        const refAngleBC = Math.atan2(rC.y - rB.y, rC.x - rB.x);
        const userAngleBCRaw = Math.atan2(uC.y - uB.y, uC.x - uB.x);
        const deltaAngle = refAngleBC - userAngleBCRaw;
        const arrowAngle = userAngleBC + deltaAngle * 0.5;
        const arrowLen = 25;
        arrows.push({
          name,
          bx,
          by,
          arrowEndX: cx + Math.cos(arrowAngle) * arrowLen,
          arrowEndY: cy + Math.sin(arrowAngle) * arrowLen,
          diff: worstDiff,
          color: worstDiff > 15 ? 'rgba(239, 68, 68, 0.9)' : 'rgba(250, 204, 21, 0.9)',
        });
        break;
      }
    }

    // 3. 오차 최대 범위 위치 피드백
    let regionFeedback = '';
    let regionCenterX = 0;
    let regionCenterY = 0;
    if (maxRegion && REGION_LANDMARKS[maxRegion]) {
      const indices = REGION_LANDMARKS[maxRegion];
      let uCx = 0,
        uCy = 0,
        rCx = 0,
        rCy = 0;
      let count = 0;
      for (const i of indices) {
        const u = currentFrame.landmarks[i];
        const r = refFrame.landmarks[i];
        if (!u || !r) continue;
        uCx += u.x;
        uCy += u.y;
        rCx += r.x;
        rCy += r.y;
        count++;
      }
      if (count > 0) {
        uCx /= count;
        uCy /= count;
        rCx /= count;
        rCy /= count;
        const refCxScreen = refTransform
          ? refTransform.userHipCenterX + (rCx - refTransform.refHipCenterX) * refTransform.scaleX
          : rCx;
        const refCyScreen = refTransform
          ? refTransform.userHipCenterY + (rCy - refTransform.refHipCenterY) * refTransform.scaleY
          : rCy;
        const dx = uCx - refCxScreen;
        const dy = uCy - refCyScreen;
        const threshold = 0.02;
        if (Math.abs(dx) > threshold || Math.abs(dy) > threshold) {
          regionCenterX = zoomX(uCx);
          regionCenterY = zoomY(uCy);
          const side = maxRegion.includes('팔')
            ? '팔'
            : maxRegion.includes('다리')
              ? '다리'
              : '상체';
          if (Math.abs(dy) >= Math.abs(dx)) {
            regionFeedback =
              dy > 0
                ? `${maxRegion}${side === '상체' ? '를' : '을'} 더 올리세요`
                : `${maxRegion}${side === '상체' ? '를' : '을'} 더 내리세요`;
          } else {
            regionFeedback =
              dx > 0
                ? `${maxRegion}${side === '상체' ? '를' : '을'} 더 왼쪽으로 펼쳐주세요`
                : `${maxRegion}${side === '상체' ? '를' : '을'} 더 오른쪽으로 펼쳐주세요`;
          }
        }
      }
    }

    // 4. 각도 피드백 메시지 — 회전 방향 + 각도 포함
    let feedback = '자세가 잘 맞아요! 👍';
    let shortFeedback = '';
    if (worstDiff >= 5 && worstName) {
      const dirs = ANGLE_DIRECTION[worstName];
      const deg = Math.round(worstDiff);
      // '시계방향' 형태보다 인체 구조에 직관적인 '바깥쪽으로' / '안쪽으로' 표현 사용
      const rotation = worstUserAng < worstRefAng ? '바깥쪽으로' : '안쪽으로';
      if (dirs) {
        const dir = worstUserAng < worstRefAng ? dirs[0] : dirs[1];
        feedback = `${rotation} ${deg}° ${dir}`;
        shortFeedback = `${rotation} ${deg}° ${dir}`;
      } else {
        feedback = `${rotation} ${deg}° 만큼 돌려주세요`;
        shortFeedback = `${rotation} ${deg}° 돌려주세요`;
      }
    }

    return {
      maxRegion: maxRegion || '-',
      regionFeedback,
      regionCenterX,
      regionCenterY,
      worstJoint: worstName || '-',
      worstDiff: Math.round(worstDiff),
      feedback,
      shortFeedback,
      arrows,
    };
  }, [currentFrame, refFrame, refTransform, gapPaths, isPlaying, zoomX, zoomY]);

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

        {/* ── 교정 화살표 — 일시정지 시 각 관절에 방향 표시 ── */}
        {overlayInfo?.arrows.map((a) => {
          // 화살표 본체 (관절 C점 → 보정 방향)
          const cx = a.bx + (a.arrowEndX - a.bx) * 0.6;
          const cy = a.by + (a.arrowEndY - a.by) * 0.6;
          // 화살표 머리 (화살촉)
          const angle = Math.atan2(a.arrowEndY - cy, a.arrowEndX - cx);
          const headLen = 8;
          const h1x = a.arrowEndX - headLen * Math.cos(angle - 0.4);
          const h1y = a.arrowEndY - headLen * Math.sin(angle - 0.4);
          const h2x = a.arrowEndX - headLen * Math.cos(angle + 0.4);
          const h2y = a.arrowEndY - headLen * Math.sin(angle + 0.4);
          return (
            <React.Fragment key={`arrow-${a.name}`}>
              <Line
                p1={vec(cx, cy)}
                p2={vec(a.arrowEndX, a.arrowEndY)}
                color={a.color}
                strokeWidth={2.5}
              />
              <Line
                p1={vec(a.arrowEndX, a.arrowEndY)}
                p2={vec(h1x, h1y)}
                color={a.color}
                strokeWidth={2.5}
              />
              <Line
                p1={vec(a.arrowEndX, a.arrowEndY)}
                p2={vec(h2x, h2y)}
                color={a.color}
                strokeWidth={2.5}
              />
            </React.Fragment>
          );
        })}
      </Canvas>

      {/* ── 범례 (Legend) — 화면 상단 중앙 ── */}
      <View style={overlayStyles.legendBox}>
        <View style={overlayStyles.legendItem}>
          <View style={[overlayStyles.legendDot, { backgroundColor: 'rgba(0, 255, 200, 1)' }]} />
          <Text style={overlayStyles.legendText}>내자세</Text>
        </View>
        <View style={overlayStyles.legendItem}>
          <View style={[overlayStyles.legendDot, { backgroundColor: 'rgba(255, 80, 80, 0.9)' }]} />
          <Text style={overlayStyles.legendText}>워너비</Text>
        </View>
      </View>

      {/* 시간 및 최대 오차 부위를 보여주던 우측 카드 패널 제거 (미니멀 UI 적용) */}

      {/* ── 관절 즉각 툴팁 (In-place Tooltip) ── */}
      {!isPlaying &&
        overlayInfo &&
        overlayInfo.arrows.map((a, i) => {
          // [화면 벗어남 방지 로직 (Smart Positioning)]
          // 타겟 관절 좌표가 화면의 우측 60% 영역을 넘어갈 경우, 말풍선이 화면 밖으로 잘리는 것을 막기 위해 왼쪽으로 뻗어 나오게 렌더링 방향을 자동 전환합니다.
          const isRightSide = a.bx > width * 0.45;

          // [긴 텍스트 잘림 방지 (Dynamic Max-Width)]
          // 방향을 전환했음에도 텍스트가 너무 길어 반대편 화면 가장자리를 침범할 경우를 대비하여 툴팁의 최대 너비를 화면 여백만큼 제한합니다.
          const maxAllowedWidth = isRightSide ? a.bx - 40 : width - a.bx - 40;

          return (
            <View
              key={`tooltip-${i}`}
              style={{
                position: 'absolute',
                ...(isRightSide ? { right: width - a.bx + 20 } : { left: a.bx + 20 }),
                // [동적 Y축 격리] 범위의 중심점보다 실제 위치가 더 밑에 있으면 더 아래쪽으로, 위에 있으면 더 위쪽으로 도망갑니다.
                top:
                  overlayInfo.regionFeedback && a.by > overlayInfo.regionCenterY
                    ? a.by + 40
                    : a.by - 40,
                maxWidth: maxAllowedWidth,
                backgroundColor: 'rgba(30, 30, 40, 0.7)',
                paddingHorizontal: 8,
                paddingVertical: 6,
                borderRadius: 6,
                borderWidth: 1,
                borderColor: 'rgba(30, 30, 40, 0.7)',
              }}
            >
              <Text style={{ color: 'white', fontSize: 13, fontWeight: '700' }}>
                {overlayInfo.worstJoint} {overlayInfo.shortFeedback}
              </Text>
            </View>
          );
        })}

      {/* ── 범위(Region) 즉각 툴팁 ── */}
      {!isPlaying && overlayInfo && overlayInfo.regionFeedback
        ? (() => {
            // [동적 Y축 레이어 격리 (Dynamic Y-Axis Isolation)]
            // 마주보기 충돌(Head-on Collision) 시 화면 높이 역전으로 인해 상/하단이 다시 겹치는 현상을 방지하고자,
            // 관절 툴팁의 Y좌표와 실시간으로 높나지를 비교해 무조건 서로 반대편으로 멀어지도록 동적으로 상/하 앵커를 결정합니다.
            let topPosition = overlayInfo.regionCenterY + 45;
            if (overlayInfo.arrows.length > 0) {
              const jointY = overlayInfo.arrows[0].by;
              // 범위 중심점이 관절보다 더 위에 있다면 위쪽(-45)으로, 관절보다 더 아래에 있다면 역으로 아래쪽(+45)으로 도망갑니다.
              topPosition =
                overlayInfo.regionCenterY <= jointY
                  ? overlayInfo.regionCenterY - 45
                  : overlayInfo.regionCenterY + 45;
            }

            // [화면 벗어남 방지 로직 (Smart Positioning)]
            // 범위 피드백 툴팁 역시 화면 우측 영역을 넘어갈 경우, 시야 밖으로의 잘림을 방지하기 위해 꼬리를 오른쪽에 두고 말풍선이 왼쪽으로 뻗게 처리합니다.
            const isRightSide = overlayInfo.regionCenterX > width * 0.45;

            // [긴 텍스트 잘림 방지 (Dynamic Max-Width)]
            // 남은 화면 여백을 계산해 최대 너비(maxWidth)를 제한하여, 텍스트가 화면을 벗어나지 않고 자연스럽게 두 줄로 접히도록(text-wrap) 유도합니다.
            const maxAllowedWidth = isRightSide
              ? overlayInfo.regionCenterX - 40
              : width - overlayInfo.regionCenterX - 40;

            return (
              <View
                style={{
                  position: 'absolute',
                  ...(isRightSide
                    ? { right: width - overlayInfo.regionCenterX + 20 }
                    : { left: overlayInfo.regionCenterX + 20 }),
                  top: topPosition,
                  maxWidth: maxAllowedWidth,
                  backgroundColor: 'rgba(30, 30, 40, 0.7)',
                  paddingHorizontal: 8,
                  paddingVertical: 6,
                  borderRadius: 6,
                  borderWidth: 1,
                  borderColor: 'rgba(30, 30, 40, 0.7)',
                }}
              >
                <Text style={{ color: 'white', fontSize: 13, fontWeight: '700' }}>
                  {overlayInfo.regionFeedback}
                </Text>
              </View>
            );
          })()
        : null}
    </View>
  );
}
