import { useState, useRef, useEffect } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useEvent } from 'expo';
import { useVideoPlayer, VideoView } from 'expo-video';

type Props = {
  isPlaying: boolean;
  onTogglePlay: () => void;
};

export default function VideoAreaSection({ isPlaying, onTogglePlay }: Props) {
  const [showIndicator, setShowIndicator] = useState(true);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const videoSource =
    'https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4';

  const player = useVideoPlayer(videoSource, (player) => {
    player.loop = true;
  });

  const statusEvent = useEvent(player, 'statusChange', {
    status: player.status,
    error: undefined,
  });

  useEffect(() => {
    if (isPlaying) {
      player.play();
    } else {
      player.pause();
    }
  }, [isPlaying]);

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
      <View style={styles.videoCard}>
        <VideoView
          player={player}
          style={styles.video}
          nativeControls={false}
          contentFit="contain"
        />

        <Pressable style={styles.overlay} onPress={handlePress}>
          <View style={styles.debugBox}>
            <Text style={styles.debugText}>status: {statusEvent?.status || player.status}</Text>
            <Text style={styles.debugText}>
              error: {statusEvent?.error ? String(statusEvent.error.message) : 'none'}
            </Text>
          </View>

          {showIndicator && (
            <View style={styles.centerIndicator}>
              <Text style={styles.indicatorText}>{isPlaying ? 'Ⅱ' : '▶'}</Text>
            </View>
          )}
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  videoCard: {
    flex: 1,
    backgroundColor: '#1E293B',
    position: 'relative',
  },
  video: {
    width: '100%',
    height: '100%',
  },
  overlay: {
    ...StyleSheet.absoluteFillObject,
  },
  debugBox: {
    position: 'absolute',
    top: 40,
    left: 16,
    right: 16,
    backgroundColor: 'rgba(0,0,0,0.6)',
    padding: 8,
    zIndex: 30,
  },
  debugText: {
    color: '#fff',
    fontSize: 12,
  },
  centerIndicator: {
    position: 'absolute',
    top: '50%',
    left: '50%',
    transform: [{ translateX: -24 }, { translateY: -24 }],
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: 'rgba(0, 0, 0, 0.35)',
    justifyContent: 'center',
    alignItems: 'center',
    zIndex: 20,
  },
  indicatorText: {
    color: '#FFFFFF',
    fontSize: 20,
    fontWeight: '700',
  },
});
