import { useEffect, useRef } from 'react';
import { Animated, StyleSheet, View } from 'react-native';

type Props = {
  current: number;
  total: number;
};

export default function StepProgressBar({ current, total }: Props) {
  const animatedWidth = useRef(new Animated.Value((current - 1) / total)).current;

  useEffect(() => {
    Animated.timing(animatedWidth, {
      toValue: current / total,
      duration: 500,
      useNativeDriver: false,
    }).start();
  }, [animatedWidth, current, total]);

  return (
    <View style={styles.track}>
      <Animated.View
        style={[
          styles.fill,
          {
            width: animatedWidth.interpolate({
              inputRange: [0, 1],
              outputRange: ['0%', '100%'],
            }),
          },
        ]}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  track: {
    height: 3,
    marginHorizontal: 35,
    backgroundColor: 'rgba(255, 255, 255, 0.15)',
  },
  fill: {
    height: 3,
    backgroundColor: '#DFFF00',
  },
});
