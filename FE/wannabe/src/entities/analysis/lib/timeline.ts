import type { PhaseKey } from '@/entities/analysis/model/ServePhase';
import type { AnalysisPhaseDto } from '@/entities/analysis/model/analysis';

type ServePhaseRatio = {
  key: PhaseKey;
  startRatio: number;
  endRatio: number;
};

const SERVE_PHASE_ORDER: PhaseKey[] = ['toss', 'backswing', 'finish'];

export function isPhaseKey(value: string): value is PhaseKey {
  return value === 'toss' || value === 'backswing' || value === 'finish';
}

function getOrderedServePhases(phases: AnalysisPhaseDto[]): AnalysisPhaseDto[] {
  // Server 응답 순서와 무관하게 UI는 항상 toss -> backswing -> finish 순서로 다룬다.
  return SERVE_PHASE_ORDER.map((key) => phases.find((phase) => phase.name === key)).filter(
    (phase): phase is AnalysisPhaseDto => Boolean(phase),
  );
}

export function getServePhaseRatios(phases: AnalysisPhaseDto[]): ServePhaseRatio[] {
  const orderedPhases = getOrderedServePhases(phases);

  if (orderedPhases.length === 0) {
    return [];
  }

  const timelineStart = orderedPhases[0].start_ms;
  const timelineEnd = orderedPhases[orderedPhases.length - 1].end_ms;
  const totalDuration = timelineEnd - timelineStart;

  if (totalDuration <= 0) {
    // 비정상 데이터여도 렌더가 깨지지 않도록 0 비율로 fallback 한다.
    return orderedPhases.map((phase) => ({
      key: phase.name as PhaseKey,
      startRatio: 0,
      endRatio: 0,
    }));
  }

  return orderedPhases.map((phase) => ({
    key: phase.name as PhaseKey,
    startRatio: (phase.start_ms - timelineStart) / totalDuration,
    endRatio: (phase.end_ms - timelineStart) / totalDuration,
  }));
}

export function getCurrentServePhaseFromPhases(
  currentTimeSec: number,
  phases: AnalysisPhaseDto[],
): PhaseKey {
  const orderedPhases = getOrderedServePhases(phases);

  if (orderedPhases.length === 0) {
    return 'toss';
  }

  const currentTimeMs = currentTimeSec * 1000;
  const matchedPhase = orderedPhases.find((phase, index) => {
    const isLastPhase = index === orderedPhases.length - 1;

    if (isLastPhase) {
      // 마지막 phase만 end 포함으로 처리해 마지막 프레임을 놓치지 않는다.
      return currentTimeMs >= phase.start_ms && currentTimeMs <= phase.end_ms;
    }

    // 경계 시점(start === 이전 end)에는 다음 phase가 선택되도록 end는 미포함으로 처리한다.
    return currentTimeMs >= phase.start_ms && currentTimeMs < phase.end_ms;
  });

  if (matchedPhase && isPhaseKey(matchedPhase.name)) {
    return matchedPhase.name;
  }

  const firstPhase = orderedPhases[0];
  if (currentTimeMs < firstPhase.start_ms && isPhaseKey(firstPhase.name)) {
    return firstPhase.name;
  }

  const lastPhase = orderedPhases[orderedPhases.length - 1];
  if (isPhaseKey(lastPhase.name)) {
    return lastPhase.name;
  }

  return 'toss';
}

export function getServeTimelineProgressFromPhases(
  currentTimeSec: number,
  phases: AnalysisPhaseDto[],
): number {
  const orderedPhases = getOrderedServePhases(phases);

  if (orderedPhases.length === 0) {
    return 0;
  }

  const currentTimeMs = currentTimeSec * 1000;
  const timelineStart = orderedPhases[0].start_ms;
  const timelineEnd = orderedPhases[orderedPhases.length - 1].end_ms;
  const totalDuration = timelineEnd - timelineStart;

  if (totalDuration <= 0 || currentTimeMs <= timelineStart) {
    return 0;
  }

  if (currentTimeMs >= timelineEnd) {
    return 1;
  }

  // progress는 현재 phase와 무관하게 전체 timeline 길이 기준 0~1 값이다.
  return (currentTimeMs - timelineStart) / totalDuration;
}

export function getSeekTimeByPhase(phaseKey: PhaseKey, phases: AnalysisPhaseDto[]): number {
  const orderedPhases = getOrderedServePhases(phases);
  const targetPhase = orderedPhases.find((phase) => phase.name === phaseKey);

  if (!targetPhase) {
    return 0;
  }

  // 경계 직전 phase로 이동하는 경우를 대비해 1ms 뒤로 이동
  const SEEK_EPSILON_MS = 1;
  return (targetPhase.start_ms + SEEK_EPSILON_MS) / 1000;
}

export function getTimelineDurationMs(phases: AnalysisPhaseDto[]): number {
  const orderedPhases = getOrderedServePhases(phases);

  if (orderedPhases.length === 0) {
    return 0;
  }

  return orderedPhases[orderedPhases.length - 1].end_ms - orderedPhases[0].start_ms;
}

export function getTimelineStartMs(phases: AnalysisPhaseDto[]): number {
  const orderedPhases = getOrderedServePhases(phases);

  if (orderedPhases.length === 0) {
    return 0;
  }

  return orderedPhases[0].start_ms;
}

export function mapVideoTimeToTimelineTimeSec(
  videoCurrentTimeSec: number,
  videoDurationSec: number | null,
  timelineDurationMs: number | null,
  timelineStartMs = 0,
): number {
  // 실제 영상은 0초부터 시작하지만 timeline은 start_ms 오프셋을 가질 수 있어서 보정이 필요하다.
  if (!timelineDurationMs || timelineDurationMs <= 0) {
    return videoCurrentTimeSec + timelineStartMs / 1000;
  }

  if (!videoDurationSec || videoDurationSec <= 0) {
    return timelineStartMs / 1000 + Math.min(videoCurrentTimeSec, timelineDurationMs / 1000);
  }

  const normalizedProgress = Math.max(0, Math.min(videoCurrentTimeSec / videoDurationSec, 1));
  return timelineStartMs / 1000 + (timelineDurationMs / 1000) * normalizedProgress;
}

export function mapTimelineTimeToVideoTimeSec(
  timelineTimeSec: number,
  videoDurationSec: number | null,
  timelineDurationMs: number | null,
  timelineStartMs = 0,
): number {
  // phase 클릭 시에는 timeline 기준 시각을 다시 player.currentTime 기준으로 되돌린다.
  if (!videoDurationSec || videoDurationSec <= 0) {
    return Math.max(timelineTimeSec - timelineStartMs / 1000, 0);
  }

  if (!timelineDurationMs || timelineDurationMs <= 0) {
    return Math.max(timelineTimeSec - timelineStartMs / 1000, 0);
  }

  const normalizedProgress = Math.max(
    0,
    Math.min((timelineTimeSec * 1000 - timelineStartMs) / timelineDurationMs, 1),
  );
  return videoDurationSec * normalizedProgress;
}
