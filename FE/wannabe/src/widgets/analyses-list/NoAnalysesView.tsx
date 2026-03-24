import { useRef, useEffect, useState } from 'react';
import { View, Text, StyleSheet, Animated } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Image } from 'expo-image';
import { Ionicons } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import wannabeLogo from '@assets/images/wannabe-logo.png';
import { styles } from './NoAnalysesView.styles';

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

function NavPulse() {
  const ring1 = useRef(new Animated.Value(0)).current;
  const ring2 = useRef(new Animated.Value(0)).current;
  const lineOpacity = useRef(new Animated.Value(1)).current;
  const lineScale = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    // 링 1회만
    Animated.stagger(350, [
      Animated.timing(ring1, { toValue: 1, duration: 900, useNativeDriver: true }),
      Animated.timing(ring2, { toValue: 1, duration: 900, useNativeDriver: true }),
    ]).start();

    // 선 루프 펄스
    Animated.loop(
      Animated.parallel([
        Animated.sequence([
          Animated.timing(lineOpacity, { toValue: 0.2, duration: 700, useNativeDriver: true }),
          Animated.timing(lineOpacity, { toValue: 1, duration: 700, useNativeDriver: true }),
        ]),
        Animated.sequence([
          Animated.timing(lineScale, { toValue: 0.7, duration: 700, useNativeDriver: true }),
          Animated.timing(lineScale, { toValue: 1, duration: 700, useNativeDriver: true }),
        ]),
      ]),
    ).start();
  }, [ring1, ring2, lineOpacity, lineScale]);

  const ringStyle = (val: Animated.Value) => ({
    position: 'absolute' as const,
    width: 56,
    height: 56,
    borderRadius: 28,
    borderWidth: 2,
    borderColor: '#DFFF00',
    transform: [{ scale: val.interpolate({ inputRange: [0, 1], outputRange: [0.6, 1.8] }) }],
    opacity: val.interpolate({ inputRange: [0, 0.3, 1], outputRange: [0.9, 0.6, 0] }),
  });

  return (
    <View style={styles.navPulseWrapper}>
      <Animated.View style={ringStyle(ring1)} />
      <Animated.View style={ringStyle(ring2)} />
      <Animated.View
        style={[styles.navPulseLine, { opacity: lineOpacity, transform: [{ scaleX: lineScale }] }]}
      />
    </View>
  );
}

export function NoAnalysesView() {
  const insets = useSafeAreaInsets();
  const scrollY = useRef(new Animated.Value(0)).current;
  const [containerHeight, setContainerHeight] = useState(0);

  const dotOpacity = scrollY.interpolate({
    inputRange: [0, 100],
    outputRange: [1, 0],
    extrapolate: 'clamp',
  });

  const navPulseOpacity = scrollY.interpolate({
    inputRange: [containerHeight * 0.6, containerHeight],
    outputRange: [0, 1],
    extrapolate: 'clamp',
  });

  return (
    <View
      style={styles.container}
      onLayout={(e) => setContainerHeight(e.nativeEvent.layout.height)}
    >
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
        <View style={[styles.spacer, containerHeight > 0 && { height: containerHeight }]}>
          <Animated.View style={{ opacity: dotOpacity }}>
            <PulseDot />
          </Animated.View>
        </View>

        {/* 스텝 오버레이 — 하단 배치 */}
        <View style={[styles.stepsOverlay, containerHeight > 0 && { height: containerHeight }]}>
          <View style={[styles.stepsBottom, { paddingBottom: insets.bottom + 60 }]}>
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

      {/* 다 올라온 상태에서 가운데 버튼 강조 */}
      <Animated.View
        style={[
          styles.navPulseContainer,
          { bottom: 0, opacity: containerHeight > 0 ? navPulseOpacity : 0 },
        ]}
        pointerEvents="none"
      >
        <NavPulse />
      </Animated.View>
    </View>
  );
}
