import type { MotionFrame, Landmark } from '@/entities/analysis/types/analysis';

/**
 * 각 손목이 X축으로 얼마나 폭넓게 이동했는지 가로 스윕(Sweep) 거리를 측정합니다.
 * 토스하는 손은 위아래 수직(Y축) 이동이 많지만,
 * 라켓을 쥔 스윙 팔은 테이크백부터 팔로스루까지 몸통을 가로지르는 거대한 X축 횡단 궤적을 그립니다.
 */
function getHorizontalSweepSpan(frames: MotionFrame[], wristIndex: number): number {
  let minX = 1;
  let maxX = 0;
  for (let i = 0; i < frames.length; i++) {
    const lm = frames[i].landmarks[wristIndex];
    if (lm) {
      if (lm.x < minX) minX = lm.x;
      if (lm.x > maxX) maxX = lm.x;
    }
  }
  return maxX - minX;
}

/**
 * 양 손목 중 X축 횡단 궤적이 더 큰 쪽을 주사용 손(스윙 팔)으로 판별합니다.
 * 유클리드 거리 합산 시 토스 팔의 상하 운동이 스윙 팔의 운동량을 역전하는 오류가 있어
 * 가로 스윕(Horizontal Sweep) 폭만을 비교하도록 수정.
 */
function getDominantHand(frames: MotionFrame[]): 'LEFT' | 'RIGHT' {
  // 15 = Left Wrist, 16 = Right Wrist
  const leftSpan = getHorizontalSweepSpan(frames, 15);
  const rightSpan = getHorizontalSweepSpan(frames, 16);

  return rightSpan > leftSpan ? 'RIGHT' : 'LEFT';
}

/**
 * User와 Reference의 스윙하는 팔(Dominant Hand)이 서로 다르면 반전 필요 여부를 반환합니다.
 */
export function shouldMirror(userFrames: MotionFrame[], refFrames: MotionFrame[]): boolean {
  if (userFrames.length === 0 || refFrames.length === 0) return false;

  const userHand = getDominantHand(userFrames);
  const refHand = getDominantHand(refFrames);

  // 서로 주사용 손이 정 반대일 때만 거울상 반전을 지시합니다.
  return userHand !== refHand;
}

const MIRROR_MAP: Record<number, number> = {
  1: 4,
  4: 1,
  2: 5,
  5: 2,
  3: 6,
  6: 3,
  7: 8,
  8: 7,
  9: 10,
  10: 9,
  11: 12,
  12: 11,
  13: 14,
  14: 13,
  15: 16,
  16: 15,
  17: 18,
  18: 17,
  19: 20,
  20: 19,
  21: 22,
  22: 21,
  23: 24,
  24: 23,
  25: 26,
  26: 25,
  27: 28,
  28: 27,
  29: 30,
  30: 29,
  31: 32,
  32: 31,
};

/**
 * 프레임 배열의 모든 랜드마크 x좌표를 반전(1 - x)시키고,
 * 좌/우 관절 인덱스를 서로 교체(Swap)하여 대칭 이슈를 방지합니다.
 * 원본을 훼손하지 않고 새 배열을 반환합니다.
 */
export function mirrorAllFrames(frames: MotionFrame[]): MotionFrame[] {
  return frames.map((frame) => {
    // 기존 랜드마크 길이만큼 새 배열 초기화
    const newLandmarks = new Array(frame.landmarks.length);

    frame.landmarks.forEach((lm: Landmark, index: number) => {
      // 매핑된 맞은편 인덱스가 있으면 그 곳에 배치하고, 없면(0번 코 등) 그대로 유지
      const swappedIndex = MIRROR_MAP[index] !== undefined ? MIRROR_MAP[index] : index;
      newLandmarks[swappedIndex] = {
        ...lm,
        x: 1 - lm.x, // X 좌표 거울상 반전
      };
    });

    return {
      ...frame,
      landmarks: newLandmarks,
    };
  });
}
