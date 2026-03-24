import type { Landmark } from '@/entities/analysis/types/analysis';

/**
 * 3점 좌표(A, B, C)에서 B를 꼭짓점으로 하는 각도를 도(°) 단위로 반환합니다.
 */
export function calcAngleDeg(a: Landmark, b: Landmark, c: Landmark): number {
  const baX = a.x - b.x;
  const baY = a.y - b.y;
  const bcX = c.x - b.x;
  const bcY = c.y - b.y;

  const dot = baX * bcX + baY * bcY;
  const magBA = Math.sqrt(baX * baX + baY * baY);
  const magBC = Math.sqrt(bcX * bcX + bcY * bcY);

  if (magBA === 0 || magBC === 0) return 0;

  const cosAngle = Math.max(-1, Math.min(1, dot / (magBA * magBC)));
  return Math.acos(cosAngle) * (180 / Math.PI);
}

/**
 * 관절 각도 정의 배열.
 * 각 항목은 [이름, A인덱스, B인덱스(꼭짓점), C인덱스] 형태입니다.
 */
export const JOINT_ANGLE_DEFS: [string, number, number, number][] = [
  ['왼어깨', 13, 11, 23],
  ['오른어깨', 14, 12, 24],
  ['왼팔꿈치', 11, 13, 15],
  ['오른팔꿈치', 12, 14, 16],
  ['왼손목', 13, 15, 19],
  ['오른손목', 14, 16, 20],
  ['왼엉덩이', 11, 23, 25],
  ['오른엉덩이', 12, 24, 26],
  ['왼무릎', 23, 25, 27],
  ['오른무릎', 24, 26, 28],
  ['왼발목', 25, 27, 31],
  ['오른발목', 26, 28, 32],
];

export type JointAngleDiff = {
  name: string;
  jointIdx: number; // B (꼭짓점) 인덱스
  userAngle: number;
  refAngle: number;
  diff: number; // |user - ref| in degrees
};

export type FrameAngleDiffs = {
  frameIndex: number;
  timeSec: number;
  joints: JointAngleDiff[];
};
