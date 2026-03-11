import React from 'react';
import { View, StyleSheet } from 'react-native';
import { Canvas, Circle } from '@shopify/react-native-skia';

export default function SkiaTest() {
  return (
    <View style={styles.container}>
      <Canvas style={styles.canvas}>
        <Circle cx={150} cy={150} r={100} color="red" />
      </Canvas>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  canvas: {
    width: 300,
    height: 300,
  },
});
