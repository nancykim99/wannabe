import { useMemo } from 'react';
import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
import type { AnalysisPhaseDto } from '@/entities/analysis/types/analysis';
import { buildPhaseRanges } from '@/entities/analysis/lib/phaseRanges';

export type PhaseHighlight = {
  phase: string;
  jointName: string;
  jointIdx: number; // B landmark index
  peakTimeSec: number; // time of worst frame
  score: number; // worst diff (degrees)
};

/**
 * 각 페이즈에서 가장 점수 차이가 큰 관절과 그 피크 프레임 시간을 반환합니다.
 */
export function usePhaseHighlights(
  angleDiffCache?: FrameAngleDiffs[],
  phases?: AnalysisPhaseDto[],
): PhaseHighlight[] {
  return useMemo(() => {
    if (!angleDiffCache || angleDiffCache.length === 0 || !phases || phases.length === 0) return [];

    const phaseRanges = buildPhaseRanges(phases);
    const highlights: PhaseHighlight[] = [];

    for (const [phase, [start, end]] of Object.entries(phaseRanges)) {
      const phaseFrames = angleDiffCache.filter((f) => f.timeSec >= start && f.timeSec < end);
      if (phaseFrames.length === 0) continue;

      const jointTotals: Record<string, { total: number; count: number; idx: number }> = {};
      for (const frame of phaseFrames) {
        for (const j of frame.joints) {
          if (!jointTotals[j.name]) {
            jointTotals[j.name] = { total: 0, count: 0, idx: j.jointIdx };
          }
          jointTotals[j.name].total += j.diff;
          jointTotals[j.name].count += 1;
        }
      }

      let worstJoint = '';
      let worstAvg = 0;
      let worstIdx = 0;
      for (const [name, data] of Object.entries(jointTotals)) {
        const avg = data.total / data.count;
        if (avg > worstAvg) {
          worstAvg = avg;
          worstJoint = name;
          worstIdx = data.idx;
        }
      }

      if (!worstJoint) continue;

      let peakTime = phaseFrames[0].timeSec;
      let peakDiff = 0;
      for (const frame of phaseFrames) {
        const jd = frame.joints.find((j) => j.name === worstJoint);
        if (jd && jd.diff > peakDiff) {
          peakDiff = jd.diff;
          peakTime = frame.timeSec;
        }
      }

      highlights.push({
        phase,
        jointName: worstJoint,
        jointIdx: worstIdx,
        peakTimeSec: peakTime,
        score: Math.round(peakDiff),
      });
    }

    return highlights;
  }, [angleDiffCache, phases]);
}
