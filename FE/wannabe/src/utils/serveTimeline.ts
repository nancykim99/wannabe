import type { AnalysisPhaseDto } from '@/types/analysis';
import type { PhaseKey } from '@/constants/ServePhase';

// 서버에서 내려온 phase name이 FE에서 쓰는 PhaseKey인지 확인
export function isPhaseKey(value: string): value is PhaseKey {
  return value === 'toss' || value === 'backswing' || value === 'finish';
}

// 현재 재생 시간(sec)을 기준으로 현재 단계 계산
export function getCurrentServePhaseFromPhases(
  currentTimeSec: number,
  phases: AnalysisPhaseDto[],
): PhaseKey {
  if (phases.length === 0) {
    return 'toss';
  }

  const currentTimeMs = currentTimeSec * 1000;

  const matchedPhase = phases.find(
    (phase) => currentTimeMs >= phase.start_ms && currentTimeMs <= phase.end_ms,
  );

  if (!matchedPhase || !isPhaseKey(matchedPhase.name)) {
    return 'toss';
  }

  return matchedPhase.name;
}

// 현재 재생 시간 기준 타임라인 진행률 계산
// 기존과 마찬가지로 3개 구간을 균등한 길이로 매핑
export function getServeTimelineProgressFromPhases(
  currentTimeSec: number,
  phases: AnalysisPhaseDto[],
): number {
  if (phases.length === 0) {
    return 0;
  }

  const toss = phases.find((phase) => phase.name === 'toss');
  const backswing = phases.find((phase) => phase.name === 'backswing');
  const finish = phases.find((phase) => phase.name === 'finish');

  // 필요한 phase가 하나라도 없으면 기본값 처리
  if (!toss || !backswing || !finish) {
    return 0;
  }

  const currentTimeMs = currentTimeSec * 1000;
  const tossStart = toss.start_ms;
  const backswingStart = backswing.start_ms;
  const finishStart = finish.start_ms;
  const finishEnd = finish.end_ms;

  if (currentTimeMs <= tossStart) {
    return 0;
  }

  if (currentTimeMs < backswingStart) {
    const localProgress = (currentTimeMs - tossStart) / (backswingStart - tossStart);
    return localProgress / 3;
  }

  if (currentTimeMs < finishStart) {
    const localProgress = (currentTimeMs - backswingStart) / (finishStart - backswingStart);
    return 1 / 3 + localProgress / 3;
  }

  if (currentTimeMs < finishEnd) {
    const localProgress = (currentTimeMs - finishStart) / (finishEnd - finishStart);
    return 2 / 3 + localProgress / 3;
  }

  return 1;
}

// 단계 클릭 시 이동할 시작 시간(sec) 계산
export function getSeekTimeByPhase(phaseKey: PhaseKey, phases: AnalysisPhaseDto[]): number {
  const targetPhase = phases.find((phase) => phase.name === phaseKey);

  if (!targetPhase) {
    return 0;
  }

  return targetPhase.start_ms / 1000;
}
