import React from 'react';
import { Dimensions, StyleSheet, Text } from 'react-native';
import Animated, { FadeIn, FadeOut } from 'react-native-reanimated';

type Props = {
  jointName: string;
  jointIdx: number;
};

/**
 * 화면 상단 중앙에 뜨는 경고 태그.
 */
export default function JointHighlightTag({ jointName }: Props) {
  const screenW = Dimensions.get('window').width;

  return (
    <Animated.View
      entering={FadeIn.duration(400)}
      exiting={FadeOut.duration(300)}
      style={[
        styles.tag,
        {
          left: screenW / 2 - 60,
          top: 48,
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
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 10,
    zIndex: 50,
    minWidth: 120,
    alignItems: 'center',
  },
  tagText: {
    color: '#fff',
    fontSize: 13,
    fontWeight: 'bold',
  },
});
