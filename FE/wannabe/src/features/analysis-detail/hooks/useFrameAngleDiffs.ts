import { useMemo } from 'react';
import type { MotionFrame } from '@/entities/analysis/types/analysis';
import {
  calcAngleDeg,
  JOINT_ANGLE_DEFS,
  type FrameAngleDiffs,
  type JointAngleDiff,
} from '@/entities/analysis/lib/jointAngle';

/**
 * 모든 프레임에 대해 user vs reference 관절 각도 차이를 프리캐싱합니다.
 * 비디오 재생 중에는 인덱스만 조회하면 되므로 실시간 연산 부하가 없습니다.
 */
export function useFrameAngleDiffs(
  userFrames?: MotionFrame[],
  refFrames?: MotionFrame[],
): FrameAngleDiffs[] {
  return useMemo(() => {
    if (!userFrames || !refFrames || userFrames.length === 0 || refFrames.length === 0) {
      return [];
    }

    return userFrames.map((uFrame, idx) => {
      // Match by same frame index, fallback to closest time
      const rFrame = refFrames[idx] ?? refFrames[refFrames.length - 1];

      const joints: JointAngleDiff[] = JOINT_ANGLE_DEFS.map(([name, aIdx, bIdx, cIdx]) => {
        const uA = uFrame.landmarks[aIdx];
        const uB = uFrame.landmarks[bIdx];
        const uC = uFrame.landmarks[cIdx];
        const rA = rFrame.landmarks[aIdx];
        const rB = rFrame.landmarks[bIdx];
        const rC = rFrame.landmarks[cIdx];

        if (!uA || !uB || !uC || !rA || !rB || !rC) {
          return { name, jointIdx: bIdx, userAngle: 0, refAngle: 0, diff: 0 };
        }

        const userAngle = calcAngleDeg(uA, uB, uC);
        const refAngle = calcAngleDeg(rA, rB, rC);

        let diff = Math.abs(userAngle - refAngle);
        // [FIX] 90도가 넘어가는 둔각 오차에 대해, 180 반대편 예각으로 보정하여 출력 (요청 사항)
        if (diff > 90) {
          diff = 180 - diff;
        }

        return {
          name,
          jointIdx: bIdx,
          userAngle,
          refAngle,
          diff,
        };
      });

      return {
        frameIndex: idx,
        timeSec: uFrame.time_sec,
        joints,
      };
    });
  }, [userFrames, refFrames]);
}

/**
 * currentTimeSec에 가장 가까운 프레임의 angle diffs를 반환합니다.
 */
export function findAngleDiffsAtTime(
  cache: FrameAngleDiffs[],
  timeSec: number,
): FrameAngleDiffs | null {
  if (cache.length === 0) return null;

  let closest = cache[0];
  let minDiff = Math.abs(cache[0].timeSec - timeSec);

  for (let i = 1; i < cache.length; i++) {
    const d = Math.abs(cache[i].timeSec - timeSec);
    if (d < minDiff) {
      minDiff = d;
      closest = cache[i];
    }
  }

  return closest;
}
