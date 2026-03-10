import { Pressable, Text, View } from 'react-native';
import { styles } from './ServePhaseTimeline.styles';
import { PhaseKey, SERVE_PHASE_LABELS } from '@/constants/ServePhase';
import { useState } from 'react';
import { LayoutChangeEvent } from 'react-native';

// 서브 단계 타임라인 props
type Props = {
  progress: number;
  currentPhase: PhaseKey;
  onPressPhase: (phase: PhaseKey) => void;
};

const POINT_PROGRESS = [0, 1 / 3, 2 / 3, 1];

// 서브 단계 타임라인 컴포넌트
export default function ServePhaseTimeline({ progress, currentPhase, onPressPhase }: Props) {
  const [trackWidth, setTrackWidth] = useState(0);

  // baseTrack 실제 길이 측정
  const handleTrackLayout = (e: LayoutChangeEvent) => {
    setTrackWidth(e.nativeEvent.layout.width);
  };
  // 잘못된 progress 값이 들어와도 UI가 깨지지 않도록 보정
  const clampedProgress = Math.max(0, Math.min(progress, 1));

  return (
    <View style={styles.container}>
      <View style={styles.timelineWrapper}>
        {/* 기본 타임라인 선 */}
        {/* → 전체 길이 기준선 */}
        <View style={styles.baseTrack} onLayout={handleTrackLayout} />

        {/* 진행 타임라인 선 */}
        {/* → 영상 현재 시간에 따라 왼쪽부터 차오르는 선 */}
        <View style={[styles.activeTrack, { width: trackWidth * clampedProgress }]} />

        {/* 점 4개 */}
        {/* → 시작점 + 단계 경계점 표시 */}
        <View style={styles.pointRow}>
          {POINT_PROGRESS.map((pointProgress, index) => {
            const isActive = clampedProgress >= pointProgress;

            return <View key={index} style={[styles.point, isActive && styles.activePoint]} />;
          })}
        </View>

        {/* 구간 터치 영역 */}
        {/* 라벨은 표시만 하고, 터치는 별도 overlay에서 처리 */}
        <View style={styles.labelRow}>
          {SERVE_PHASE_LABELS.map((phase) => {
            const isActive = currentPhase === phase.key;

            return (
              <View key={phase.key} style={styles.labelItem}>
                <Text style={[styles.labelText, isActive && styles.activeLabelText]}>
                  {phase.label}
                </Text>
              </View>
            );
          })}
        </View>

        {/* 타임라인 전체를 덮는 투명 터치 레이어 추가 : 기존에는 글자 영역만 Pressable이라 라인/점 터치가 안됨 */}
        <View style={styles.touchOverlay}>
          {SERVE_PHASE_LABELS.map((phase) => (
            <Pressable
              key={phase.key}
              style={styles.touchSegment}
              onPress={() => onPressPhase(phase.key)}
            />
          ))}
        </View>
      </View>
    </View>
  );
}
