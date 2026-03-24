import type { MotionFrame, Landmark } from '@/entities/analysis/types/analysis';

/**
 * User와 Reference의 첫 프레임 어깨 방향을 비교하여 반전 필요 여부를 반환합니다.
 */
export function shouldMirror(userFrames: MotionFrame[], refFrames: MotionFrame[]): boolean {
  if (userFrames.length === 0 || refFrames.length === 0) return false;

  const uL = userFrames[0].landmarks[11];
  const uR = userFrames[0].landmarks[12];
  const rL = refFrames[0].landmarks[11];
  const rR = refFrames[0].landmarks[12];

  if (!uL || !uR || !rL || !rR) return false;

  const userFacingRight = uL.x < uR.x;
  const refFacingRight = rL.x < rR.x;

  return userFacingRight !== refFacingRight;
}

/**
 * 프레임 배열의 모든 랜드마크 x좌표를 반전(1 - x)합니다.
 * 원본을 훼손하지 않고 새 배열을 반환합니다.
 */
export function mirrorAllFrames(frames: MotionFrame[]): MotionFrame[] {
  return frames.map((frame) => ({
    ...frame,
    landmarks: frame.landmarks.map((lm: Landmark) => ({
      ...lm,
      x: 1 - lm.x,
    })),
  }));
}
