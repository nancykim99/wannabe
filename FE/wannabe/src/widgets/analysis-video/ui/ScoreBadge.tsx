import { View, Text } from 'react-native';
import { styles } from './ScoreBadge.styles';
import type { AnalysisSimilarityDto } from '@/entities/analysis/types/analysis';

export default function ScoreBadge({ similarity }: { similarity?: AnalysisSimilarityDto | null }) {
  if (!similarity || typeof similarity.total_score !== 'number') return null;

  const score = Math.round(similarity.total_score);
  const color = score >= 80 ? '#4ade80' : score >= 50 ? '#facc15' : '#f87171';

  return (
    <View style={styles.container}>
      <View style={[styles.scoreCircle, { borderColor: color }]}>
        <Text style={styles.scoreText}>{score}점</Text>
      </View>
      {similarity.feedback_message && (
        <View style={styles.feedbackBox}>
          <Text style={styles.feedbackText} numberOfLines={2}>
            {similarity.feedback_message}
          </Text>
        </View>
      )}
    </View>
  );
}
