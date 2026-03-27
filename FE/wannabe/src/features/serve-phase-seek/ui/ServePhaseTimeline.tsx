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
        <View style={styles.labelRow}>
          {SERVE_PHASE_LABELS.map((phase, index) => {
            const isActive = currentPhase === phase.key;

            // [진행바 버튼 내장 로직] 기존 segmentRow의 fillRatio 산출 코드를 여기 버튼 렌더링 맵핑으로 이식
            const startRatio = index / segmentCount;
            const endRatio = (index + 1) / segmentCount;
            const segmentRatio = endRatio - startRatio;
            const fillRatio = Math.max(
              0,
              Math.min((visualProgress - startRatio) / segmentRatio, 1),
            );

            // 이미 시간이 지나간(완전히 끝난) 페이즈 여부 체크
            const isPast = fillRatio === 1 && !isActive;

            // 페이즈 상태에 따른 진행률 Fill 뷰의 동적 색상
            // 활성화 페이즈는 노란색(테마) / 과거 페이즈는 연회색 / 대기중은 투명
            const fillColor = isActive
              ? '#E6FF3F'
              : isPast
                ? 'rgba(255, 255, 255, 0.2)'
                : 'transparent';

            // 노란색 배경이 차오를 때는 텍스트가 잘 보일 수 있도록 어두운 색 강제 적용
            const isDarkText = isActive;

            return (
              <Pressable
                key={phase.key}
                style={[styles.labelButton]}
                onPress={() => onPressPhase(phase.key)}
              >
                {/* [내장형 프로그레스 Fill 뷰] 
                    배경색(Fill)이 left 부터 차오르며 시각적 진행률 역할 겸임 */}
                <View
                  style={[
                    styles.labelFill,
                    {
                      width: `${fillRatio * 100}%`,
                      backgroundColor: fillColor,
                    },
                  ]}
                />

                {/* 버튼 라벨 텍스트는 제일 위 레이어에서 가운대 정렬 */}
                <Text style={[styles.labelText, isDarkText && styles.activeLabelText]}>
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
