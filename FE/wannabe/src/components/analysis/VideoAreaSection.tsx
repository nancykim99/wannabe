import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';

import ServePhaseTimeline from '@/components/ServePhaseTimeline/ServePhaseTimeline';
import { PhaseKey } from '@/constants/ServePhase';
import type { AnalysisPhaseDto, AnalysisTimelineDto } from '@/types/analysis';
import {
  getCurrentServePhaseFromPhases,
  getSeekTimeByPhase,
  getServeTimelineProgressFromPhases,
  getTimelineDurationMs,
  getTimelineStartMs,
  mapTimelineTimeToVideoTimeSec,
  mapVideoTimeToTimelineTimeSec,
} from '@/utils/serveTimeline';

import { styles } from './VideoAreaSection.styles';

function PlaybackIndicator({ isPlaying }: { isPlaying: boolean }) {
  if (isPlaying) {
    return (
      <View style={styles.pauseIcon}>
        <View style={styles.pauseBar} />
        <View style={styles.pauseBar} />
      </View>
    );
  }

  return <View style={styles.playIcon} />;
}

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
  const [pendingSeek, setPendingSeek] = useState<{
    phase: PhaseKey;
    targetVideoTime: number;
    requestedAt: number;
  } | null>(null);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingSeekRef = useRef<typeof pendingSeek>(null);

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
    pendingSeekRef.current = pendingSeek;
  }, [pendingSeek]);

  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
    const activePendingSeek = pendingSeekRef.current;

    if (activePendingSeek) {
      // seek 직후에는 예전 위치 기준 timeUpdate가 늦게 도착할 수 있다.
      // 목표 지점 근처 이벤트가 오기 전까지는 중간 값으로 상태를 덮어쓰지 않는다.
      const isNearSeekTarget =
        Math.abs(nextCurrentTime - activePendingSeek.targetVideoTime) <= 0.15;
      const isSeekStalled = Date.now() - activePendingSeek.requestedAt > 1200;

      if (!isNearSeekTarget && !isSeekStalled) {
        return;
      }

      // stalled가 났더라도 예전 위치 이벤트는 currentTime에 반영하지 않음
      if (!isNearSeekTarget) {
        setPendingSeek(null);
        setCurrentTime(activePendingSeek.targetVideoTime);
        onTimeUpdate?.(activePendingSeek.targetVideoTime);
        return;
      }

      // 일정 시간 안에 정확한 위치 이벤트가 오지 않더라도, UI가 무한정 잠기지 않게 해제한다.
      setPendingSeek(null);
    }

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

  // 가능하면 서버가 준 total_duration_ms를 우선 사용하고,
  // 없으면 phase 구간 길이로 전체 timeline 길이를 계산한다.
  const timelineDurationMs = useMemo(() => {
    if (timeline?.total_duration_ms && timeline.total_duration_ms > 0) {
      return timeline.total_duration_ms;
    }

    return getTimelineDurationMs(phases);
  }, [timeline, phases]);

  const timelineStartMs = useMemo(() => getTimelineStartMs(phases), [phases]);

  // player.currentTime은 영상 0초 기준이다.
  // phase 데이터(start_ms, end_ms)는 timeline 기준이므로 같은 축으로 변환해서 비교한다.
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

  const currentPhase = useMemo(() => {
    return getCurrentServePhaseFromPhases(syncedTimelineTime, phases);
  }, [syncedTimelineTime, phases]);

  const progress = useMemo(() => {
    // progress bar도 현재 phase 판정과 같은 timeline 기준값으로 계산한다.
    return getServeTimelineProgressFromPhases(syncedTimelineTime, phases);
  }, [syncedTimelineTime, phases]);

  const handlePressPhase = (phase: PhaseKey) => {
    if (!player) {
      return;
    }

    const targetTimelineTime = getSeekTimeByPhase(phase, phases);
    const videoDurationSec = typeof player.duration === 'number' ? player.duration : null;

    // phase 시작 시각은 timeline 기준값이므로 player.currentTime 기준값으로 다시 변환한다.
    const targetVideoTime = mapTimelineTimeToVideoTimeSec(
      targetTimelineTime,
      videoDurationSec,
      timelineDurationMs,
      timelineStartMs,
    );

    // 버튼 강조는 즉시 바꾸고, 실제 seek 반영은 timeUpdate가 안정화될 때까지 잠깐 고정한다.
    const nextPendingSeek = {
      phase,
      targetVideoTime,
      requestedAt: Date.now(),
    };

    pendingSeekRef.current = nextPendingSeek;
    setPendingSeek(nextPendingSeek);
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
