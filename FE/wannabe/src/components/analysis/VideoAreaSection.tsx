import { useState, useRef, useEffect } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

type Props = {
  isPlaying: boolean;
  onTogglePlay: () => void;
};

export default function VideoAreaSection({ isPlaying, onTogglePlay }: Props) {
  const [showIndicator, setShowIndicator] = useState(false);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  const handlePress = () => {
    onTogglePlay();
    setShowIndicator(true);

    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    timeoutRef.current = setTimeout(() => {
      setShowIndicator(false);
    }, 1500);
  };

  return (
    <View style={styles.container}>
      <Pressable style={styles.videoCard} onPress={handlePress}>
        <View style={styles.videoBackground}>
          {showIndicator && (
            <View style={styles.centerIndicator}>
              <Text style={styles.indicatorText}>{isPlaying ? 'Ⅱ' : '▶'}</Text>
            </View>
          )}
        </View>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  videoCard: {
    flex: 1,
    backgroundColor: '#1E293B',
  },
  videoBackground: {
    flex: 1,
    backgroundColor: '#5F7EA8',
    position: 'relative',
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
