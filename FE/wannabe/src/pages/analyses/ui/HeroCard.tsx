import { View, Text, TouchableOpacity } from 'react-native';
import { Image } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { useRouter } from 'expo-router';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import { styles } from './HeroCard.styles';

// eslint-disable-next-line @typescript-eslint/no-require-imports
const bestBg = require('@/assets/images/best-bg.png') as number;
// eslint-disable-next-line @typescript-eslint/no-require-imports
const worstBg = require('@/assets/images/worst-bg.png') as number;

type Props = {
  item: ParsedSubAnalysis;
  analysisId: string;
};

export function HeroCard({ item, analysisId }: Props) {
  const router = useRouter();
  const isBest = item.type === 'BEST';
  const accentColor = isBest ? '#DFFF00' : '#FF4B4B';
  const badgeBg = isBest ? '#DFFF00' : '#FF4B4B';
  const badgeTextColor = isBest ? '#0a1a0a' : '#fff';
  const feedbackFallback = isBest ? '좋은 자세예요!' : '개선이 필요해요';

  return (
    <TouchableOpacity
      style={styles.container}
      activeOpacity={0.85}
      onPress={() => router.push(`/analyses/${analysisId}/${item.subAnalysisId}`)}
    >
      <Image
        source={item.thumbnailUrl ? { uri: item.thumbnailUrl } : isBest ? bestBg : worstBg}
        style={styles.background}
        contentFit="cover"
      />
      <LinearGradient
        colors={['transparent', 'rgba(0,0,0,0.82)']}
        start={{ x: 0, y: 0.3 }}
        end={{ x: 0, y: 1.0 }}
        style={styles.gradient}
        pointerEvents="none"
      />

      <View style={[styles.badge, { backgroundColor: badgeBg }]}>
        <Text style={[styles.badgeText, { color: badgeTextColor }]}>
          {item.type} {item.rank}
        </Text>
      </View>

      {item.presignedUrl && (
        <View style={styles.playHint}>
          <Text style={styles.playHintIcon}>▶</Text>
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
