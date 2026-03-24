import React from 'react';
import { StyleSheet, Text } from 'react-native';
import Animated, { FadeIn, FadeOut } from 'react-native-reanimated';
import type { MotionFrame } from '@/entities/analysis/types/analysis';

type Props = {
  jointName: string;
  jointIdx: number;
  frame: MotionFrame;
  videoWidth: number;
  videoHeight: number;
};

/**
 * 관절 위치 옆에 떠오르는 경고 태그.
 * 스켈레톤 위의 해당 관절(jointIdx) 랜드마크 좌표에 배치됩니다.
 */
export default function JointHighlightTag({
  jointName,
  jointIdx,
  frame,
  videoWidth,
  videoHeight,
}: Props) {
  const lm = frame.landmarks[jointIdx];
  if (!lm) return null;

  const cx = lm.x * videoWidth;
  const cy = lm.y * videoHeight;

  return (
    <Animated.View
      entering={FadeIn.duration(400)}
      exiting={FadeOut.duration(300)}
      style={[
        styles.tag,
        {
          left: cx + 10,
          top: cy - 14,
        },
      ]}
    >
      <Text style={styles.tagText}>⚠ {jointName}</Text>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  tag: {
    position: 'absolute',
    backgroundColor: 'rgba(239, 68, 68, 0.9)',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
    zIndex: 50,
  },
  tagText: {
    color: '#fff',
    fontSize: 11,
    fontWeight: 'bold',
  },
});
