// 서브 단계 타입
// → 단계 선택 상태와 타임라인 로직에서 공통으로 사용
export type PhaseKey = 'toss' | 'backswing' | 'finish';

// 타임라인 라벨 목록
// → UI에서 map으로 렌더링하기 위해 상수 배열로 분리
export const SERVE_PHASE_LABELS: { key: PhaseKey; label: string }[] = [
  { key: 'toss', label: '토스' },
  { key: 'backswing', label: '백스윙' },
  { key: 'finish', label: '피니쉬' },
];
