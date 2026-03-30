import { useCallback, useRef } from 'react';
import { Animated, Easing, Text, TouchableOpacity, View } from 'react-native';
import { Image } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { useRouter } from 'expo-router';
import bestBackground from '@/assets/images/best-bg.png';
import worstBackground from '@/assets/images/worst-bg.png';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import { styles } from './MiniCard.styles';

type Props = {
  item: ParsedSubAnalysis;
  analysisId: string;
  onPress?: () => void;
};

export function MiniCard({ item, analysisId, onPress }: Props) {
  const router = useRouter();
  const progress = useRef(new Animated.Value(0)).current;
  const isNavigatingRef = useRef(false);
  const isBest = item.type === 'BEST';
  const accentColor = isBest ? '#DFFF00' : '#FF4B4B';
  const badgeTextColor = isBest ? '#0a1a0a' : '#fff';
  const rankOpacity = item.rank === 2 ? 1.0 : 0.55;
  const subText = item.feedbackMessage;
  const feedbackFallback = isBest ? '좋은 자세입니다.' : '개선이 필요한 동작입니다.';

  const navigate = useCallback(
    () =>
      onPress?.() ??
      router.push({
        pathname: '/analyses/[analysisId]/[itemId]',
        params: {
          analysisId,
          itemId: item.subAnalysisId,
        },
      }),
    [analysisId, item.subAnalysisId, onPress, router],
  );

  const handlePress = useCallback(() => {
    if (isNavigatingRef.current) return;
    isNavigatingRef.current = true;

    Animated.timing(progress, {
      toValue: 1,
      duration: 320,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: false,
    }).start(({ finished }) => {
      progress.setValue(0);
      isNavigatingRef.current = false;
      if (finished) navigate();
    });
  }, [navigate, progress]);

  const animatedContainerStyle = {
    height: progress.interpolate({
      inputRange: [0, 1],
      outputRange: [64, 200],
    }),
    borderRadius: progress.interpolate({
      inputRange: [0, 1],
      outputRange: [10, 16],
    }),
    transform: [
      {
        scale: progress.interpolate({
          inputRange: [0, 1],
          outputRange: [1, 1.02],
        }),
      },
    ],
  };

  const animatedInfoStyle = {
    opacity: progress.interpolate({
      inputRange: [0, 0.45, 1],
      outputRange: [1, 0.15, 0],
    }),
    transform: [
      {
        translateY: progress.interpolate({
          inputRange: [0, 1],
          outputRange: [0, 10],
        }),
      },
    ],
  };

  const animatedMiniThumbStyle = {
    transform: [
      {
        scale: progress.interpolate({
          inputRange: [0, 1],
          outputRange: [1, 0.92],
        }),
      },
    ],
    opacity: progress.interpolate({
      inputRange: [0, 0.35, 1],
      outputRange: [1, 0.4, 0],
    }),
  };

  const animatedHeroStyle = {
    opacity: progress.interpolate({
      inputRange: [0, 0.25, 1],
      outputRange: [0, 0.18, 1],
    }),
    transform: [
      {
        scale: progress.interpolate({
          inputRange: [0, 1],
          outputRange: [0.94, 1],
        }),
      },
    ],
  };

  return (
    <TouchableOpacity activeOpacity={0.85} onPress={handlePress}>
      <Animated.View style={[styles.container, animatedContainerStyle]}>
        <Animated.View style={[styles.heroLayer, animatedHeroStyle]} pointerEvents="none">
          {item.thumbnailUrl ? (
            <Image
              source={{ uri: item.thumbnailUrl }}
              style={styles.heroBackground}
              contentFit="cover"
            />
          ) : (
            <Image
              source={isBest ? bestBackground : worstBackground}
              style={styles.heroBackground}
              contentFit="cover"
            />
          )}
          <LinearGradient
            colors={['transparent', 'rgba(0,0,0,0.82)']}
            start={{ x: 0, y: 0.3 }}
            end={{ x: 0, y: 1.0 }}
            style={styles.heroGradient}
          />
          <View style={[styles.heroBadge, { backgroundColor: accentColor }]}>
            <Text style={[styles.heroBadgeText, { color: badgeTextColor }]}>
              {item.type} {item.rank}
            </Text>
          </View>
          <View style={styles.heroBottomContent}>
            <Text style={[styles.heroRankText, { color: accentColor }]}>#{item.rank}</Text>
            <Text style={styles.heroTypeLabel}>{item.type}</Text>
            <Text style={styles.heroFeedbackText} numberOfLines={2}>
              {item.feedbackMessage ?? feedbackFallback}
            </Text>
          </View>
        </Animated.View>

        <Animated.View style={[styles.miniRow, animatedInfoStyle]}>
          <Animated.View style={[styles.thumbnail, animatedMiniThumbStyle]}>
            {item.thumbnailUrl ? (
              <Image
                source={{ uri: item.thumbnailUrl }}
                style={{ width: '100%', height: '100%' }}
                contentFit="cover"
              />
            ) : (
              <Image
                source={isBest ? bestBackground : worstBackground}
                style={{ width: '100%', height: '100%' }}
                contentFit="cover"
              />
            )}
          </Animated.View>

          <View style={styles.info}>
            <Text style={[styles.rank, { color: accentColor, opacity: rankOpacity }]}>
              #{item.rank}
            </Text>
            <View style={styles.textGroup}>
              <Text style={styles.title} numberOfLines={1}>
                {item.type} {item.rank}
              </Text>
              <Text style={styles.subtext} numberOfLines={1}>
                {subText}
              </Text>
            </View>
          </View>
        </Animated.View>
      </Animated.View>
    </TouchableOpacity>
  );
}
