import { useRef, useEffect } from 'react';
import { View, Text, StyleSheet, Animated, Dimensions } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Image } from 'expo-image';
import { Ionicons } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import wannabeLogo from '@assets/images/wannabe-logo.png';

const NAV_HEIGHT = 75;

const { height: SCREEN_HEIGHT } = Dimensions.get('window');

const STEPS: { icon: keyof typeof Ionicons.glyphMap; label: string }[] = [
  { icon: 'cloud-upload', label: '영상을 업로드 하세요' },
  { icon: 'person', label: '닮고 싶은 프로 선수를 선택해요' },
  { icon: 'analytics', label: '분석을 완료하세요' },
  { icon: 'star', label: '분석된 영상을\nBEST / WORST 별로 확인하세요' },
];

function PulseDot() {
  const scale = useRef(new Animated.Value(1)).current;
  const opacity = useRef(new Animated.Value(0.8)).current;

  useEffect(() => {
    Animated.loop(
      Animated.parallel([
        Animated.sequence([
          Animated.timing(scale, { toValue: 1.6, duration: 800, useNativeDriver: true }),
          Animated.timing(scale, { toValue: 1, duration: 800, useNativeDriver: true }),
        ]),
        Animated.sequence([
          Animated.timing(opacity, { toValue: 0.2, duration: 800, useNativeDriver: true }),
          Animated.timing(opacity, { toValue: 0.8, duration: 800, useNativeDriver: true }),
        ]),
      ]),
    ).start();
  }, [scale, opacity]);

  return (
    <View style={styles.dotWrapper}>
      <Animated.View style={[styles.dotOuter, { transform: [{ scale }], opacity }]} />
      <View style={styles.dotInner} />
    </View>
  );
}

export function NoAnalysesView() {
  const insets = useSafeAreaInsets();
  const bottomSpacing = NAV_HEIGHT + insets.bottom;
  const scrollY = useRef(new Animated.Value(0)).current;

  const dotOpacity = scrollY.interpolate({
    inputRange: [0, 100],
    outputRange: [1, 0],
    extrapolate: 'clamp',
  });

  return (
    <View style={styles.container}>
      {/* 고정 배경 */}
      <LinearGradient colors={['#DFFF00', 'transparent']} style={styles.gradient} />
      <View style={styles.logoArea}>
        <Text style={styles.caption}>프로선수처럼 게임하고 싶다면?</Text>
        <Image source={wannabeLogo} style={styles.logo} contentFit="contain" />
      </View>

      {/* 투명 ScrollView */}
      <Animated.ScrollView
        style={StyleSheet.absoluteFill}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        onScroll={Animated.event([{ nativeEvent: { contentOffset: { y: scrollY } } }], {
          useNativeDriver: true,
        })}
        scrollEventThrottle={16}
      >
        {/* 첫 화면: 펄스 도트 하단 */}
        <View style={styles.spacer}>
          <Animated.View style={{ opacity: dotOpacity }}>
            <PulseDot />
          </Animated.View>
        </View>

        {/* 스텝 오버레이 — 하단 배치 */}
        <View style={styles.stepsOverlay}>
          <View style={[styles.stepsBottom, { paddingBottom: bottomSpacing }]}>
            {STEPS.map(({ icon, label }, index) => (
              <View key={index} style={styles.stepRow}>
                <View style={styles.stepIcon}>
                  <Ionicons name={icon} size={32} color="#000" />
                </View>
                <Text style={styles.stepText}>{label}</Text>
              </View>
            ))}
          </View>
        </View>
      </Animated.ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f1b2a',
  },
  gradient: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    height: SCREEN_HEIGHT * 0.65,
  },
  logoArea: {
    position: 'absolute',
    top: SCREEN_HEIGHT * 0.2,
    left: 0,
    right: 0,
    alignItems: 'center',
    gap: 12,
  },
  caption: {
    fontSize: 21,
    fontWeight: '900',
    color: '#000000',
  },
  logo: {
    width: 341,
    height: 65,
  },
  scrollContent: {
    flexGrow: 1,
  },
  spacer: {
    height: SCREEN_HEIGHT,
    justifyContent: 'flex-end',
    alignItems: 'center',
    paddingBottom: 48,
    backgroundColor: 'transparent',
  },
  dotWrapper: {
    width: 40,
    height: 40,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dotOuter: {
    position: 'absolute',
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: '#DFFF00',
  },
  dotInner: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: '#DFFF00',
  },
  stepsOverlay: {
    height: SCREEN_HEIGHT,
    justifyContent: 'flex-end',
  },
  stepsBottom: {
    paddingHorizontal: 35,
    gap: 24,
  },
  stepRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
  },
  stepIcon: {
    width: 69,
    height: 68,
    borderRadius: 15,
    backgroundColor: '#DFFF00',
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepText: {
    flex: 1,
    fontSize: 16,
    fontWeight: '700',
    color: '#ffffff',
  },
});
