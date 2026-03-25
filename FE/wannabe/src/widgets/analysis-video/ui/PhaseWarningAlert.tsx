import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import { styles } from './PhaseWarningAlert.styles';
import Animated, { FadeInRight, FadeOutRight } from 'react-native-reanimated';
import type { AnalysisSimilarityDto } from '@/entities/analysis/types/analysis';

type Props = {
  currentPhase: string | null;
  similarity?: AnalysisSimilarityDto | null;
};

export default function PhaseWarningAlert({ currentPhase, similarity }: Props) {
  const [warningMsg, setWarningMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!currentPhase || !similarity?.joint_errors_by_phase) {
      setWarningMsg(null);
      return;
    }

    const phaseErrors = similarity.joint_errors_by_phase[currentPhase];
    if (!phaseErrors) {
      setWarningMsg(null);
      return;
    }

    let maxError = 0;
    let worstJoint = '';

    for (const [joint, error] of Object.entries(phaseErrors)) {
      if (typeof error === 'number' && error > maxError) {
        maxError = error;
        worstJoint = joint;
      }
    }

    if (maxError > 15) {
      setWarningMsg(`⚠️ 경고!\n${worstJoint} 위치 오차 심각\n(${maxError.toFixed(1)}점 감점)`);
    } else {
      setWarningMsg(null);
    }
  }, [currentPhase, similarity]);

  if (!warningMsg) return null;

  return (
    <Animated.View
      entering={FadeInRight.duration(400)}
      exiting={FadeOutRight.duration(400)}
      style={styles.card}
    >
      <Text style={styles.text}>{warningMsg}</Text>
    </Animated.View>
  );
}
