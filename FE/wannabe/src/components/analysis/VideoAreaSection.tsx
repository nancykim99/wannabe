import { useState, useRef, useEffect, useMemo } from 'react';
import { Pressable, Text, View } from 'react-native';
import { useEventListener } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';

import ServePhaseTimeline from '@/components/ServePhaseTimeline/ServePhaseTimeline';
import {
  PhaseKey,
  SERVE_PHASE_TIMESTAMPS,
  getCurrentServePhase,
  getServeTimelineProgress,
} from '@/constants/ServePhase';

import { styles } from './VideoAreaSection.styles';

type Props = {
  isPlaying: boolean;
  onTogglePlay: () => void;
};

export default function VideoAreaSection({ isPlaying, onTogglePlay }: Props) {
  const [showIndicator, setShowIndicator] = useState(true);

  // 현재 영상 재생 시간
  // → 단계 강조 및 타임라인 진행률 계산에 사용
  const [currentTime, setCurrentTime] = useState(0);

  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const videoSource =
    'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4';

  const player = useVideoPlayer(videoSource, (videoPlayer) => {
    videoPlayer.loop = true;

    // timeUpdate 이벤트가 발생하도록 interval 설정
    // → 현재 시간을 주기적으로 받아 타임라인 UI를 갱신하기 위해 필요
    videoPlayer.timeUpdateEventInterval = 0.1;
  });

  useEffect(() => {
    if (isPlaying) {
      player.play();
    } else {
      player.pause();
    }
  }, [isPlaying, player]);

  // 인디케이터 timeout 정리
  useEffect(() => {
    return () => {
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
    };
  }, []);

  // 현재 재생 시간 이벤트 구독
  // → expo-video의 player 값은 자동으로 React state가 되지 않아서 별도 구독 필요
  useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
    setCurrentTime(nextCurrentTime);
  });

  const handlePress = () => {
    onTogglePlay();
    setShowIndicator(true);

    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    timeoutRef.current = setTimeout(() => {
      setShowIndicator(false);
    }, 1500);
  };

  // 현재 영상 시간을 기준으로 현재 단계 계산
  const currentPhase = useMemo(() => getCurrentServePhase(currentTime), [currentTime]);

  // 현재 영상 시간을 기준으로 타임라인 진행률 계산
  const progress = useMemo(() => getServeTimelineProgress(currentTime), [currentTime]);

  // 단계 클릭 시 해당 타임스탬프로 영상 이동
  // → 단계 버튼을 영상 네비게이션처럼 사용
  const handlePressPhase = (phase: PhaseKey) => {
    const targetTime = SERVE_PHASE_TIMESTAMPS[phase];

    // expo-video는 currentTime 값을 직접 바꿔 seek 가능
    player.currentTime = targetTime;

    // 이벤트 반영 전에 UI가 바로 바뀌도록 로컬 state도 함께 갱신
    setCurrentTime(targetTime);
  };

  return (
    <View style={styles.container}>
      <View style={styles.videoCard}>
        <VideoView
          player={player}
          style={styles.video}
          nativeControls={false}
          contentFit="contain"
        />

        <Pressable style={styles.overlay} onPress={handlePress}>
          {showIndicator && (
            <View style={styles.centerIndicator}>
              <Text style={styles.indicatorText}>{isPlaying ? 'Ⅱ' : '▶'}</Text>
            </View>
          )}
        </Pressable>

        {/* 서브 단계 타임라인 오버레이 */}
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
