import { Canvas, Path, Skia } from '@shopify/react-native-skia';
import type { SkPath } from '@shopify/react-native-skia';
import { useMemo } from 'react';
import { Pressable, StyleSheet, Text, View, useWindowDimensions } from 'react-native';

import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
import { PhaseKey, SERVE_PHASE_LABELS } from '@/entities/analysis/types/ServePhase';
import type { AnalysisPhaseDto } from '@/entities/analysis/types/analysis';
import type { PhaseHighlight } from '@/features/analysis-detail/hooks/usePhaseHighlights';

import { styles } from './ServePhaseTimeline.styles';

type Props = {
  progress: number;
  currentTimeSec: number;
  currentPhase: PhaseKey;
  phases: AnalysisPhaseDto[];
  onPressPhase: (phase: PhaseKey) => void;
  angleDiffCache?: FrameAngleDiffs[];
  phaseHighlights?: PhaseHighlight[];
  timelineDurationMs?: number;
};

export default function ServePhaseTimeline({
  currentTimeSec,
  phases,
  onPressPhase,
  angleDiffCache,
  phaseHighlights,
}: Props) {
  const { width } = useWindowDimensions();
  const canvasHeight = 60; // 오차율 Area 그래프의 최대 높이 지정

  // [NEW] 페이즈별 실시간 진행률(Progress) 계산 함수
  const getPhaseProgress = (phaseKey: string) => {
    if (!phases || phases.length === 0) return 0;
    const currentPhaseData = phases.find((p) => p.name === phaseKey);
    if (!currentPhaseData) return 0;

    const startSec = currentPhaseData.start_ms / 1000;
    const endSec = currentPhaseData.end_ms / 1000;

    if (currentTimeSec <= startSec) return 0;
    if (currentTimeSec >= endSec) return 1;
    return (currentTimeSec - startSec) / (endSec - startSec);
  };

  // [진행바 33% 오류 픽스 및 주석]
  // 부모(AnalysisVideoSection)에서 넘겨준 progress 프롭스는 이미 getServeTimelineProgressFromPhases 함수를 통해
  // 버튼 폭(33% 분할)에 맞게 0~1 값으로 시각적 치환이 완료된 안전한 값입니다.
  // 이 자리에 있던 기존의 phaseRatios 기반 visualProgress 2차 재계산 로직은
  // 수치를 1/3로 이중 삭감해버리므로 삭제 처리했습니다.

  // X 스케일 산출을 위한 각 버튼 폭 계산 (컨테이너 padding=4*2, gap=12*2)
  const buttonWidth = (width - 8 - 24) / 3;

  // 페이즈별 조각 그래프 데이터 캐싱
  const phaseGraphs = useMemo(() => {
    if (!angleDiffCache || angleDiffCache.length === 0 || !phases || phases.length === 0) return {};

    const points = angleDiffCache.map((frame) => ({
      timeMs: frame.timeSec * 1000,
      totalError: frame.joints.reduce((sum, j) => sum + j.diff, 0),
    }));

    const maxError = Math.max(...points.map((p) => p.totalError), 1);
    const result: Record<string, { bgPath: SkPath | null; markerPath: SkPath | null }> = {};

    phases.forEach((phase) => {
      const startMs = phase.start_ms;
      const endMs = phase.end_ms;
      const duration = endMs - startMs;
      if (duration <= 0) return;

      // 해당 페이즈 구간의 오차 포인트 필터링
      const localPoints = points.filter((p) => p.timeMs >= startMs && p.timeMs <= endMs);

      const bgPath = Skia.Path.Make();
      bgPath.moveTo(0, canvasHeight);

      if (localPoints.length > 0) {
        localPoints.forEach((p, index) => {
          const x = ((p.timeMs - startMs) / duration) * buttonWidth;
          const y = canvasHeight - (p.totalError / maxError) * (canvasHeight - 10);
          if (index === 0) bgPath.lineTo(x, y);
          else bgPath.lineTo(x, y);
        });
      }
      // 우측 하단으로 이어주어 바닥 면 형성
      bgPath.lineTo(buttonWidth, canvasHeight);
      bgPath.close();

      // Peak 마커 (선택적)
      let markerPath = null;

      const highlight = phaseHighlights?.find((h) => h.phase === phase.name);
      if (highlight) {
        const hTimeMs = highlight.peakTimeSec * 1000;
        const xCenter = ((hTimeMs - startMs) / duration) * buttonWidth;

        // 멈추는 시점 마커 라인 (세로 한 줄)
        markerPath = Skia.Path.Make();
        markerPath.moveTo(xCenter, 0);
        markerPath.lineTo(xCenter, canvasHeight);
      }

      result[phase.name] = { bgPath, markerPath };
    });

    return result;
  }, [angleDiffCache, phases, phaseHighlights, buttonWidth, canvasHeight]);

  return (
    <View style={styles.container}>
      <View style={styles.timelineWrapper}>
        <View style={styles.labelRow}>
          {SERVE_PHASE_LABELS.map((phase) => {
            const progressRatio = getPhaseProgress(phase.key);

            const graph = phaseGraphs[phase.key];

            return (
              <View key={phase.key} style={{ flex: 1, position: 'relative' }}>
                {/* 각 버튼 고유의 그래프 (버튼 너비 폭에 딱 맞춰 렌더링) */}
                <View
                  style={{
                    position: 'absolute',
                    bottom: 50,
                    left: 0,
                    right: 0,
                    height: canvasHeight,
                  }}
                >
                  <Canvas style={{ flex: 1 }}>
                    {graph?.bgPath && (
                      <Path path={graph.bgPath} color="rgba(255, 255, 255, 0.25)" />
                    )}
                    {graph?.markerPath && (
                      <Path
                        path={graph.markerPath}
                        color="rgba(239, 68, 68, 0.9)"
                        style="stroke"
                        strokeWidth={1.5}
                      />
                    )}
                  </Canvas>
                </View>

                {/* 페이즈 버튼 몸체 */}
                <Pressable
                  style={[
                    styles.labelButton,
                    { overflow: 'hidden' }, // 막대가 라운드를 벗어나지 않도록
                  ]}
                  onPress={() => onPressPhase(phase.key)}
                >
                  {/* [NEW] 차오르는 진행률 배경 막대 */}
                  <View style={[StyleSheet.absoluteFill, { borderRadius: 10, overflow: 'hidden' }]}>
                    <View
                      style={{
                        height: '100%',
                        backgroundColor: '#E6FF3F', // 연두색 게이지 고정
                        width: `${progressRatio * 100}%`,
                      }}
                    />
                  </View>

                  {/* 버튼 라벨 텍스트 */}
                  <Text style={[styles.labelText, { zIndex: 10 }]}>{phase.label}</Text>
                </Pressable>
              </View>
            );
          })}
        </View>
      </View>
    </View>
  );
}
