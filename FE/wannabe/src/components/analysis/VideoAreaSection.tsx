import { useState, useRef, useEffect } from 'react';
import { Pressable, Text, View } from 'react-native';
import { useVideoPlayer, VideoView } from 'expo-video';
import { styles } from './VideoAreaSection.styles';

import OverlayHeader from '@/components/common/header/OverlayHeader';
import ServePhaseTimeline, { PhaseKey } from '@/components/ServePhaseTimeline/ServePhaseTimeline';

type Props = {
  isPlaying: boolean;
  onTogglePlay: () => void;
};

export default function VideoAreaSection({ isPlaying, onTogglePlay }: Props) {
  const [showIndicator, setShowIndicator] = useState(true);
  const [currentPhase, setCurrentPhase] = useState<PhaseKey>('toss');
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const videoSource =
    'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4';

  const player = useVideoPlayer(videoSource, (player) => {
    player.loop = true;
  });

  useEffect(() => {
    if (isPlaying) {
      player.play();
    } else {
      player.pause();
    }
  }, [isPlaying, player]);

  useEffect(() => {
    return () => {
      if (timeoutRef.current) clearTimeout(timeoutRef.current);
    };
  }, []);

  const handlePress = () => {
    onTogglePlay();
    setShowIndicator(true);

    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    timeoutRef.current = setTimeout(() => {
      setShowIndicator(false);
    }, 1500);
  };

  return (
    <View style={styles.container}>
      <OverlayHeader title="경기 분석" />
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
        <View style={styles.phaseTabsOverlay}>
          <ServePhaseTimeline currentPhase={currentPhase} onPressPhase={setCurrentPhase} />
        </View>
      </View>
    </View>
  );
}
