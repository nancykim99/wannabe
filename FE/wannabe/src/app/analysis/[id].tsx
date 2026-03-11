import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import VideoAreaSection from '@/components/analysis/VideoAreaSection';
import ThreeAvatarOverlay from '@/components/analysis/ThreeAvatarOverlay';
import OverlayHeader from '@/components/common/header/OverlayHeader';
import SkiaTest from '@/components/SkiaTest';

export default function AnalysisDetailPage() {
  const [isPlaying, setIsPlaying] = useState(true);

  const handleTogglePlay = () => {
    setIsPlaying((prev) => !prev);
  };

  return (
    <View style={styles.container}>
      {/* 오버레이 하단 레이어 */}
      <VideoAreaSection isPlaying={isPlaying} onTogglePlay={handleTogglePlay} />

      {/* 오버레이 중단 레이어 */}
      <ThreeAvatarOverlay />

      {/* 2. Skia 테스트 컴포넌트 추가 */}
      <View style={StyleSheet.absoluteFill} pointerEvents="none">
        <SkiaTest />
      </View>

      {/* 오버레이 최상단 레이어 */}
      <OverlayHeader title="경기 분석" />

      <View style={styles.phaseTabsOverlay}></View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    // 전체 화면
    flex: 1,
    position: 'relative',
    backgroundColor: '#0F172A',
  },
  phaseTabsOverlay: {
    // 단계 탭 오버레이
    position: 'absolute',
    bottom: 40,
    left: 0,
    right: 0,
    zIndex: 30,
  },
});
