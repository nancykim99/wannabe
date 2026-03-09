import { StyleSheet, View, Text } from 'react-native';

export default function VideoAreaSection() {
  return (
    <View style={styles.container}>
      <View style={styles.videoCard}>
        <View style={styles.videoBackground}>
          <View style={styles.centerIndicator}>
            <Text style={styles.indicatorText}>▶</Text>
          </View>
        </View>
      </View>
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
