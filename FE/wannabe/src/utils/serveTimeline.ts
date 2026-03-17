import type { PhaseKey } from '@/constants/ServePhase';
import type { AnalysisPhaseDto } from '@/types/analysis';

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
  // - UI는 toss -> backswing -> finish 순서 고정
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

  // - phase 길이를 실제 ms 비율로 환산
  if (totalDuration <= 0) {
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
  // - 현재 영상 시간을 timeline phase로 매핑
  const orderedPhases = getOrderedServePhases(phases);

  if (orderedPhases.length === 0) {
    return 'toss';
  }

  const currentTimeMs = currentTimeSec * 1000;
  const matchedPhase = orderedPhases.find(
    (phase) => currentTimeMs >= phase.start_ms && currentTimeMs <= phase.end_ms,
  );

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
  // - progress는 3등분 고정이 아니라 전체 timeline 길이 기준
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

  return (currentTimeMs - timelineStart) / totalDuration;
}

export function getSeekTimeByPhase(phaseKey: PhaseKey, phases: AnalysisPhaseDto[]): number {
  const orderedPhases = getOrderedServePhases(phases);
  const targetPhase = orderedPhases.find((phase) => phase.name === phaseKey);

  if (!targetPhase) {
    return 0;
  }

  return targetPhase.start_ms / 1000;
}

export function getTimelineDurationMs(phases: AnalysisPhaseDto[]): number {
  const orderedPhases = getOrderedServePhases(phases);

  if (orderedPhases.length === 0) {
    return 0;
  }

  return orderedPhases[orderedPhases.length - 1].end_ms - orderedPhases[0].start_ms;
}

export function mapVideoTimeToTimelineTimeSec(
  videoCurrentTimeSec: number,
  videoDurationSec: number | null,
  timelineDurationMs: number | null,
): number {
  // - 영상 진행률을 timeline 시간으로 변환
  if (!timelineDurationMs || timelineDurationMs <= 0) {
    return videoCurrentTimeSec;
  }

  if (!videoDurationSec || videoDurationSec <= 0) {
    return Math.min(videoCurrentTimeSec, timelineDurationMs / 1000);
  }

  const normalizedProgress = Math.max(0, Math.min(videoCurrentTimeSec / videoDurationSec, 1));
  return (timelineDurationMs / 1000) * normalizedProgress;
}

export function mapTimelineTimeToVideoTimeSec(
  timelineTimeSec: number,
  videoDurationSec: number | null,
  timelineDurationMs: number | null,
): number {
  // - phase 탭 클릭 시 timeline 시간을 실제 영상 시간으로 역변환
  if (!videoDurationSec || videoDurationSec <= 0) {
    return timelineTimeSec;
  }

  if (!timelineDurationMs || timelineDurationMs <= 0) {
    return timelineTimeSec;
  }

  const normalizedProgress = Math.max(
    0,
    Math.min((timelineTimeSec * 1000) / timelineDurationMs, 1),
  );
  return videoDurationSec * normalizedProgress;
}
