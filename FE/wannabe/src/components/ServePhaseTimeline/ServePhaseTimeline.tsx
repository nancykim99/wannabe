import { useMemo, useState } from 'react';
import { LayoutChangeEvent, Pressable, Text, View } from 'react-native';

import { PhaseKey, SERVE_PHASE_LABELS } from '@/constants/ServePhase';
import type { AnalysisPhaseDto } from '@/types/analysis';
import { getServePhaseRatios } from '@/utils/serveTimeline';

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
  const [trackWidth, setTrackWidth] = useState(0);
  // - 서버 phase 구간을 UI 비율로 변환
  const phaseRatios = useMemo(() => getServePhaseRatios(phases), [phases]);
  const phaseRatioMap = useMemo(
    () => new Map(phaseRatios.map((phaseRatio) => [phaseRatio.key, phaseRatio])),
    [phaseRatios],
  );
  // - 점 위치: 시작점, 각 phase 시작점, 종료점
  const pointRatios = useMemo(
    () => [0, ...phaseRatios.slice(1).map((phaseRatio) => phaseRatio.startRatio), 1],
    [phaseRatios],
  );

  const handleTrackLayout = (e: LayoutChangeEvent) => {
    setTrackWidth(e.nativeEvent.layout.width);
  };

  const clampedProgress = Math.max(0, Math.min(progress, 1));

  return (
    <View style={styles.container}>
      <View style={styles.timelineWrapper}>
        <View style={styles.baseTrack} onLayout={handleTrackLayout} />
        {/* - 현재 재생 progress 만큼 활성 트랙 표시 */}
        <View style={[styles.activeTrack, { width: trackWidth * clampedProgress }]} />

        <View style={styles.pointRow}>
          {pointRatios.map((pointRatio, index) => {
            const isActive = clampedProgress >= pointRatio;

            return (
              <View
                key={`${pointRatio}-${index}`}
                style={[
                  styles.point,
                  styles.pointAbsolute,
                  { left: trackWidth * pointRatio },
                  isActive && styles.activePoint,
                ]}
              />
            );
          })}
        </View>

        <View style={styles.labelRow}>
          {SERVE_PHASE_LABELS.map((phase) => {
            const isActive = currentPhase === phase.key;
            const phaseRatio = phaseRatioMap.get(phase.key);

            // - 라벨 폭도 실제 phase 길이 비율을 따름
            return (
              <View
                key={phase.key}
                style={[
                  styles.labelItem,
                  phaseRatio
                    ? { flex: Math.max(phaseRatio.endRatio - phaseRatio.startRatio, 0.01) }
                    : null,
                ]}
              >
                <Text style={[styles.labelText, isActive && styles.activeLabelText]}>
                  {phase.label}
                </Text>
              </View>
            );
          })}
        </View>

        <View style={styles.touchOverlay}>
          {SERVE_PHASE_LABELS.map((phase) => {
            const phaseRatio = phaseRatioMap.get(phase.key);

            // - 탭 영역도 실제 phase 길이 비율을 따름
            return (
              <Pressable
                key={phase.key}
                style={[
                  styles.touchSegment,
                  phaseRatio
                    ? { flex: Math.max(phaseRatio.endRatio - phaseRatio.startRatio, 0.01) }
                    : null,
                ]}
                onPress={() => onPressPhase(phase.key)}
              />
            );
          })}
        </View>
      </View>
    </View>
  );
}
