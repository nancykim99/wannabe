import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';

import PlaybackIndicator from '@/features/video-play-pause/ui/PlaybackIndicator';
import ServePhaseTimeline from '@/features/serve-phase-seek/ui/ServePhaseTimeline';
import { useServePhaseSeek } from '@/features/serve-phase-seek/model/useServePhaseSeek';
import type { AnalysisPhaseDto, AnalysisTimelineDto } from '@/entities/analysis/model/analysis';
import {
  getCurrentServePhaseFromPhases,
  getServeTimelineProgressFromPhases,
  getTimelineDurationMs,
  getTimelineStartMs,
  mapVideoTimeToTimelineTimeSec,
} from '@/entities/analysis/lib/timeline';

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
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const player = useVideoPlayer(
    videoUrl
      ? {
          // presigned URL을 expo-video source 형태로 전달한다.
          uri: videoUrl,
        }
      : null,
    (videoPlayer) => {
      videoPlayer.loop = true;
      videoPlayer.timeUpdateEventInterval = 0.1;
    },
  );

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

  const handlePress = () => {
    if (!player || !videoUrl) {
      return;
    }

    // 실제 player 제어는 useEffect에서 처리하고 여기서는 재생 상태만 토글한다.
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
            <Text style={{ marginTop: 8, color: '#fff' }}>영상을 불러오는 중..</Text>
          </View>
        </View>
      </View>
    );
  }

  if (errorMessage || !videoUrl || !player) {
    return (
      <View style={styles.container}>
        <View style={styles.videoCard}>
          <View style={[styles.video, { alignItems: 'center', justifyContent: 'center' }]}>
            <Text style={{ color: '#fff' }}>{errorMessage ?? '영상 URL이 없습니다.'}</Text>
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
          contentFit="contain"
          // Android 기본 surfaceView는 상단 오버레이와 함께 쓸 때 갱신 이슈가 있어 textureView로 고정한다.
          surfaceType="textureView"
        />

        <Pressable style={styles.overlay} onPress={handlePress}>
          {showIndicator && (
            <View style={styles.centerIndicator}>
              <PlaybackIndicator isPlaying={isPlaying} />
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
