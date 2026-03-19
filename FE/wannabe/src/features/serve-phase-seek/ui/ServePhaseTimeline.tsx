import { useMemo } from 'react';
import { Pressable, Text, View } from 'react-native';

import { PhaseKey, SERVE_PHASE_LABELS } from '@/entities/analysis/types/ServePhase';
import type { AnalysisPhaseDto } from '@/entities/analysis/types/analysis';
import { getServePhaseRatios } from '@/entities/analysis/lib/timeline';

import { styles } from './ServePhaseTimeline.styles';

type Props = {
  progress: number;
  currentPhase: PhaseKey;
  phases: AnalysisPhaseDto[];
  onPressPhase: (phase: PhaseKey) => void;
};

export default function ServePhaseTimeline({
  progress,
  currentPhase,
  phases,
  onPressPhase,
}: Props) {
  const clampedProgress = Math.max(0, Math.min(progress, 1));
  const segmentCount = SERVE_PHASE_LABELS.length;
  const phaseRatios = useMemo(() => getServePhaseRatios(phases), [phases]);
  const visualProgress = useMemo(() => {
    if (phaseRatios.length === 0) {
      return clampedProgress;
    }

    const phaseIndex = phaseRatios.findIndex(
      (phaseRatio) =>
        clampedProgress >= phaseRatio.startRatio && clampedProgress <= phaseRatio.endRatio,
    );

    if (phaseIndex === -1) {
      if (clampedProgress <= phaseRatios[0].startRatio) {
        return 0;
      }

      return 1;
    }

    const currentRatio = phaseRatios[phaseIndex];
    const ratioSpan = Math.max(currentRatio.endRatio - currentRatio.startRatio, 0.0001);
    const localProgress = (clampedProgress - currentRatio.startRatio) / ratioSpan;

    return (phaseIndex + localProgress) / segmentCount;
  }, [clampedProgress, phaseRatios, segmentCount]);

  return (
    <View style={styles.container}>
      <View style={styles.timelineWrapper}>
        <View style={styles.segmentRow}>
          {SERVE_PHASE_LABELS.map((phase, index) => {
            const startRatio = index / segmentCount;
            const endRatio = (index + 1) / segmentCount;
            const segmentRatio = endRatio - startRatio;
            const fillRatio = Math.max(
              0,
              Math.min((visualProgress - startRatio) / segmentRatio, 1),
            );

            return (
              <View
                key={phase.key}
                style={[
                  styles.segmentTrack,
                  styles.segmentEqualWidth,
                  index < SERVE_PHASE_LABELS.length - 1 && styles.segmentGap,
                ]}
              >
                <View style={[styles.segmentFill, { flex: fillRatio }]} />
                <View style={{ flex: 1 - fillRatio }} />
              </View>
            );
          })}
        </View>

        <View style={styles.labelRow}>
          {SERVE_PHASE_LABELS.map((phase) => {
            const isActive = currentPhase === phase.key;

            return (
              <Pressable
                key={phase.key}
                style={[styles.labelButton, isActive && styles.activeLabelButton]}
                onPress={() => onPressPhase(phase.key)}
              >
                <Text style={[styles.labelText, isActive && styles.activeLabelText]}>
                  {phase.label}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </View>
    </View>
  );
}
