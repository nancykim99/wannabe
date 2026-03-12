import { useState, useRef, useEffect, useMemo } from 'react';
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

  // 부모 페이지가 백엔드에서 받아온 presigned URL
  videoUrl: string | null;

  // 백엔드에서 받아온 requiredHeaders
  requiredHeaders?: Record<string, string>;

  // 부모 페이지의 로딩/에러 상태를 그대로 받아서 표시
  isLoading?: boolean;
  errorMessage?: string | null;

  // 백엔드에서 받아온 timeline phases
  phases: AnalysisPhaseDto[];

  // 최상위 페이지([id].tsx)로 현재 비디오 시간을 실시간으로 전달하는 콜백
  onTimeUpdate?: (time: number) => void;
};

export default function VideoAreaSection({
  isPlaying,
  onTogglePlay,
  videoUrl,
  requiredHeaders = {},
  isLoading = false,
  errorMessage = null,
  phases,
  onTimeUpdate,
}: Props) {
  const [showIndicator, setShowIndicator] = useState(true);

  // 현재 영상 재생 시간
  // → 단계 강조 및 타임라인 진행률 계산에 사용
  const [currentTime, setCurrentTime] = useState(0);

  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // presigned URL이 준비됐을 때만 player 생성
  // expo-video는 source가 바뀌면 해당 source 기준으로 player를 다룸
  // 백엔드 연동 이슈로 주석처리
  // const player = useVideoPlayer(
  //   videoUrl
  //     ? {
  //       uri: videoUrl,
  //       headers: requiredHeaders,
  //     }
  //     : null,
  //   (videoPlayer) => {
  //     videoPlayer.loop = true;

  //     // timeUpdate 이벤트가 발생하도록 interval 설정
  //     // → 현재 시간을 주기적으로 받아 타임라인 UI를 갱신하기 위해 필요
  //     videoPlayer.timeUpdateEventInterval = 0.1;
  //   },
  // );

  // 로컬로 반영
  // 변경할 코드 (로컬 require 호환 추가):
  const player = useVideoPlayer(
    videoUrl
      ? (typeof videoUrl === 'string'
        ? { uri: videoUrl, headers: requiredHeaders }
        : videoUrl) // require(...) 로 넘긴 객체는 그대로 통과
      : null,
    (videoPlayer) => {
      videoPlayer.loop = true;
      videoPlayer.timeUpdateEventInterval = 0.1;
    }
  );
  useEffect(() => {
    // player가 아직 없으면 제어 안함
    if (!player) return;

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
  // 수정좀 할게요. 기존에 내부 타임라인 UI용 갱신을 id.tsx로 시간을 내보내기
  useEventListener(player, 'timeUpdate', ({ currentTime: nextCurrentTime }) => {
    setCurrentTime(nextCurrentTime);
    if (onTimeUpdate) {
      onTimeUpdate(nextCurrentTime); //부모요소로 시간 내보내기
    }
  });

  const handlePress = () => {
    // URL 또는 player가 준비되지 않았으면 제어 안함
    if (!player || !videoUrl) return;

    onTogglePlay();
    setShowIndicator(true);

    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    timeoutRef.current = setTimeout(() => {
      setShowIndicator(false);
    }, 1500);
  };

  // 현재 영상 시간을 기준으로 현재 단계 계산
  const currentPhase = useMemo(() => {
    return getCurrentServePhaseFromPhases(currentTime, phases);
  }, [currentTime, phases]);

  // 현재 영상 시간을 기준으로 타임라인 진행률 계산
  const progress = useMemo(() => {
    return getServeTimelineProgressFromPhases(currentTime, phases);
  }, [currentTime, phases]);

  // 단계 클릭 시 해당 타임스탬프로 영상 이동
  // → 단계 버튼을 영상 네비게이션처럼 사용
  const handlePressPhase = (phase: PhaseKey) => {
    if (!player) return;

    const targetTime = getSeekTimeByPhase(phase, phases);

    // expo-video는 currentTime 값을 직접 바꿔 seek 가능
    player.currentTime = targetTime;

    // 이벤트 반영 전에 UI가 바로 바뀌도록 로컬 state도 함께 갱신
    setCurrentTime(targetTime);
    //사용자가 타임라인 바꾸었을 때도 부모에게 시간 전달
    if (onTimeUpdate) {
      onTimeUpdate(targetTime);
    }
  };

  // 로딩 상태
  if (isLoading) {
    return (
      <View style={styles.container}>
        <View style={styles.videoCard}>
          <View style={[styles.video, { alignItems: 'center', justifyContent: 'center' }]}>
            <ActivityIndicator />
            <Text style={{ marginTop: 8, color: '#fff' }}>영상 불러오는 중...</Text>
          </View>
        </View>
      </View>
    );
  }

  // 에러 또는 URL 없음 상태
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
