import { View, Text, StyleSheet } from 'react-native';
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

const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    top: 70, // Below the speed dropdown
    right: 20,
    alignItems: 'flex-end',
    gap: 8,
    zIndex: 20,
  },
  scoreCircle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    borderWidth: 4,
    backgroundColor: 'rgba(15, 23, 42, 0.7)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  scoreText: {
    color: '#fff',
    fontSize: 20,
    fontWeight: 'bold',
  },
  feedbackBox: {
    backgroundColor: 'rgba(15, 23, 42, 0.8)',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 12,
    maxWidth: 200,
  },
  feedbackText: {
    color: '#fff',
    fontSize: 14,
    lineHeight: 20,
  },
});
