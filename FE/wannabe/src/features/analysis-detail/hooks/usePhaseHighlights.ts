import { useMemo } from 'react';
import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';

type PhaseRange = Record<string, [number, number]>;
const PHASE_RANGES: PhaseRange = {
  toss: [0, 0.6],
  backswing: [0.6, 1.2],
  finish: [1.2, 2.5],
};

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
export function usePhaseHighlights(angleDiffCache?: FrameAngleDiffs[]): PhaseHighlight[] {
  return useMemo(() => {
    if (!angleDiffCache || angleDiffCache.length === 0) return [];

    const highlights: PhaseHighlight[] = [];

    for (const [phase, [start, end]] of Object.entries(PHASE_RANGES)) {
      const phaseFrames = angleDiffCache.filter((f) => f.timeSec >= start && f.timeSec < end);
      if (phaseFrames.length === 0) continue;

      // Find the joint with the highest average diff across the phase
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

      // Find the single frame where this joint's diff is maximum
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
  }, [angleDiffCache]);
}
