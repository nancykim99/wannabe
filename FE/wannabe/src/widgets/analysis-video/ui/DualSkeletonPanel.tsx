import type { MotionFrame } from '@/entities/analysis/types/analysis';
import { Canvas, Circle, Line, vec } from '@shopify/react-native-skia';
import React, { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';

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

const CANVAS_W = 90;
const CANVAS_H = 210;

type Props = {
  userFrames?: MotionFrame[];
  refFrames?: MotionFrame[];
  currentTimeSec: number;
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

function MiniSkeleton({
  frame,
  color,
  w,
  h,
}: {
  frame: MotionFrame;
  color: string;
  w: number;
  h: number;
}) {
  // Center the skeleton: compute bounding box and offset
  const lms = frame.landmarks;
  const bodyIndices = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28];
  const xs = bodyIndices.map((i) => lms[i]?.x ?? 0.5);
  const ys = bodyIndices.map((i) => lms[i]?.y ?? 0.5);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);

  const rangeX = maxX - minX || 0.01;
  const rangeY = maxY - minY || 0.01;
  const padding = 0.1;
  const scale = Math.min(w / (rangeX + padding), h / (rangeY + padding));
  const offX = (w - rangeX * scale) / 2 - minX * scale;
  const offY = (h - rangeY * scale) / 2 - minY * scale;

  const tx = (x: number) => x * scale + offX;
  const ty = (y: number) => y * scale + offY;

  return (
    <Canvas style={{ width: w, height: h }}>
      {BODY_CONNECTIONS.map(([a, b], idx) => {
        const la = lms[a];
        const lb = lms[b];
        if (!la || !lb) return null;
        return (
          <Line
            key={`l-${idx}`}
            p1={vec(tx(la.x), ty(la.y))}
            p2={vec(tx(lb.x), ty(lb.y))}
            color={color}
            strokeWidth={2}
          />
        );
      })}
      {bodyIndices.map((i) => {
        const lm = lms[i];
        if (!lm) return null;
        return <Circle key={`c-${i}`} cx={tx(lm.x)} cy={ty(lm.y)} r={2.5} color={color} />;
      })}
    </Canvas>
  );
}

export default function DualSkeletonPanel({ userFrames, refFrames, currentTimeSec }: Props) {
  const userFrame = useMemo(
    () => (userFrames ? findClosestFrame(userFrames, currentTimeSec) : null),
    [userFrames, currentTimeSec],
  );

  const refFrame = useMemo(
    () => (refFrames ? findClosestFrame(refFrames, currentTimeSec) : null),
    [refFrames, currentTimeSec],
  );

  if (!userFrame || !refFrame) return null;

  return (
    <View style={styles.panel}>
      <View style={styles.halfBox}>
        <Text style={styles.label}>나</Text>
        <MiniSkeleton frame={userFrame} color="rgba(0, 255, 200, 0.9)" w={CANVAS_W} h={CANVAS_H} />
      </View>
      <View style={styles.divider} />
      <View style={styles.halfBox}>
        <Text style={styles.label}>프로</Text>
        <MiniSkeleton frame={refFrame} color="rgba(255, 255, 255, 0.7)" w={CANVAS_W} h={CANVAS_H} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  panel: {
    position: 'absolute',
    top: 100,
    right: 8,
    width: 180,
    height: 250,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 6,
    paddingVertical: 4,
    zIndex: 20,
  },
  halfBox: {
    flex: 1,
    alignItems: 'center',
  },
  divider: {
    width: 1,
    height: '80%',
    backgroundColor: 'rgba(255, 255, 255, 0.15)',
  },
  label: {
    color: '#fff',
    fontSize: 9,
    fontWeight: 'bold',
    marginBottom: 2,
  },
});
