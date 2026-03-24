import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';
import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Dimensions, Pressable, Text, View } from 'react-native';
import Animated, { SlideInUp, SlideOutUp } from 'react-native-reanimated';
import SkeletonOverlay from './SkeletonOverlay';
import SimilarityPanel from './SimilarityPanel';
import DualSkeletonPanel from './DualSkeletonPanel';
import JointHighlightTag from './JointHighlightTag';
import ProJointGuide from './ProJointGuide';

import { usePhaseHighlights } from '@/features/analysis-detail/hooks/usePhaseHighlights';

import {
  getCurrentServePhaseFromPhases,
  getServeTimelineProgressFromPhases,
  getTimelineDurationMs,
  getTimelineStartMs,
  mapVideoTimeToTimelineTimeSec,
} from '@/entities/analysis/lib/timeline';
import type {
  AnalysisPhaseDto,
  AnalysisTimelineDto,
  MotionFrame,
  AnalysisSimilarityDto,
} from '@/entities/analysis/types/analysis';
import type { FrameAngleDiffs } from '@/entities/analysis/lib/jointAngle';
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
  const highlightTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  //배속 및 드롭다운 상태
  const [playbackRate, setPlaybackRate] = useState(10);
  const [isRateMenuOpen, setIsRateMenuOpen] = useState(false);
  // Auto-pause highlight state
  const [activeHighlight, setActiveHighlight] = useState<{
    jointName: string;
    jointIdx: number;
  } | null>(null);
  const pausedPhasesRef = useRef<Set<string>>(new Set());

  const player = useVideoPlayer(
    videoUrl
      ? {
          uri: videoUrl,
        }
      : null,
    (videoPlayer) => {
      videoPlayer.loop = true;
      videoPlayer.timeUpdateEventInterval = 0.1;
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
      if (highlightTimeoutRef.current) {
        clearTimeout(highlightTimeoutRef.current);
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

  const { pendingSeek, handlePressPhase, handleTimeUpdate } = useServePhaseSeek({
    player,
    phases,
    timelineDurationMs,
    timelineStartMs,
    onVideoTimeUpdate,
    onTimelineTimeUpdate,
  });

  const activeHighlightRef = useRef(false);
  const prevTimeRef = useRef(0);

  useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
    setCurrentTime(nextCurrentTime);
    handleTimeUpdate(nextCurrentTime);

    // Reset highlight tracking when video loops back (time jumps backward)
    if (nextCurrentTime < prevTimeRef.current - 0.5 && pausedPhasesRef.current.size > 0) {
      pausedPhasesRef.current.clear();
    }
    prevTimeRef.current = nextCurrentTime;

    // Auto-pause highlight check — use refs to avoid stale closure
    const highlights = phaseHighlightsRef.current;
    if (!activeHighlightRef.current && highlights.length > 0) {
      const videoDur =
        typeof player?.duration === 'number' &&
        Number.isFinite(player.duration) &&
        player.duration > 0
          ? player.duration
          : null;
      const t = mapVideoTimeToTimelineTimeSec(
        nextCurrentTime,
        videoDur,
        timelineDurationMsRef.current,
        timelineStartMsRef.current,
      );

      for (const h of highlights) {
        if (pausedPhasesRef.current.has(h.phase)) continue;
        if (Math.abs(t - h.peakTimeSec) < 0.15) {
          pausedPhasesRef.current.add(h.phase);
          activeHighlightRef.current = true;
          player.pause();
          setActiveHighlight({ jointName: h.jointName, jointIdx: h.jointIdx });
          highlightTimeoutRef.current = setTimeout(() => {
            setActiveHighlight(null);
            activeHighlightRef.current = false;
            player.play();
          }, 2000);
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
          />
        )}

        <SimilarityPanel
          currentPhase={currentPhase}
          currentTimeSec={syncedTimelineTime || currentTime}
          angleDiffCache={angleDiffCache}
          phases={phases}
        />

        <DualSkeletonPanel
          userFrames={motionFrames}
          refFrames={referenceFrames}
          currentTimeSec={syncedTimelineTime || currentTime}
        />

        {activeHighlight &&
          motionFrames &&
          motionFrames.length > 0 &&
          (() => {
            const t = syncedTimelineTime || currentTime;
            const userFrame = motionFrames.reduce((prev, curr) =>
              Math.abs(curr.time_sec - t) < Math.abs(prev.time_sec - t) ? curr : prev,
            );
            const { width: vw, height: vh } = Dimensions.get('window');

            // 프로 프레임 찾기
            const refFrame =
              referenceFrames && referenceFrames.length > 0
                ? referenceFrames.reduce((prev, curr) =>
                    Math.abs(curr.time_sec - t) < Math.abs(prev.time_sec - t) ? curr : prev,
                  )
                : null;

            return (
              <>
                <JointHighlightTag
                  jointName={activeHighlight.jointName}
                  jointIdx={activeHighlight.jointIdx}
                  frame={userFrame}
                  videoWidth={vw}
                  videoHeight={vh}
                />
                {refFrame && (
                  <ProJointGuide
                    jointIdx={activeHighlight.jointIdx}
                    refFrame={refFrame}
                    width={vw}
                    height={vh}
                  />
                )}
              </>
            );
          })()}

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
              {playbackRate < 10
                ? `x1/${Math.round(10 / playbackRate)}`
                : `x${Math.round(playbackRate / 10)}`}
            </Text>
          </Pressable>

          {isRateMenuOpen && (
            <Animated.View
              entering={SlideInUp.duration(500)}
              exiting={SlideOutUp.duration(500)}
              style={styles.rateMenuList}
            >
              {[1, 5, 10, 20, 30].map((r) => {
                const label = r < 10 ? `x1/${Math.round(10 / r)}` : `x${Math.round(r / 10)}`;
                return (
                  <Pressable
                    key={r}
                    style={styles.rateMenuItem}
                    onPress={() => {
                      handleRateChange(r);
                      setIsRateMenuOpen(false);
                    }}
                  >
                    <Text
                      style={[styles.rateMenuText, playbackRate === r && styles.rateMenuTextActive]}
                    >
                      {label}
                    </Text>
                  </Pressable>
                );
              })}
            </Animated.View>
          )}
        </View>

        <View style={styles.phaseTabsOverlay}>
          <ServePhaseTimeline
            progress={progress}
            currentPhase={pendingSeek?.phase ?? currentPhase}
            phases={phases}
            onPressPhase={handlePressPhase}
          />
        </View>
      </View>
    </View>
  );
}
