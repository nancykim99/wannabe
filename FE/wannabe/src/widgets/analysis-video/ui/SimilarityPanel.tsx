import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
import type { AnalysisPhaseDto } from '@/entities/analysis/types/analysis';
import { buildPhaseRanges } from '@/entities/analysis/lib/phaseRanges';
import { findAngleDiffsAtTime } from '@/features/analysis-detail/hooks/useFrameAngleDiffs';
import { useMemo } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, { SlideInRight, SlideOutRight } from 'react-native-reanimated';

type Props = {
  currentPhase: string | null;
  currentTimeSec: number;
  angleDiffCache?: FrameAngleDiffs[];
  phases?: AnalysisPhaseDto[];
};

// 각도 차이(°)를 유사도 점수(0~100)로 변환
function diffToScore(diff: number): number {
  return Math.max(0, Math.min(100, 100 - diff * 2.5));
}

function getBarColor(score: number): string {
  if (score >= 80) return '#22c55e';
  if (score >= 60) return '#eab308';
  if (score >= 40) return '#f59e0b';
  return '#ef4444';
}

export default function SimilarityPanel({
  currentPhase,
  currentTimeSec,
  angleDiffCache,
  phases,
}: Props) {
  const frameDiffs = useMemo(() => {
    if (!angleDiffCache || angleDiffCache.length === 0) return null;
    return findAngleDiffsAtTime(angleDiffCache, currentTimeSec);
  }, [angleDiffCache, currentTimeSec]);

  // Phase-level average (across ALL frames in that phase)
  const phaseGrade = useMemo(() => {
    if (!angleDiffCache || !currentPhase || !phases || phases.length === 0) return null;
    const phaseRanges = buildPhaseRanges(phases);
    const range = phaseRanges[currentPhase];
    if (!range) return null;

    const phaseFrames = angleDiffCache.filter((f) => f.timeSec >= range[0] && f.timeSec < range[1]);
    if (phaseFrames.length === 0) return null;

    const totalDiff = phaseFrames.reduce(
      (sum, f) => sum + f.joints.reduce((s, j) => s + j.diff, 0) / f.joints.length,
      0,
    );
    const avg = totalDiff / phaseFrames.length;
    const avgScore = Math.round(diffToScore(avg));

    let label: string;
    let color: string;
    if (avgScore >= 80) {
      label = '양호';
      color = '#22c55e';
    } else if (avgScore >= 50) {
      label = '보통';
      color = '#f59e0b';
    } else {
      label = '나쁨';
      color = '#ef4444';
    }

    return { label, color, score: avgScore };
  }, [angleDiffCache, currentPhase, phases]);

  if (!frameDiffs) return null;

  const phaseLabel = currentPhase
    ? ({ toss: '토스', backswing: '백스윙', finish: '피니쉬' }[currentPhase] ?? currentPhase)
    : '';

  // Show all joints in original definition order
  const allJoints = frameDiffs.joints;

  return (
    <Animated.View
      entering={SlideInRight.duration(400)}
      exiting={SlideOutRight.duration(400)}
      style={styles.panel}
    >
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.phaseText}>{phaseLabel}</Text>
        {phaseGrade && (
          <Text style={[styles.gradeText, { color: phaseGrade.color }]}>
            {phaseGrade.label} {phaseGrade.score}점
          </Text>
        )}
      </View>

      {/* Joint Error Bars */}
      <View style={styles.barList}>
        {allJoints.map(({ name, diff }) => {
          const score = diffToScore(diff);
          return (
            <View key={name} style={styles.barRow}>
              <Text style={styles.barLabel}>{name}</Text>
              <View style={styles.barTrack}>
                <View
                  style={[
                    styles.barFill,
                    {
                      width: `${score}%`,
                      backgroundColor: getBarColor(score),
                    },
                  ]}
                />
              </View>
              <Text style={styles.barValue}>{score.toFixed(1)}</Text>
            </View>
          );
        })}
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  panel: {
    position: 'absolute',
    bottom: 100,
    right: 8,
    width: 180,
    height: 380,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    borderRadius: 14,
    paddingVertical: 12,
    paddingHorizontal: 14,
    zIndex: 20,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  phaseText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  gradeText: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  barList: {
    flex: 1,
    justifyContent: 'space-evenly',
  },
  barRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  barLabel: {
    color: '#cbd5e1',
    fontSize: 11,
    width: 56,
  },
  barTrack: {
    flex: 1,
    height: 8,
    backgroundColor: 'rgba(255, 255, 255, 0.1)',
    borderRadius: 4,
    overflow: 'hidden',
  },
  barFill: {
    height: '100%',
    borderRadius: 4,
  },
  barValue: {
    color: '#fff',
    fontSize: 11,
    fontWeight: '600',
    width: 36,
    textAlign: 'right',
  },
});
