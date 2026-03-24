import { View, StyleSheet } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import type { ViewStyle } from 'react-native';
import { styles } from './GlassCard.styles';

type Props = {
  style?: ViewStyle;
  hasBackground?: boolean;
  children: React.ReactNode;
};

export function GlassCard({ style, hasBackground = true, children }: Props) {
  return (
    <View style={[styles.wrapper, style]} renderToHardwareTextureAndroid>
      {hasBackground && (
        <LinearGradient
          colors={['rgba(255,255,255,0.32)', 'rgba(255,255,255,0.08)']}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          style={StyleSheet.absoluteFill}
        />
      )}
      <View style={styles.topEdge} />
      <View style={styles.highlight} />
      <View style={styles.content}>{children}</View>
    </View>
  );
}
