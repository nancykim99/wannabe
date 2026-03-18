import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';

import ServePhaseTimeline from '@/components/ServePhaseTimeline/ServePhaseTimeline';
import { PhaseKey } from '@/constants/ServePhase';
import type { AnalysisPhaseDto, AnalysisTimelineDto } from '@/types/analysis';
import {
  getCurrentServePhaseFromPhases,
  getTimelineDurationMs,
  mapTimelineTimeToVideoTimeSec,
  mapVideoTimeToTimelineTimeSec,
  getServeTimelineProgressFromPhases,
  getSeekTimeByPhase,
} from '@/utils/serveTimeline';

import { styles } from './VideoAreaSection.styles';

type Props = {
  isPlaying: boolean;
  onTogglePlay: () => void;
  videoUrl: string | null;
  isLoading?: boolean;
  errorMessage?: string | null;
  timeline?: AnalysisTimelineDto | null;
  phases: AnalysisPhaseDto[];
  onTimeUpdate?: (time: number) => void;
};

export default function VideoAreaSection({
  isPlaying,
  onTogglePlay,
  videoUrl,
  isLoading = false,
  errorMessage = null,
  timeline = null,
  phases,
  onTimeUpdate,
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

  useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
    setCurrentTime(nextCurrentTime);
    //정상적인 아닌 값일때 onTimeUpdate 콜백 수행
    if (Number.isFinite(nextCurrentTime)) {
      onTimeUpdate?.(nextCurrentTime);
    }
    const videoDurationSec =
      typeof player?.duration === 'number' &&
      Number.isFinite(player.duration) &&
      player.duration > 0
        ? player.duration
        : null;
    const syncedTimeForAvatar = mapVideoTimeToTimelineTimeSec(
      nextCurrentTime,
      videoDurationSec,
      timelineDurationMs,
    );

    // 정규화된 진짜 싱크 시간을 올려줍니다!
    onTimeUpdate?.(syncedTimeForAvatar);
  });

  // - timeline.total_duration_ms 우선 사용
  // - 없으면 phase 구간으로 duration 계산
  const timelineDurationMs = useMemo(() => {
    if (timeline?.total_duration_ms && timeline.total_duration_ms > 0) {
      return timeline.total_duration_ms;
    }

    return getTimelineDurationMs(phases);
  }, [timeline, phases]);

  // - 실제 영상 재생 시간을 timeline 시간으로 정규화
  const syncedTimelineTime = useMemo(() => {
    const videoDurationSec =
      typeof player?.duration === 'number' &&
      Number.isFinite(player.duration) &&
      player.duration > 0
        ? player.duration
        : null;

    return mapVideoTimeToTimelineTimeSec(currentTime, videoDurationSec, timelineDurationMs);
  }, [currentTime, player?.duration, timelineDurationMs]);

  const handlePress = () => {
    if (!player || !videoUrl) {
      return;
    }

    // 여기서는 부모 state만 토글한다.
    // 실제 player 제어는 effect에서만 처리한다.
    onTogglePlay();
    setShowIndicator(true);

    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    timeoutRef.current = setTimeout(() => {
      setShowIndicator(false);
    }, 1500);
  };

  const currentPhase = useMemo(() => {
    return getCurrentServePhaseFromPhases(syncedTimelineTime, phases);
  }, [syncedTimelineTime, phases]);

  const progress = useMemo(() => {
    // - progress bar도 synced timeline 시간 기준으로 계산
    return getServeTimelineProgressFromPhases(syncedTimelineTime, phases);
  }, [syncedTimelineTime, phases]);

  const handlePressPhase = (phase: PhaseKey) => {
    if (!player) {
      return;
    }

    const targetTimelineTime = getSeekTimeByPhase(phase, phases);
    const videoDurationSec = typeof player.duration === 'number' ? player.duration : null;
    // - timeline 구간 시작점을 실제 영상 seek 시간으로 역변환
    const targetVideoTime = mapTimelineTimeToVideoTimeSec(
      targetTimelineTime,
      videoDurationSec,
      timelineDurationMs,
    );

    player.currentTime = targetVideoTime;
    setCurrentTime(targetVideoTime);
    onTimeUpdate?.(targetVideoTime);
  };

  if (isLoading) {
    return (
      <View style={styles.container}>
        <View style={styles.videoCard}>
          <View style={[styles.video, { alignItems: 'center', justifyContent: 'center' }]}>
            <ActivityIndicator />
            <Text style={{ marginTop: 8, color: '#fff' }}>영상을 불러오는 중...</Text>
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
          // Android 기본 surfaceView는 AvatarOverlay 같은 상위 오버레이와 함께 쓰면
          // 영상 프레임이 갱신되지 않거나 보이지 않는 경우가 있어 textureView로 고정
          surfaceType="textureView"
        />

        <Pressable style={styles.overlay} onPress={handlePress}>
          {showIndicator && (
            <View style={styles.centerIndicator}>
              <Text style={styles.indicatorText}>{isPlaying ? 'Ⅱ' : '▶'}</Text>
            </View>
          )}
        </Pressable>

        <View style={styles.phaseTabsOverlay}>
          <ServePhaseTimeline
            progress={progress}
            currentPhase={currentPhase}
            phases={phases}
            onPressPhase={handlePressPhase}
          />
        </View>
      </View>
    </View>
  );
}
