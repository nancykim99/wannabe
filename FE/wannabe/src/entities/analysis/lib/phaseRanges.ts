import type { AnalysisPhaseDto } from '@/entities/analysis/types/analysis';

export type PhaseRanges = Record<string, [number, number]>;

/**
 * phases 배열(서버 데이터)로부터 각 페이즈의 시간 범위(초 단위)를 동적으로 생성합니다.
 */
export function buildPhaseRanges(phases: AnalysisPhaseDto[]): PhaseRanges {
  const ranges: PhaseRanges = {};
  for (const p of phases) {
    ranges[p.name] = [p.start_ms / 1000, p.end_ms / 1000];
  }
  return ranges;
}
