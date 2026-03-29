import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';
import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import Animated, { SlideInUp, SlideOutUp } from 'react-native-reanimated';
import SkeletonOverlay from './SkeletonOverlay';
// SimilarityPanel import 제거 — JSX에서 주석 처리되어 미사용 상태이므로 ESLint no-unused-vars 에러 방지

import { usePhaseHighlights } from '@/features/analysis-detail/hooks/usePhaseHighlights';

import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
import {
  getCurrentServePhaseFromPhases,
  getServeTimelineProgressFromPhases,
  getTimelineDurationMs,
  getTimelineStartMs,
  mapVideoTimeToTimelineTimeSec,
} from '@/entities/analysis/lib/timeline';
import type {
  AnalysisPhaseDto,
  AnalysisSimilarityDto,
  AnalysisTimelineDto,
  MotionFrame,
} from '@/entities/analysis/types/analysis';
import { useServePhaseSeek } from '@/features/serve-phase-seek/hooks/useServePhaseSeek';
import ServePhaseTimeline from '@/features/serve-phase-seek/ui/ServePhaseTimeline';
import PlayPauseButton from '@/features/video-play-pause/ui/PlayPauseButton';

import { styles } from './AnalysisVideoSection.styles';

type Props = {
  isPlaying: boolean;
  onTogglePlay: () => void;
  videoUrl: string | null;
  isLoading?: boolean;
  errorMessage?: string | null;
  timeline?: AnalysisTimelineDto | null;
  phases: AnalysisPhaseDto[];
  onVideoTimeUpdate?: (time: number) => void;
  onTimelineTimeUpdate?: (time: number) => void;
  motionFrames?: MotionFrame[];
  referenceFrames?: MotionFrame[];
  similarity?: AnalysisSimilarityDto | null;
  angleDiffCache?: FrameAngleDiffs[];
};

