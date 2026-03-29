import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';
import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import Animated, { SlideInUp, SlideOutUp } from 'react-native-reanimated';
import SkeletonOverlay from './SkeletonOverlay';
// SimilarityPanel import 제거 — JSX에서 주석 처리되어 미사용 상태이므로 ESLint no-unused-vars 에러 방지

import { useFrameAngleDiffs } from '@/features/analysis-detail/hooks/useFrameAngleDiffs';
import { usePhaseHighlights } from '@/features/analysis-detail/hooks/usePhaseHighlights';

import {
  getCurrentServePhaseFromPhases,
  getServeTimelineProgressFromPhases,
  getTimelineDurationMs,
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
      // [Phase 1-2] 스켈레톤 화면 딜레이(지연) 현상 해결을 위해
      // 업데이트 간격을 기존 0.2초(5FPS)에서 0.033초(약 30FPS)로 대폭 상향
      videoPlayer.timeUpdateEventInterval = 0.033;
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

  const timelineDurationMs = useMemo(() => {
    if (timeline?.total_duration_ms && timeline.total_duration_ms > 0) {
      return timeline.total_duration_ms;
    }
    return getTimelineDurationMs(phases);
  }, [timeline, phases]);

  // ===== [핵심 수정] 비디오 앞쪽 패딩(준비 동작) 보정 =====
  // 비디오(2.7초)가 분석 데이터(1.57초)보다 길면, 그 차이가 앞쪽 패딩입니다.
  // 모든 스켈레톤/페이즈 타임스탬프에 이 패딩만큼 더해서 비디오 좌표계와 일치시킵니다.
  const paddingOffsetSec = useMemo(() => {
    const videoDurationSec = player?.duration;
    if (!videoDurationSec || !timelineDurationMs || timelineDurationMs <= 0) return 0;
    const analysisDurationSec = timelineDurationMs / 1000;
    if (analysisDurationSec >= videoDurationSec) return 0; // 패딩 없음
    return videoDurationSec - analysisDurationSec;
  }, [player?.duration, timelineDurationMs]);

  // 패딩 보정된 프레임 데이터 (time_sec += paddingOffset)
  const adjustedMotionFrames = useMemo(() => {
    if (!motionFrames || paddingOffsetSec === 0) return motionFrames;
    return motionFrames.map((f) => ({ ...f, time_sec: f.time_sec + paddingOffsetSec }));
  }, [motionFrames, paddingOffsetSec]);

  const adjustedReferenceFrames = useMemo(() => {
    if (!referenceFrames || paddingOffsetSec === 0) return referenceFrames;
    return referenceFrames.map((f) => ({ ...f, time_sec: f.time_sec + paddingOffsetSec }));
  }, [referenceFrames, paddingOffsetSec]);

  // 패딩 보정된 페이즈 데이터 (start_ms/end_ms += paddingOffset)
  const adjustedPhases = useMemo(() => {
    if (!phases || paddingOffsetSec === 0) return phases;
    const offsetMs = paddingOffsetSec * 1000;
    return phases.map((p) => ({
      ...p,
      start_ms: p.start_ms + offsetMs,
      end_ms: p.end_ms + offsetMs,
    }));
  }, [phases, paddingOffsetSec]);

  // 패딩 보정된 프레임으로 angleDiffCache 재계산 (좌표계 일치)
  // 이렇게 하면 angleDiffCache.timeSec이 비디오 좌표계(패딩 포함)와 동일해져서
  // adjustedPhases와 자연스럽게 매칭됩니다.
  const adjustedAngleDiffCache = useFrameAngleDiffs(adjustedMotionFrames, adjustedReferenceFrames);

  const phaseHighlights = usePhaseHighlights(adjustedAngleDiffCache, adjustedPhases);
  const phaseHighlightsRef = useRef(phaseHighlights);
  phaseHighlightsRef.current = phaseHighlights;

  const timelineDurationMsRef = useRef(timelineDurationMs);
  timelineDurationMsRef.current = timelineDurationMs;
  const syncedTimelineTime = useMemo(() => {
    return mapVideoTimeToTimelineTimeSec(currentTime);
  }, [currentTime]);

  const currentPhase = useMemo(() => {
    return getCurrentServePhaseFromPhases(syncedTimelineTime, adjustedPhases);
  }, [syncedTimelineTime, adjustedPhases]);

  const progress = useMemo(() => {
    return getServeTimelineProgressFromPhases(syncedTimelineTime, adjustedPhases);
  }, [syncedTimelineTime, adjustedPhases]);

  const { pendingSeek, handlePressPhase, handleTimeUpdate } = useServePhaseSeek({
    player,
    phases: adjustedPhases,
    timelineDurationMs,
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

        {adjustedMotionFrames && adjustedMotionFrames.length > 0 && (
          <SkeletonOverlay
            frames={adjustedMotionFrames}
            currentTimeSec={syncedTimelineTime || currentTime}
            // [Phase 2-1] 재생 상태를 전달하여 재생 중에는 경량 렌더링 모드 사용
            isPlaying={isPlaying}
            refFrame={
              adjustedReferenceFrames && adjustedReferenceFrames.length > 0
                ? adjustedReferenceFrames.reduce((best, f) =>
                    Math.abs(f.time_sec - (syncedTimelineTime || currentTime)) <
                    Math.abs(best.time_sec - (syncedTimelineTime || currentTime))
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
            phases={adjustedPhases}
            onPressPhase={handlePressPhase}
            angleDiffCache={adjustedAngleDiffCache}
            phaseHighlights={phaseHighlights}
            timelineDurationMs={player?.duration ? player.duration * 1000 : timelineDurationMs}
          />
        </View>
      </View>
    </View>
  );
}
