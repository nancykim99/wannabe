import { Canvas, Group, Path, Skia } from '@shopify/react-native-skia';
import { useMemo } from 'react';
import { Pressable, Text, View, useWindowDimensions } from 'react-native';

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
  currentPhase,
  onPressPhase,
  angleDiffCache,
  phaseHighlights,
  timelineDurationMs,
}: Props) {
  const { width } = useWindowDimensions();
  const canvasHeight = 60; // 오차율 Area 그래프의 최대 높이 지정

  // [진행바 33% 오류 픽스 및 주석]
  // 부모(AnalysisVideoSection)에서 넘겨준 progress 프롭스는 이미 getServeTimelineProgressFromPhases 함수를 통해
  // 버튼 폭(33% 분할)에 맞게 0~1 값으로 시각적 치환이 완료된 안전한 값입니다.
  // 이 자리에 있던 기존의 phaseRatios 기반 visualProgress 2차 재계산 로직은
  // 수치를 1/3로 이중 삭감해버리므로 삭제 처리했습니다.

  // [Skia 그래프 그리기 1] 전체 프레임 오차량 면적(Area) Path 생성
  const graphData = useMemo(() => {
    if (!angleDiffCache || angleDiffCache.length === 0 || !timelineDurationMs) return null;

    // 프레임별 전신 관절 오차 합계 계산
    const points = angleDiffCache.map((frame) => {
      const totalError = frame.joints.reduce((sum, j) => sum + j.diff, 0);
      const timeMs = frame.timeSec * 1000;
      return { timeMs, totalError };
    });

    const maxError = Math.max(...points.map((p) => p.totalError), 1);
    const path = Skia.Path.Make();
    path.moveTo(0, canvasHeight); // 좌측 하단에서 시작

    // X: 시간 진행률 매핑, Y: 오차율 매핑 (오차가 클수록 0에 가까워짐 = 위로 치솟음)
    points.forEach((p, index) => {
      const x = (p.timeMs / timelineDurationMs) * width;
      const y = canvasHeight - (p.totalError / maxError) * (canvasHeight - 10);

      if (index === 0) {
        path.lineTo(x, y);
      } else {
        path.lineTo(x, y);
      }
    });

    // 우측 하단으로 이어준 뒤 Path 닫기
    path.lineTo(width, canvasHeight);
    path.close();

    return path;
  }, [angleDiffCache, timelineDurationMs, width]);

  // [Skia 그래프 그리기 2] 빨간색 하이라이트 지점(Peak)을 위한 오려내기(Clip) Path 생성
  const redClipPath = useMemo(() => {
    if (!phaseHighlights || phaseHighlights.length === 0 || !timelineDurationMs) return null;
    const clip = Skia.Path.Make();

    // 각 페이즈별 에러 피크타임 기준 앞뒤 0.25초 구간 박스 생성
    phaseHighlights.forEach((h) => {
      const centerMs = h.peakTimeSec * 1000;
      const startX = ((centerMs - 250) / timelineDurationMs) * width;
      const rectWidth = (500 / timelineDurationMs) * width;

      clip.moveTo(startX, 0);
      clip.lineTo(startX + rectWidth, 0);
      clip.lineTo(startX + rectWidth, canvasHeight);
      clip.lineTo(startX, canvasHeight);
      clip.close();
    });
    return clip;
  }, [phaseHighlights, timelineDurationMs, width]);

  // [Skia 그래프 그리기 3] 수직 진행바 (Scrubber Line) 생성
  // 실제 시간(원시 시간) 비례로 위치를 지정하여 Area 그래프의 산맥과 완벽하게 X축 동기화
  const scrubberPath = useMemo(() => {
    if (!timelineDurationMs || timelineDurationMs === 0) return null;
    const path = Skia.Path.Make();
    const currentX = (Math.max(0, currentTimeSec * 1000) / timelineDurationMs) * width;

    path.moveTo(currentX, 0);
    path.lineTo(currentX, canvasHeight);
    return path;
  }, [currentTimeSec, timelineDurationMs, width, canvasHeight]);

  // [NEW] 피크 시점 빨간 수직 마커 생성 (자동정지 시점 표시)
  const peakMarkerPaths = useMemo(() => {
    if (!phaseHighlights || phaseHighlights.length === 0 || !timelineDurationMs) return [];

    return phaseHighlights.map((h) => {
      const path = Skia.Path.Make();
      const x = ((h.peakTimeSec * 1000) / timelineDurationMs) * width;
      path.moveTo(x, 0);
      path.lineTo(x, canvasHeight);
      return path;
    });
  }, [phaseHighlights, timelineDurationMs, width, canvasHeight]);

  return (
    <View style={styles.container}>
      {/* 백그라운드 Skia Area 차트 오버레이 */}
      {graphData && (
        <View
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            bottom: 35,
            height: canvasHeight,
            zIndex: 0,
          }}
        >
          <Canvas style={{ flex: 1 }}>
            {/* 1. 기본 전체 Area (연한 파란색/회색) */}
            <Path path={graphData} color="rgba(255, 255, 255, 0.25)" />

            {/* 2. 피크 구간 하이라이트 Area (빨간색 클리핑) */}
            {redClipPath && (
              <Group clip={redClipPath}>
                <Path path={graphData} color="rgba(239, 68, 68, 0.85)" />
              </Group>
            )}

            {/* 3. 피크 시점 빨간 수직 마커 (자동정지 지점) */}
            {peakMarkerPaths.map((markerPath, i) => (
              <Path
                key={`peak-marker-${i}`}
                path={markerPath}
                color="rgba(239, 68, 68, 0.9)"
                style="stroke"
                strokeWidth={1.5}
              />
            ))}

            {/* 4. 수직 스크러버 이동선 (현재 시점) */}
            {scrubberPath && (
              <Path path={scrubberPath} color="white" style="stroke" strokeWidth={2} />
            )}
          </Canvas>
        </View>
      )}

      <View style={styles.timelineWrapper}>
        <View style={styles.labelRow}>
          {SERVE_PHASE_LABELS.map((phase) => {
            const isActive = currentPhase === phase.key;

            return (
              <Pressable
                key={phase.key}
                style={[styles.labelButton, isActive && styles.activeLabelButton]}
                onPress={() => onPressPhase(phase.key)}
              >
                {/* 버튼 라벨 텍스트 */}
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
