import { useState } from 'react';
import { SafeAreaView, StyleSheet } from 'react-native';
import VideoAreaSection from '@/components/analysis/VideoAreaSection';

export default function AnalysisDetailPage() {
  // 재생 상태
  const [isPlaying, setIsPlaying] = useState(false);

  // 재생 버튼 클릭
  const handleTogglePlay = () => {
    setIsPlaying((prev) => !prev);
  };

  return (
    <SafeAreaView style={styles.container}>
      {/* 동영상 영역 컴포넌트에 값 전달 */}
      <VideoAreaSection isPlaying={isPlaying} onTogglePlay={handleTogglePlay} />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0F172A',
  },
});
