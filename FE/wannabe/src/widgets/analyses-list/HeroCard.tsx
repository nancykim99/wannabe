import { useCallback, useRef } from 'react';
import { Animated, Text, TouchableOpacity, View } from 'react-native';
import { Image } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { useRouter } from 'expo-router';
import bestBackground from '@/assets/images/best-bg.png';
import worstBackground from '@/assets/images/worst-bg.png';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import { styles } from './HeroCard.styles';

type Props = {
  item: ParsedSubAnalysis;
  analysisId: string;
  onPress?: () => void;
};

export function HeroCard({ item, analysisId, onPress }: Props) {
  const router = useRouter();
  const scale = useRef(new Animated.Value(1)).current;
  const isBest = item.type === 'BEST';
  const accentColor = isBest ? '#DFFF00' : '#FF4B4B';
  const badgeTextColor = isBest ? '#0a1a0a' : '#fff';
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
    Animated.sequence([
      Animated.timing(scale, {
        toValue: 0.98,
        duration: 90,
        useNativeDriver: true,
      }),
      Animated.timing(scale, {
        toValue: 1.02,
        duration: 140,
        useNativeDriver: true,
      }),
    ]).start(({ finished }) => {
      scale.setValue(1);
      if (finished) navigate();
    });
  }, [navigate, scale]);

  return (
    <TouchableOpacity style={styles.container} activeOpacity={0.85} onPress={handlePress}>
      <Animated.View style={[styles.background, { transform: [{ scale }] }]}>
        {item.thumbnailUrl ? (
          <Image
            source={{ uri: item.thumbnailUrl }}
            style={{ width: '100%', height: '100%' }}
            contentFit="cover"
          />
        ) : (
          <Image
            source={item.type === 'BEST' ? bestBackground : worstBackground}
            style={{ width: '100%', height: '100%' }}
            contentFit="cover"
          />
        )}
      </Animated.View>
      <LinearGradient
        colors={['transparent', 'rgba(0,0,0,0.82)']}
        start={{ x: 0, y: 0.3 }}
        end={{ x: 0, y: 1.0 }}
        style={styles.gradient}
        pointerEvents="none"
      />

      <View style={[styles.badge, { backgroundColor: accentColor }]}>
        <Text style={[styles.badgeText, { color: badgeTextColor }]}>
          {item.type} {item.rank}
        </Text>
      </View>

      <View style={styles.bottomContent}>
        <Text style={[styles.rankText, { color: accentColor }]}>#{item.rank}</Text>
        <Text style={styles.typeLabel}>{item.type}</Text>
        <Text style={styles.feedbackText} numberOfLines={2}>
          {item.feedbackMessage ?? feedbackFallback}
        </Text>
      </View>
    </TouchableOpacity>
  );
}
