import type { PhaseKey } from '@/entities/analysis/types/ServePhase';
import type { AnalysisPhaseDto } from '@/entities/analysis/types/analysis';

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
  _videoDurationSec: number | null,
  _timelineDurationMs: number | null,
  _timelineStartMs = 0,
): number {
  // [수정됨] 영상 전체 길이를 AI 분석 구간에 강제로 비례 매핑하던(normalizedProgress) 로직 제거.
  // 스켈레톤 JSON 데이터의 time_sec는 비디오의 절대 시간과 완벽히 1:1로 일치하므로, 
  // 비디오의 현재 시간(videoCurrentTimeSec)을 그대로 반환하여 싱크가 어긋나는 문제를 해결함.
  return videoCurrentTimeSec;
}

export function mapTimelineTimeToVideoTimeSec(
  timelineTimeSec: number,
  _videoDurationSec: number | null,
  _timelineDurationMs: number | null,
  _timelineStartMs = 0,
): number {
  // [수정됨] 타임라인 시간과 비디오 플레이어 시간이 1:1로 매핑되게 변경하였으므로,
  // 타임라인에서 클릭한 특정 구간의 시간(절대 시간)을 player.currentTime으로 돌려줄 때에도 
  // 비율 변환(normalizedProgress) 없이 절대 시간을 그대로 사용하여 정확히 해당 시점으로 Seek 함.
  return timelineTimeSec;
}
