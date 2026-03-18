import { useEffect, useRef, useState } from 'react';
import type { PhaseKey } from '@/entities/analysis/model/ServePhase';
import type { AnalysisPhaseDto } from '@/entities/analysis/model/analysis';
import {
  getSeekTimeByPhase,
  mapTimelineTimeToVideoTimeSec,
  mapVideoTimeToTimelineTimeSec,
} from '@/entities/analysis/lib/timeline';

type Params = {
  player: { duration?: number; currentTime: number } | null;
  phases: AnalysisPhaseDto[];
  timelineDurationMs: number | null;
  timelineStartMs: number;
  onVideoTimeUpdate?: (time: number) => void;
  onTimelineTimeUpdate?: (time: number) => void;
};

export function useServePhaseSeek({
  player,
  phases,
  timelineDurationMs,
  timelineStartMs,
  onVideoTimeUpdate,
  onTimelineTimeUpdate,
}: Params) {
  const [pendingSeek, setPendingSeek] = useState<{
    phase: PhaseKey;
    targetVideoTime: number;
    requestedAt: number;
  } | null>(null);

  const pendingSeekRef = useRef<typeof pendingSeek>(null);

  useEffect(() => {
    pendingSeekRef.current = pendingSeek;
  }, [pendingSeek]);

  const handlePressPhase = (phase: PhaseKey) => {
    if (!player) return;

    const targetTimelineTime = getSeekTimeByPhase(phase, phases);
    const videoDurationSec = typeof player.duration === 'number' ? player.duration : null;

    const targetVideoTime = mapTimelineTimeToVideoTimeSec(
      targetTimelineTime,
      videoDurationSec,
      timelineDurationMs,
      timelineStartMs,
    );

    const nextPendingSeek = {
      phase,
      targetVideoTime,
      requestedAt: Date.now(),
    };

    pendingSeekRef.current = nextPendingSeek;
    setPendingSeek(nextPendingSeek);
    player.currentTime = targetVideoTime;
    onVideoTimeUpdate?.(targetVideoTime);
    onTimelineTimeUpdate?.(
      mapVideoTimeToTimelineTimeSec(
        targetVideoTime,
        videoDurationSec,
        timelineDurationMs,
        timelineStartMs,
      ),
    );
  };

  const handleTimeUpdate = (nextCurrentTime: number) => {
    const activePendingSeek = pendingSeekRef.current;

    if (activePendingSeek) {
      const isNearSeekTarget =
        Math.abs(nextCurrentTime - activePendingSeek.targetVideoTime) <= 0.15;
      const isSeekStalled = Date.now() - activePendingSeek.requestedAt > 1200;

      if (!isNearSeekTarget && !isSeekStalled) {
        return;
      }

      if (!isNearSeekTarget) {
        setPendingSeek(null);
        onVideoTimeUpdate?.(activePendingSeek.targetVideoTime);
        return;
      }

      setPendingSeek(null);
    }

    const videoDurationSec =
      typeof player?.duration === 'number' &&
      Number.isFinite(player.duration) &&
      player.duration > 0
        ? player.duration
        : null;

    onVideoTimeUpdate?.(nextCurrentTime);
    onTimelineTimeUpdate?.(
      mapVideoTimeToTimelineTimeSec(
        nextCurrentTime,
        videoDurationSec,
        timelineDurationMs,
        timelineStartMs,
      ),
    );
  };

  return {
    pendingSeek,
    handlePressPhase,
    handleTimeUpdate,
  };
}
