import { useEffect } from 'react';
import { View } from 'react-native';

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

  const seamW = size * 0.68;
  const seamH = size * 0.48;
  const seamRadius = size * 0.38;
  const seamWidth = size * 0.055;

  return (
    <View style={styles.ballWrapper}>
      <Animated.View style={[ballStyle]}>
        <View
          style={[
            styles.ball,
            { width: size, height: size, borderRadius: size / 2, backgroundColor: color },
          ]}
        >
          {/* 상단 S-커브 심: 위로 볼록한 호 */}
          <View
            style={{
              position: 'absolute',
              width: seamW,
              height: seamH,
              borderTopWidth: seamWidth,
              borderTopColor: 'rgba(255,255,255,0.65)',
              borderLeftColor: 'transparent',
              borderRightColor: 'transparent',
              borderBottomColor: 'transparent',
              borderRadius: seamRadius,
              top: size * 0.14,
            }}
          />

          {/* 하단 S-커브 심: 아래로 볼록한 호 */}
          <View
            style={{
              position: 'absolute',
              width: seamW,
              height: seamH,
              borderBottomWidth: seamWidth,
              borderBottomColor: 'rgba(255,255,255,0.65)',
              borderLeftColor: 'transparent',
              borderRightColor: 'transparent',
              borderTopColor: 'transparent',
              borderRadius: seamRadius,
              bottom: size * 0.14,
            }}
          />

          {/* 광택 */}
          <View
            style={{
              position: 'absolute',
              width: size * 0.3,
              height: size * 0.2,
              top: size * 0.12,
              left: size * 0.15,
              borderRadius: size * 0.1,
              backgroundColor: 'rgba(255,255,255,0.4)',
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

export default function TennisBallSpinner({ size = 36, ballCount = 3 }: Props) {
  const balls = Array.from({ length: ballCount }, (_, i) => i);

  return (
    <View style={styles.container}>
      <View style={styles.row}>
        {balls.map((i) => (
          <TennisBall key={i} size={size} delay={i * 150} color={BALL_COLOR} />
        ))}
      </View>
    </View>
  );
}
