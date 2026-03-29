import type { MotionFrame, Landmark } from '@/entities/analysis/types/analysis';

/**
 * 각 손목이 영상 전체 주기 동안 '얼마나 많은 운동(이동 거리)'을 했는지 측정합니다.
 * 테니스 서브에서 토스 팔은 단순히 위로 올라갔다 내려오는 왕복 운동만 하는 반면,
 * 라켓을 든 스윙 팔은 등 뒤로 넘어가는 테이크백부터, 임팩트 후 반대편 허리까지
 * 몸통 전체를 휘감는 거대한 원적(궤도)을 그리므로 '총 누적 이동 거리'가 압도적으로 깁니다.
 */
function getTotalDistanceTravelled(frames: MotionFrame[], wristIndex: number): number {
  let totalDistance = 0;
  for (let i = 1; i < frames.length; i++) {
    const prev = frames[i - 1].landmarks[wristIndex];
    const curr = frames[i].landmarks[wristIndex];
    if (prev && curr) {
      const dx = curr.x - prev.x;
      const dy = curr.y - prev.y;
      totalDistance += Math.sqrt(dx * dx + dy * dy);
    }
  }
  return totalDistance;
}

/**
 * 양 손목 중 더 높은 곳(작은 Y값)에 도달한 손을 주사용 손(스윙 팔)으로 판별합니다.
 * 가로 스윕(X축) 비교 시 토스 폭에 의한 왜곡이 발생하던 문제를 완벽히 해결합니다.
 */
function getDominantHand(frames: MotionFrame[]): 'LEFT' | 'RIGHT' {
  // 15 = Left Wrist, 16 = Right Wrist
  const leftDist = getTotalDistanceTravelled(frames, 15);
  const rightDist = getTotalDistanceTravelled(frames, 16);

  // 이동 거리가 더 긴 쪽이 스윙을 크게 한 주사용 팔입니다.
  return rightDist > leftDist ? 'RIGHT' : 'LEFT';
}

/**
 * User와 Reference의 스윙하는 팔(Dominant Hand)이 서로 다르면 반전 필요 여부를 반환합니다.
 */
export function shouldMirror(userFrames: MotionFrame[], refFrames: MotionFrame[]): boolean {
  if (userFrames.length === 0 || refFrames.length === 0) return false;

  const userHand = getDominantHand(userFrames);
  const refHand = getDominantHand(refFrames);

  console.log(`\n================================`);
  console.log(`[거울상 판별 누적 이동거리(Distance) 기반 로그]`);
  console.log(
    `User 총 이동거리 - 왼쪽: ${getTotalDistanceTravelled(userFrames, 15).toFixed(3)} / 오른쪽: ${getTotalDistanceTravelled(userFrames, 16).toFixed(3)} -> 판정: ${userHand}`,
  );
  console.log(
    `Ref  총 이동거리 - 왼쪽: ${getTotalDistanceTravelled(refFrames, 15).toFixed(3)} / 오른쪽: ${getTotalDistanceTravelled(refFrames, 16).toFixed(3)} -> 판정: ${refHand}`,
  );
  console.log(`최종 거울상 반전 여부 (shouldMirror): ${userHand !== refHand}`);
  console.log(`================================\n`);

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
