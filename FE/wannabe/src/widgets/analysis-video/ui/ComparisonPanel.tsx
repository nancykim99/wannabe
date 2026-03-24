import type { MotionFrame } from '@/entities/analysis/types/analysis';
import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
import { Canvas, Circle, Line, vec } from '@shopify/react-native-skia';
import React from 'react';
import { Dimensions, ScrollView, StyleSheet, Text, View } from 'react-native';
import Animated, { SlideInLeft, SlideOutLeft } from 'react-native-reanimated';

const BODY_CONNECTIONS = [
  [11, 12],
  [11, 23],
  [12, 24],
  [23, 24],
  [12, 14],
  [14, 16],
  [11, 13],
  [13, 15],
  [24, 26],
  [26, 28],
  [23, 25],
  [25, 27],
];

const BODY_INDICES = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28];

type Props = {
  userFrame: MotionFrame;
  refFrame: MotionFrame;
  jointIdx: number;
  jointName: string;
  phaseName?: string;
  angleDiffs?: FrameAngleDiffs | null;
};

function OverlaidSkeleton({
  userFrame,
  refFrame,
  jointIdx,
  w,
  h,
}: {
  userFrame: MotionFrame;
  refFrame: MotionFrame;
  jointIdx: number;
  w: number;
  h: number;
}) {
  const uLms = userFrame.landmarks;
  const rLms = refFrame.landmarks;

  // 유저 bounding box로 정규화
  const xs = BODY_INDICES.map((i) => uLms[i]?.x ?? 0.5);
  const ys = BODY_INDICES.map((i) => uLms[i]?.y ?? 0.5);
  const minX = Math.min(...xs),
    maxX = Math.max(...xs);
  const minY = Math.min(...ys),
    maxY = Math.max(...ys);
  const rangeX = maxX - minX || 0.01;
  const rangeY = maxY - minY || 0.01;
  const padding = 0.12;
  const scale = Math.min(w / (rangeX + padding), h / (rangeY + padding));
  const offX = (w - rangeX * scale) / 2 - minX * scale;
  const offY = (h - rangeY * scale) / 2 - minY * scale;

  const tx = (x: number) => x * scale + offX;
  const ty = (y: number) => y * scale + offY;

  // 레퍼런스 엉덩이 정합
  const uHip = {
    x: ((uLms[23]?.x ?? 0.5) + (uLms[24]?.x ?? 0.5)) / 2,
    y: ((uLms[23]?.y ?? 0.5) + (uLms[24]?.y ?? 0.5)) / 2,
  };
  const rHip = {
    x: ((rLms[23]?.x ?? 0.5) + (rLms[24]?.x ?? 0.5)) / 2,
    y: ((rLms[23]?.y ?? 0.5) + (rLms[24]?.y ?? 0.5)) / 2,
  };
  const uSW = Math.abs((uLms[11]?.x ?? 0) - (uLms[12]?.x ?? 0));
  const rSW = Math.abs((rLms[11]?.x ?? 0) - (rLms[12]?.x ?? 0));
  const bodyScale = rSW > 0.001 ? Math.max(0.5, Math.min(2.0, uSW / rSW)) : 1;

  const rtx = (lm: { x: number; y: number }) => tx(uHip.x + (lm.x - rHip.x) * bodyScale);
  const rty = (lm: { x: number; y: number }) => ty(uHip.y + (lm.y - rHip.y) * bodyScale);

  return (
    <Canvas style={{ width: w, height: h }}>
      {/* 레퍼런스 스켈레톤 (코발트블루) — 뒤에 */}
      {BODY_CONNECTIONS.map(([a, b], idx) => {
        const la = rLms[a],
          lb = rLms[b];
        if (!la || !lb) return null;
        return (
          <Line
            key={`rb-${idx}`}
            p1={vec(rtx(la), rty(la))}
            p2={vec(rtx(lb), rty(lb))}
            color="rgba(100, 149, 237, 0.7)"
            strokeWidth={3}
          />
        );
      })}
      {BODY_INDICES.map((i) => {
        const lm = rLms[i];
        if (!lm) return null;
        const isTarget = i === jointIdx;
        return (
          <Circle
            key={`rj-${i}`}
            cx={rtx(lm)}
            cy={rty(lm)}
            r={isTarget ? 6 : 3}
            color={isTarget ? 'rgba(255, 220, 50, 0.95)' : 'rgba(100, 149, 237, 0.8)'}
          />
        );
      })}

      {/* 유저 스켈레톤 (녹색) — 앞에 */}
      {BODY_CONNECTIONS.map(([a, b], idx) => {
        const la = uLms[a],
          lb = uLms[b];
        if (!la || !lb) return null;
        return (
          <Line
            key={`ub-${idx}`}
            p1={vec(tx(la.x), ty(la.y))}
            p2={vec(tx(lb.x), ty(lb.y))}
            color="rgba(0, 255, 200, 0.8)"
            strokeWidth={3}
          />
        );
      })}
      {BODY_INDICES.map((i) => {
        const lm = uLms[i];
        if (!lm) return null;
        const isTarget = i === jointIdx;
        return (
          <Circle
            key={`uj-${i}`}
            cx={tx(lm.x)}
            cy={ty(lm.y)}
            r={isTarget ? 6 : 3}
            color={isTarget ? 'rgba(255, 100, 100, 0.95)' : 'rgba(0, 255, 200, 1)'}
          />
        );
      })}
    </Canvas>
  );
}

