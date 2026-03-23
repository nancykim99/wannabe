import { View, Text, TouchableOpacity } from 'react-native';
import { Image } from 'expo-image';
import { useRouter } from 'expo-router';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import { styles } from './MiniCard.styles';

// eslint-disable-next-line @typescript-eslint/no-require-imports
const bestBg = require('@/assets/images/best-bg.png') as number;
// eslint-disable-next-line @typescript-eslint/no-require-imports
const worstBg = require('@/assets/images/worst-bg.png') as number;

type Props = {
  item: ParsedSubAnalysis;
  analysisId: string;
  onPress?: () => void;
};

export function MiniCard({ item, analysisId, onPress }: Props) {
  const router = useRouter();
  const isBest = item.type === 'BEST';
  const accentColor = isBest ? '#DFFF00' : '#FF4B4B';
  const rankOpacity = item.rank === 2 ? 1.0 : 0.55;
  const subText = item.worstPhase ?? (isBest ? '좋은 자세' : '개선 필요');
  const handlePress =
    onPress ?? (() => router.push(`/analyses/${analysisId}/${item.subAnalysisId}`));

  return (
    <TouchableOpacity style={styles.container} activeOpacity={0.8} onPress={handlePress}>
      <Image
        source={item.thumbnailUrl ? { uri: item.thumbnailUrl } : isBest ? bestBg : worstBg}
        style={styles.thumbnail}
        contentFit="cover"
      />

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

      {/* TODO: 점수 기반 width로 교체 예정 */}
      <View style={[styles.progressBar, { backgroundColor: accentColor, opacity: rankOpacity }]} />
    </TouchableOpacity>
  );
}
