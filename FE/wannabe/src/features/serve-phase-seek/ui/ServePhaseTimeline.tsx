import { Canvas, Group, Path, Skia } from '@shopify/react-native-skia';
import { useMemo } from 'react';
import { Pressable, Text, View, useWindowDimensions } from 'react-native';

import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
import { getServePhaseRatios } from '@/entities/analysis/lib/timeline';
import { PhaseKey, SERVE_PHASE_LABELS } from '@/entities/analysis/types/ServePhase';
import type { AnalysisPhaseDto } from '@/entities/analysis/types/analysis';
import type { PhaseHighlight } from '@/features/analysis-detail/hooks/usePhaseHighlights';

import { styles } from './ServePhaseTimeline.styles';

type Props = {
  progress: number;
  currentPhase: PhaseKey;
  phases: AnalysisPhaseDto[];
  onPressPhase: (phase: PhaseKey) => void;
  angleDiffCache?: FrameAngleDiffs[];
  phaseHighlights?: PhaseHighlight[];
  timelineDurationMs?: number;
};

export default function ServePhaseTimeline({
  progress,
  currentPhase,
  phases,
  onPressPhase,
  angleDiffCache,
  phaseHighlights,
  timelineDurationMs,
}: Props) {
  const { width } = useWindowDimensions();
  const canvasHeight = 60; // 오차율 Area 그래프의 최대 높이 지정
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

  return (
    <View style={styles.container}>
      {/* 백그라운드 Skia Area 차트 오버레이 */}
      {graphData && (
        <View
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            bottom: 60,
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
          </Canvas>
        </View>
      )}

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
