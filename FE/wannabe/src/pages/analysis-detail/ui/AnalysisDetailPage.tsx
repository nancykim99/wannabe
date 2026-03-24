import { useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';

import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import { useAnalysisDetailPage } from '../../../features/analysis-detail/hooks/useAnalysisDetail';
import { useFrameAngleDiffs } from '../../../features/analysis-detail/hooks/useFrameAngleDiffs';
// eslint-disable-next-line @typescript-eslint/no-unused-vars
import AnalysisAvatarOverlay from '@/widgets/analysis-avatar/ui/AnalysisAvatarOverlay';
import AnalysisVideoSection from '@/widgets/analysis-video/ui/AnalysisVideoSection';

export default function AnalysisDetailPage() {
  const { analysisId, itemId } = useLocalSearchParams<{ analysisId: string; itemId: string }>();
  const [isPlaying, setIsPlaying] = useState(true);
  const [, setCurrentVideoTime] = useState(0);
  const [, setCurrentTimelineTime] = useState(0);
  const handleTogglePlay = () => setIsPlaying((prev) => !prev);

  const {
    videoUrl,
    timeline,
    phases,
    motionFrames,
    referenceFrames,
    similarity,
    isLoading,
    errorMessage,
  } = useAnalysisDetailPage({ totalAnalysisId: analysisId, subAnalysisId: itemId });

  const angleDiffCache = useFrameAngleDiffs(motionFrames, referenceFrames);

  return (
    <View style={styles.container}>
      <AnalysisVideoSection
        isPlaying={isPlaying}
        onTogglePlay={handleTogglePlay}
        onVideoTimeUpdate={setCurrentVideoTime}
        onTimelineTimeUpdate={setCurrentTimelineTime}
        videoUrl={videoUrl}
        isLoading={isLoading}
        errorMessage={errorMessage}
        timeline={timeline}
        phases={timeline?.phases ?? phases}
        motionFrames={motionFrames}
        similarity={similarity}
        angleDiffCache={angleDiffCache}
      />

      {/* 실루엣 오버레이 임시 비활성화
      <AnalysisAvatarOverlay
        isPlaying={isPlaying}
        currentTime={currentTimelineTime || currentVideoTime}
        motionFrames={motionFrames}
      />
      */}

      <OverlayHeader title="분석 상세" />
      <View style={styles.phaseTabsOverlay} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    position: 'relative',
    backgroundColor: '#0F172A',
  },
  phaseTabsOverlay: {
    position: 'absolute',
    bottom: 40,
    left: 0,
    right: 0,
    zIndex: 30,
  },
});
