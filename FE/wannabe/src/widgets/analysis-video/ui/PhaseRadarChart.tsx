import { StyleSheet, View, Text } from 'react-native';
import { Canvas, Line, Path, Skia, vec } from '@shopify/react-native-skia';
import Animated, { FadeIn, FadeOut } from 'react-native-reanimated';
import type { AnalysisSimilarityDto } from '@/entities/analysis/types/analysis';

type Props = {
  similarity?: AnalysisSimilarityDto | null;
  currentPhase: string | null;
};

const CHART_SIZE = 120;
const RADIUS = 40;
const CENTER = CHART_SIZE / 2;

export default function PhaseRadarChart({ similarity, currentPhase }: Props) {
  if (!currentPhase || !similarity?.joint_errors_by_phase) return null;

  const phaseErrors = similarity.joint_errors_by_phase[currentPhase];
  if (!phaseErrors) return null;

  const keys = Object.keys(phaseErrors)
    .filter((k) => typeof phaseErrors[k] === 'number')
    .slice(0, 5);
  if (keys.length < 3) return null;

  const points = keys.map((key, i) => {
    const error = phaseErrors[key] as number;
    // Scale error: cap at 40 (max radius)
    const val = Math.min((error / 40) * RADIUS, RADIUS);

    const angle = (Math.PI * 2 * i) / keys.length - Math.PI / 2;
    return vec(CENTER + Math.cos(angle) * val, CENTER + Math.sin(angle) * val);
  });

  const path = Skia.Path.Make();
  if (points.length > 0) {
    path.moveTo(points[0].x, points[0].y);
    for (let i = 1; i < points.length; i++) {
      path.lineTo(points[i].x, points[i].y);
    }
    path.close();
  }

  return (
    <Animated.View
      entering={FadeIn.duration(300)}
      exiting={FadeOut.duration(300)}
      style={styles.container}
    >
      <Text style={styles.title}>{currentPhase.toUpperCase()} Errors</Text>
      <View style={styles.chartBox}>
        <Canvas style={{ width: CHART_SIZE, height: CHART_SIZE }}>
          {/* Base Radar Net */}
          {keys.map((_, i) => {
            const angle = (Math.PI * 2 * i) / keys.length - Math.PI / 2;
            return (
              <Line
                key={i}
                p1={vec(CENTER, CENTER)}
                p2={vec(CENTER + Math.cos(angle) * RADIUS, CENTER + Math.sin(angle) * RADIUS)}
                color="rgba(255, 255, 255, 0.2)"
                strokeWidth={1}
              />
            );
          })}
          {/* Data Polygon */}
          <Path path={path} color="rgba(239, 68, 68, 0.6)" />
        </Canvas>
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    bottom: 120, // Above seek bar
    right: 20,
    backgroundColor: 'rgba(15, 23, 42, 0.8)',
    padding: 12,
    borderRadius: 12,
    alignItems: 'center',
    zIndex: 20,
  },
  title: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
    marginBottom: 4,
    textTransform: 'uppercase',
  },
  chartBox: {
    width: CHART_SIZE,
    height: CHART_SIZE,
  },
});