export default function ComparisonPanel({
  userFrame,
  refFrame,
  jointIdx,
  jointName,
  phaseName,
  angleDiffs,
}: Props) {
  const { width: screenW, height: screenH } = Dimensions.get('window');
  const panelW = screenW * 0.55;
  const canvasH = screenH * 0.3;

  const joints = angleDiffs?.joints ?? [];

  return (
    <Animated.View
      entering={SlideInLeft.duration(300)}
      exiting={SlideOutLeft.duration(200)}
      style={[styles.panel, { width: panelW, height: screenH * 0.85 }]}
    >
      {/* 헤더 */}
      <View style={styles.header}>
        <Text style={styles.phaseName}>{phaseName ?? '분석'}</Text>
        <Text style={styles.alertBadge}>⚠ {jointName}</Text>
      </View>

      {/* 스켈레톤 비교 */}
      <View style={styles.canvasBox}>
        <View style={styles.legendRow}>
          <View style={[styles.dot, { backgroundColor: 'rgba(0, 255, 200, 1)' }]} />
          <Text style={styles.legendText}>나</Text>
          <View
            style={[styles.dot, { backgroundColor: 'rgba(100, 149, 237, 1)', marginLeft: 12 }]}
          />
          <Text style={styles.legendText}>프로</Text>
        </View>
        <OverlaidSkeleton
          userFrame={userFrame}
          refFrame={refFrame}
          jointIdx={jointIdx}
          w={panelW - 24}
          h={canvasH}
        />
      </View>

      {/* 관절별 점수 */}
      <ScrollView style={styles.scoreList} showsVerticalScrollIndicator={false}>
        {joints.map((j) => {
          const score = Math.max(0, 100 - j.diff);
          const isTarget = j.jointIdx === jointIdx;
          return (
            <View key={j.name} style={[styles.scoreRow, isTarget && styles.scoreRowHighlight]}>
              <Text style={[styles.scoreName, isTarget && styles.scoreNameHighlight]}>
                {j.name}
              </Text>
              <View style={styles.barBg}>
                <View
                  style={[
                    styles.barFill,
                    {
                      width: `${score}%`,
                      backgroundColor:
                        score >= 80 ? '#4ade80' : score >= 50 ? '#facc15' : '#ef4444',
                    },
                  ]}
                />
              </View>
              <Text style={[styles.scoreValue, isTarget && styles.scoreValueHighlight]}>
                {score.toFixed(1)}
              </Text>
            </View>
          );
        })}
      </ScrollView>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  panel: {
    position: 'absolute',
    left: 0,
    top: 0,
    backgroundColor: 'rgba(15, 23, 42, 0.88)',
    borderTopRightRadius: 16,
    borderBottomRightRadius: 16,
    padding: 12,
    zIndex: 30,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  phaseName: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  alertBadge: {
    color: '#fbbf24',
    fontSize: 13,
    fontWeight: 'bold',
    backgroundColor: 'rgba(239, 68, 68, 0.3)',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 6,
  },
  canvasBox: {
    backgroundColor: 'rgba(0, 0, 0, 0.3)',
    borderRadius: 12,
    padding: 8,
    marginBottom: 10,
    alignItems: 'center',
  },
  legendRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 4,
  },
  legendText: {
    color: 'rgba(255,255,255,0.7)',
    fontSize: 10,
  },
  scoreList: {
    flex: 1,
  },
  scoreRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 4,
    paddingHorizontal: 4,
    borderRadius: 6,
  },
  scoreRowHighlight: {
    backgroundColor: 'rgba(239, 68, 68, 0.15)',
  },
  scoreName: {
    color: 'rgba(255,255,255,0.8)',
    fontSize: 11,
    width: 65,
  },
  scoreNameHighlight: {
    color: '#fbbf24',
    fontWeight: 'bold',
  },
  barBg: {
    flex: 1,
    height: 8,
    backgroundColor: 'rgba(255,255,255,0.1)',
    borderRadius: 4,
    marginHorizontal: 6,
    overflow: 'hidden',
  },
  barFill: {
    height: '100%',
    borderRadius: 4,
  },
  scoreValue: {
    color: 'rgba(255,255,255,0.7)',
    fontSize: 11,
    width: 38,
    textAlign: 'right',
  },
  scoreValueHighlight: {
    color: '#fbbf24',
    fontWeight: 'bold',
  },
});
