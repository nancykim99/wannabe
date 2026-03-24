import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';
import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';

import {
  getCurrentServePhaseFromPhases,
  getServeTimelineProgressFromPhases,
  getTimelineDurationMs,
  getTimelineStartMs,
  mapVideoTimeToTimelineTimeSec,
} from '@/entities/analysis/lib/timeline';
import type { AnalysisPhaseDto, AnalysisTimelineDto } from '@/entities/analysis/types/analysis';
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
}: Props) {
  const [showIndicator, setShowIndicator] = useState(true);
  const [currentTime, setCurrentTime] = useState(0);
  const [playbackError, setPlaybackError] = useState<string | null>(null);
  const [isSourceLoaded, setIsSourceLoaded] = useState(false);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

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
    };
  }, []);

  const timelineDurationMs = useMemo(() => {
    if (timeline?.total_duration_ms && timeline.total_duration_ms > 0) {
      return timeline.total_duration_ms;
    }

    return getTimelineDurationMs(phases);
  }, [timeline, phases]);

  const timelineStartMs = useMemo(() => getTimelineStartMs(phases), [phases]);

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

  useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
    setCurrentTime(nextCurrentTime);
    handleTimeUpdate(nextCurrentTime);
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

        {!isSourceLoaded && (
          <View
            style={[
              styles.video,
              {
                position: 'absolute',
                alignItems: 'center',
                justifyContent: 'center',
              },
            ]}
          >
            <ActivityIndicator />
            <Text style={{ marginTop: 8, color: '#fff' }}>영상 로딩 중...</Text>
          </View>
        )}

        <Pressable style={styles.overlay} onPress={handlePress}>
          {showIndicator && (
            <View style={styles.centerIndicator}>
              <PlayPauseButton isPlaying={isPlaying} />
            </View>
          )}
        </Pressable>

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
