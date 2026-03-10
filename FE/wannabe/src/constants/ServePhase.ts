// 서브 단계 타입
// → 단계 선택 상태와 타임라인 로직에서 공통으로 사용
export type PhaseKey = 'toss' | 'backswing' | 'finish';

// 테스트용 서브 단계 타임스탬프 (초 단위)
// → 실제로는 백엔드 응답으로 교체 예정
export const SERVE_PHASE_TIMESTAMPS = {
  toss: 0,
  backswing: 1.2,
  finish: 2.5,
  end: 4.2,
} as const;

// 타임라인 라벨 목록
// → UI에서 map으로 렌더링하기 위해 상수 배열로 분리
export const SERVE_PHASE_LABELS: { key: PhaseKey; label: string }[] = [
  { key: 'toss', label: '토스' },
  { key: 'backswing', label: '백스윙' },
  { key: 'finish', label: '피니쉬' },
];

// 현재 재생 시간으로 현재 단계 계산
// → 영상 진행에 따라 현재 단계 텍스트를 강조하기 위해 사용
export function getCurrentServePhase(currentTime: number): PhaseKey {
  if (currentTime < SERVE_PHASE_TIMESTAMPS.backswing) {
    return 'toss';
  }

  if (currentTime < SERVE_PHASE_TIMESTAMPS.finish) {
    return 'backswing';
  }

  return 'finish';
}

// 현재 재생 시간 기준 타임라인 진행률 계산
// → 상단 얇은 선이 왼쪽부터 차오르는 UI 구현에 사용
// 실제 시간 비율이 아니라, 타임라인의 3개 구간을 균등한 길이로 매핑
export function getServeTimelineProgress(currentTime: number): number {
  const { toss, backswing, finish, end } = SERVE_PHASE_TIMESTAMPS;

  if (currentTime <= toss) {
    return 0;
  }

  if (currentTime < backswing) {
    const localProgress = (currentTime - toss) / (backswing - toss);
    return localProgress / 3;
  }

  if (currentTime < finish) {
    const localProgress = (currentTime - backswing) / (finish - backswing);
    return 1 / 3 + localProgress / 3;
  }

  if (currentTime < end) {
    const localProgress = (currentTime - finish) / (end - finish);
    return 2 / 3 + localProgress / 3;
  }

  return 1;
}
