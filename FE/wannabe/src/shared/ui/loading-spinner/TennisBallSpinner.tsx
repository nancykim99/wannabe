import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';

import { styles } from './TennisBallSpinner.styles';
import Animated, {
  useSharedValue,
  useAnimatedStyle,
  withRepeat,
  withSequence,
  withTiming,
  withDelay,
  Easing,
} from 'react-native-reanimated';

type Props = {
  size?: number;
  ballCount?: number;
  message?: string;
};

const BALL_COLOR = '#CCFF00';
const BOUNCE_HEIGHT = 60;
const DURATION = 400;

function TennisBall({ size, delay, color }: { size: number; delay: number; color: string }) {
  const translateY = useSharedValue(0);
  const scaleX = useSharedValue(1);
  const scaleY = useSharedValue(1);
  const shadowOpacity = useSharedValue(0.3);
  const shadowScaleX = useSharedValue(1);

  useEffect(() => {
    translateY.value = withDelay(
      delay,
      withRepeat(
        withSequence(
          withTiming(-BOUNCE_HEIGHT, { duration: DURATION, easing: Easing.out(Easing.quad) }),
          withTiming(0, { duration: DURATION, easing: Easing.in(Easing.quad) }),
        ),
        -1,
        false,
      ),
    );

    scaleX.value = withDelay(
      delay,
      withRepeat(
        withSequence(
          withTiming(1, { duration: DURATION }),
          withTiming(1.3, { duration: 60, easing: Easing.out(Easing.quad) }),
          withTiming(1, { duration: 60 }),
          withTiming(1, { duration: DURATION - 120 }),
        ),
        -1,
        false,
      ),
    );

    scaleY.value = withDelay(
      delay,
      withRepeat(
        withSequence(
          withTiming(1, { duration: DURATION }),
          withTiming(0.7, { duration: 60, easing: Easing.out(Easing.quad) }),
          withTiming(1, { duration: 60 }),
          withTiming(1, { duration: DURATION - 120 }),
        ),
        -1,
        false,
      ),
    );

    shadowOpacity.value = withDelay(
      delay,
      withRepeat(
        withSequence(
          withTiming(0.08, { duration: DURATION, easing: Easing.out(Easing.quad) }),
          withTiming(0.3, { duration: DURATION, easing: Easing.in(Easing.quad) }),
        ),
        -1,
        false,
      ),
    );

    shadowScaleX.value = withDelay(
      delay,
      withRepeat(
        withSequence(
          withTiming(0.5, { duration: DURATION, easing: Easing.out(Easing.quad) }),
          withTiming(1, { duration: DURATION, easing: Easing.in(Easing.quad) }),
        ),
        -1,
        false,
      ),
    );
  }, []);

  const ballStyle = useAnimatedStyle(() => ({
    transform: [
      { translateY: translateY.value },
      { scaleX: scaleX.value },
      { scaleY: scaleY.value },
    ],
  }));

  const shadowStyle = useAnimatedStyle(() => ({
    opacity: shadowOpacity.value,
    transform: [{ scaleX: shadowScaleX.value }],
  }));

  const cW = size * 0.44;
  const cH = size * 0.64;
  const cRadius = size * 0.32;
  const seamWidth = size * 0.07;
  const cTop = (size - cH) / 2;
  const seamRotate = '-12deg';

  return (
    <View style={styles.ballWrapper}>
      <Animated.View style={[ballStyle]}>
        <View
          style={[
            styles.ball,
            { width: size, height: size, borderRadius: size / 2, backgroundColor: color },
          ]}
        >
          {/* 왼쪽 C-커브 그림자 ) */}
          <View
            style={{
              position: 'absolute',
              width: cW,
              height: cH,
              borderRightWidth: seamWidth,
              borderRightColor: 'rgba(0,0,0,0.45)',
              borderTopColor: 'transparent',
              borderBottomColor: 'transparent',
              borderLeftColor: 'transparent',
              borderRadius: cRadius,
              top: cTop,
              left: -size * 0.25,
              transform: [{ rotate: seamRotate }],
            }}
          />
          {/* 왼쪽 C-커브 ) */}
          <View
            style={{
              position: 'absolute',
              width: cW,
              height: cH,
              borderRightWidth: seamWidth,
              borderRightColor: 'rgba(255,255,255,0.95)',
              borderTopColor: 'transparent',
              borderBottomColor: 'transparent',
              borderLeftColor: 'transparent',
              borderRadius: cRadius,
              top: cTop,
              left: -size * 0.27,
              transform: [{ rotate: seamRotate }],
            }}
          />

          {/* 오른쪽 C-커브 그림자 ( */}
          <View
            style={{
              position: 'absolute',
              width: cW,
              height: cH,
              borderLeftWidth: seamWidth,
              borderLeftColor: 'rgba(0,0,0,0.45)',
              borderTopColor: 'transparent',
              borderBottomColor: 'transparent',
              borderRightColor: 'transparent',
              borderRadius: cRadius,
              top: cTop,
              right: -size * 0.26,
              transform: [{ rotate: seamRotate }],
            }}
          />
          {/* 오른쪽 C-커브 ( */}
          <View
            style={{
              position: 'absolute',
              width: cW,
              height: cH,
              borderLeftWidth: seamWidth,
              borderLeftColor: 'rgba(255,255,255,0.95)',
              borderTopColor: 'transparent',
              borderBottomColor: 'transparent',
              borderRightColor: 'transparent',
              borderRadius: cRadius,
              top: cTop,
              right: -size * 0.27,
              transform: [{ rotate: seamRotate }],
            }}
          />
        </View>
      </Animated.View>

      <Animated.View
        style={[
          styles.shadow,
          { width: size * 0.8, height: size * 0.15, borderRadius: size * 0.4 },
          shadowStyle,
        ]}
      />
    </View>
  );
}

const DOTS = ['.', '..', '...'];

export default function TennisBallSpinner({ size = 36, ballCount = 3, message }: Props) {
  const balls = Array.from({ length: ballCount }, (_, i) => i);
  const [dotIndex, setDotIndex] = useState(0);

  useEffect(() => {
    if (!message) return;
    const interval = setInterval(() => {
      setDotIndex((prev) => (prev + 1) % DOTS.length);
    }, 500);
    return () => clearInterval(interval);
  }, [message]);

  return (
    <View style={styles.container}>
      <View style={styles.row}>
        {balls.map((i) => (
          <TennisBall key={i} size={size} delay={i * 150} color={BALL_COLOR} />
        ))}
      </View>
      {message && (
        <Text style={styles.message}>
          {message}
          {DOTS[dotIndex]}
        </Text>
      )}
    </View>
  );
}