export default function AnalysisVideoSection({
  isPlaying,
  onTogglePlay,
  videoUrl,
  isLoading = false,
  errorMessage = null,
  timeline = null,
  phases,
  onVideoTimeUpdate,
  onTimelineTimeUpdate,
  motionFrames,
  referenceFrames,
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  similarity,
  angleDiffCache,
}: Props) {
  const [showIndicator, setShowIndicator] = useState(true);
  const [currentTime, setCurrentTime] = useState(0);
  const [playbackError, setPlaybackError] = useState<string | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const [isSourceLoaded, setIsSourceLoaded] = useState(false);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  //배속 및 드롭다운 상태
  const [playbackRate, setPlaybackRate] = useState(0.6);
  const [isRateMenuOpen, setIsRateMenuOpen] = useState(false);

  const pausedPhasesRef = useRef<Set<string>>(new Set());

  const player = useVideoPlayer(
    videoUrl
      ? {
          uri: videoUrl,
        }
      : null,
    (videoPlayer) => {
      videoPlayer.loop = true;
      // [Phase 1-2] 0.1 → 0.2로 변경하여 리렌더 횟수를 초당 10회 → 5회로 감소
      videoPlayer.timeUpdateEventInterval = 0.2;
    },
  );

  useEffect(() => {
    setPlaybackError(null);
    setIsSourceLoaded(false);
    setCurrentTime(0);
  }, [videoUrl]);

  useEffect(() => {
    if (!player) {
      return;
    }

    if (isPlaying) {
      player.play();
    } else {
      player.pause();
    }
  }, [isPlaying, player]);

  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  //배속 값이 변경되면 expo-video player 속도에 즉시 동기화
  useEffect(() => {
    if (player) {
      player.playbackRate = playbackRate;
    }
  }, [playbackRate, player]);

  //슬라이더 드래그 도중 혹은 완료 시 호출될 핸들러
  const handleRateChange = (rate: number) => {
    setPlaybackRate(rate);
  };

  const phaseHighlights = usePhaseHighlights(angleDiffCache, phases);
  const phaseHighlightsRef = useRef(phaseHighlights);
  phaseHighlightsRef.current = phaseHighlights;

  const timelineDurationMs = useMemo(() => {
    if (timeline?.total_duration_ms && timeline.total_duration_ms > 0) {
      return timeline.total_duration_ms;
    }
    return getTimelineDurationMs(phases);
  }, [timeline, phases]);

  const timelineStartMs = useMemo(() => getTimelineStartMs(phases), [phases]);

  const timelineDurationMsRef = useRef(timelineDurationMs);
  timelineDurationMsRef.current = timelineDurationMs;
  const timelineStartMsRef = useRef(timelineStartMs);
  timelineStartMsRef.current = timelineStartMs;

  const syncedTimelineTime = useMemo(() => {
    const videoDurationSec =
      typeof player?.duration === 'number' &&
      Number.isFinite(player.duration) &&
      player.duration > 0
        ? player.duration
        : null;
    return mapVideoTimeToTimelineTimeSec(
      currentTime,
      videoDurationSec,
      timelineDurationMs,
      timelineStartMs,
    );
  }, [currentTime, player?.duration, timelineDurationMs, timelineStartMs]);

  const currentPhase = useMemo(() => {
    return getCurrentServePhaseFromPhases(syncedTimelineTime, phases);
  }, [syncedTimelineTime, phases]);

  const progress = useMemo(() => {
    return getServeTimelineProgressFromPhases(syncedTimelineTime, phases);
  }, [syncedTimelineTime, phases]);

  // Reference 데이터와 User 데이터의 비디오 길이가 다르거나 시작 시간이 달라도
  // 전체 진척도(progress 0~1)를 서로 매핑하여 강제로 똑같은 싱크로 재생되게 만듭니다.
  const expectedRefTimeSec = useMemo(() => {
    if (!referenceFrames || referenceFrames.length === 0) return 0;
    const refStartSec = referenceFrames[0].time_sec;
    const refEndSec = referenceFrames[referenceFrames.length - 1].time_sec;
    return refStartSec + progress * (refEndSec - refStartSec);
  }, [progress, referenceFrames]);

  const { pendingSeek, handlePressPhase, handleTimeUpdate } = useServePhaseSeek({
    player,
    phases,
    timelineDurationMs,
    timelineStartMs,
    onVideoTimeUpdate,
    onTimelineTimeUpdate,
  });

  const prevTimeRef = useRef(0);

  useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
    setCurrentTime(nextCurrentTime);
    handleTimeUpdate(nextCurrentTime);

    // Reset highlight tracking when video loops back (time jumps backward)
    if (nextCurrentTime < prevTimeRef.current - 0.5 && pausedPhasesRef.current.size > 0) {
      pausedPhasesRef.current.clear();
    }
    prevTimeRef.current = nextCurrentTime;

    // ── 오차 최대 프레임 자동 일시정지 ──
    const highlights = phaseHighlightsRef.current;
    if (isPlaying) {
      for (const h of highlights) {
        if (pausedPhasesRef.current.has(h.phase)) continue;

        // syncedTimelineTime 대신 nextCurrentTime을 직접 사용 (비디오-타임라인 1:1 매핑 반영)
        const currentTimelineSec = nextCurrentTime;

        // 현재 시간이 피크 시간 ±0.15초 범위 내이면 정지
        if (Math.abs(currentTimelineSec - h.peakTimeSec) < 0.15) {
          pausedPhasesRef.current.add(h.phase);
          player.pause();
          onTogglePlay(); // 부모 컴포넌트 재생 상태 동기화 (오버레이 표시 트리거)
          break;
        }
      }
    }
  });

  useEventListener(player, 'sourceLoad', () => {
    setIsSourceLoaded(true);
    setPlaybackError(null);

    if (isPlaying) {
      player.play();
    }
  });

  useEventListener(player, 'statusChange', ({ status, error }) => {
    if (status === 'error') {
      setPlaybackError(error?.message?.trim() || '영상 소스를 불러오지 못했습니다.');
      return;
    }

    if (status === 'readyToPlay') {
      setPlaybackError(null);
    }
  });

  const handlePress = () => {
    if (!player || !videoUrl) {
      return;
    }

    onTogglePlay();
    setShowIndicator(true);

    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    timeoutRef.current = setTimeout(() => {
      setShowIndicator(false);
    }, 1500);
  };

  if (isLoading) {
    return (
      <View style={styles.container}>
        <View style={styles.videoCard}>
          <View style={[styles.video, { alignItems: 'center', justifyContent: 'center' }]}>
            <ActivityIndicator />
            <Text style={{ marginTop: 8, color: '#fff' }}>영상 정보를 불러오는 중...</Text>
          </View>
        </View>
      </View>
    );
  }

  if (errorMessage || playbackError || !videoUrl || !player) {
    return (
      <View style={styles.container}>
        <View style={styles.videoCard}>
          <View style={[styles.video, { alignItems: 'center', justifyContent: 'center' }]}>
            <Text style={{ color: '#fff', textAlign: 'center', paddingHorizontal: 24 }}>
              {errorMessage ?? playbackError ?? '영상 URL을 불러오지 못했습니다.'}
            </Text>
          </View>
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.videoCard}>
        <VideoView
          player={player}
          style={styles.video}
          nativeControls={false}
          //영상 여백제거
          contentFit="cover"
          surfaceType="textureView"
        />

        {motionFrames && motionFrames.length > 0 && (
          <SkeletonOverlay
            frames={motionFrames}
            currentTimeSec={syncedTimelineTime || currentTime}
            // [Phase 2-1] 재생 상태를 전달하여 재생 중에는 경량 렌더링 모드 사용
            isPlaying={isPlaying}
            refFrame={
              referenceFrames && referenceFrames.length > 0
                ? referenceFrames.reduce((best, f) =>
                    Math.abs(f.time_sec - expectedRefTimeSec) <
                    Math.abs(best.time_sec - expectedRefTimeSec)
                      ? f
                      : best,
                  )
                : null
            }
          />
        )}

        {/* [비활성화] SimilarityPanel - 매 프레임마다 angleDiffCache를 순회하여 재생 중 끊김(jank) 유발 */}
        {/* <SimilarityPanel
          currentPhase={currentPhase}
          currentTimeSec={syncedTimelineTime || currentTime}
          angleDiffCache={angleDiffCache}
          phases={phases}
        /> */}

        <Pressable style={styles.overlay} onPress={handlePress}>
          {showIndicator && (
            <View style={styles.centerIndicator}>
              <PlayPauseButton isPlaying={isPlaying} />
            </View>
          )}
        </Pressable>
        {/* 우측 상단 배속 드롭다운 (공모양) */}
        <View style={styles.rateDropdownWrapper}>
          <Pressable
            style={styles.rateDropdownButton}
            onPress={() => setIsRateMenuOpen(!isRateMenuOpen)}
          >
            <Text style={styles.rateDropdownText}>
              {[
                { label: 'X2', rate: 1.2 },
                { label: 'X1.5', rate: 0.9 },
                { label: 'X1', rate: 0.6 },
                { label: 'X0.5', rate: 0.3 },
                { label: 'X0.25', rate: 0.15 },
              ].find((o) => o.rate === playbackRate)?.label || 'X1'}
            </Text>
          </Pressable>

          {isRateMenuOpen && (
            <Animated.View
              entering={SlideInUp.duration(500)}
              exiting={SlideOutUp.duration(500)}
              style={styles.rateMenuList}
            >
              {[
                { label: 'X2', rate: 1.2 },
                { label: 'X1.5', rate: 0.9 },
                { label: 'X1', rate: 0.6 },
                { label: 'X0.5', rate: 0.3 },
                { label: 'X0.25', rate: 0.15 },
              ].map((option) => (
                <Pressable
                  key={option.label}
                  style={styles.rateMenuItem}
                  onPress={() => {
                    handleRateChange(option.rate);
                    setIsRateMenuOpen(false);
                  }}
                >
                  <Text
                    style={[
                      styles.rateMenuText,
                      playbackRate === option.rate && styles.rateMenuTextActive,
                    ]}
                  >
                    {option.label}
                  </Text>
                </Pressable>
              ))}
            </Animated.View>
          )}
        </View>

        <View style={styles.phaseTabsOverlay}>
          <ServePhaseTimeline
            progress={progress}
            currentTimeSec={currentTime}
            currentPhase={pendingSeek?.phase ?? currentPhase}
            phases={phases}
            onPressPhase={handlePressPhase}
            angleDiffCache={angleDiffCache}
            phaseHighlights={phaseHighlights}
            timelineDurationMs={timelineDurationMs}
          />
        </View>
      </View>
    </View>
  );
}
