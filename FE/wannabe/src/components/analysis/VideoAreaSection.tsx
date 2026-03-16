import { useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';

import ServePhaseTimeline from '@/components/ServePhaseTimeline/ServePhaseTimeline';
import { PhaseKey } from '@/constants/ServePhase';
import type { AnalysisPhaseDto } from '@/types/analysis';
import {
  getCurrentServePhaseFromPhases,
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
  phases: AnalysisPhaseDto[];
  onTimeUpdate?: (time: number) => void;
};

export default function VideoAreaSection({
  isPlaying,
  onTogglePlay,
  videoUrl,
  isLoading = false,
  errorMessage = null,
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
    onTimeUpdate?.(nextCurrentTime);
  });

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
    return getCurrentServePhaseFromPhases(currentTime, phases);
  }, [currentTime, phases]);

  const progress = useMemo(() => {
    return getServeTimelineProgressFromPhases(currentTime, phases);
  }, [currentTime, phases]);

  const handlePressPhase = (phase: PhaseKey) => {
    if (!player) {
      return;
    }

    const targetTime = getSeekTimeByPhase(phase, phases);
    player.currentTime = targetTime;
    setCurrentTime(targetTime);
    onTimeUpdate?.(targetTime);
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
            onPressPhase={handlePressPhase}
          />
        </View>
      </View>
    </View>
  );
}
