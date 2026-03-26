import { Text, TouchableOpacity, View } from 'react-native';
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
};

export function HeroCard({ item, analysisId }: Props) {
  const router = useRouter();
  const isBest = item.type === 'BEST';
  const accentColor = isBest ? '#DFFF00' : '#FF4B4B';
  const badgeTextColor = isBest ? '#0a1a0a' : '#fff';
  const feedbackFallback = isBest ? '좋은 자세입니다.' : '개선이 필요한 동작입니다.';

  return (
    <TouchableOpacity
      style={styles.container}
      activeOpacity={0.85}
      onPress={() => router.push(`/analyses/${analysisId}/${item.subAnalysisId}`)}
    >
      {item.thumbnailUrl ? (
        <Image source={{ uri: item.thumbnailUrl }} style={styles.background} contentFit="cover" />
      ) : (
        <Image
          source={item.type === 'BEST' ? bestBackground : worstBackground}
          style={styles.background}
          contentFit="cover"
        />
      )}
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

      {item.presignedUrl && (
        <View style={styles.playHint}>
          <Text style={styles.playHintIcon}>PLAY</Text>
        </View>
      )}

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
