import { useState, useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';

import VideoAreaSection from '@/components/analysis/VideoAreaSection';
import ThreeAvatarOverlay from '@/components/analysis/AvatarOverlay';
import OverlayHeader from '@/components/common/header/OverlayHeader';
import { fetchVideoDownloadUrl } from '@/services/api/video';

export default function AnalysisDetailPage() {
  const [isPlaying, setIsPlaying] = useState(true);

  // 라우트 파라미터의 id
  // 명세 기준으로 total_analysis.id를 의미
  const { id } = useLocalSearchParams<{ id: string }>();

  // presigned URL과 헤더 상태
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [requiredHeaders, setRequiredHeaders] = useState<Record<string, string>>({});

  // 페이지 로딩/에러 상태
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleTogglePlay = () => {
    setIsPlaying((prev) => !prev);
  };

  useEffect(() => {
    if (!id) {
      setIsLoading(false);
      setErrorMessage('analysis id가 없습니다.');
      return;
    }

    let isMounted = true;

    const loadVideoDownloadUrl = async () => {
      try {
        setIsLoading(true);
        setErrorMessage(null);

        const id = '2a1f9e0d-35cd-4219-8444-d452a850c97a';
        // 백엔드에서 presigned URL 발급
        const result = await fetchVideoDownloadUrl(id);

        console.log('analysis id:', id);
        console.log('presigned url result:', result);
        console.log('required headers:', result.requiredHeaders);

        if (!isMounted) return;

        setVideoUrl(result.presignedUrl);
        setRequiredHeaders(result.requiredHeaders);
      } catch (error) {
        if (!isMounted) return;

        setErrorMessage('영상 정보를 불러오지 못했습니다.');
        console.error('fetchVideoDownloadUrl error:', error);
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    };

    loadVideoDownloadUrl();

    return () => {
      isMounted = false;
    };
  }, [id]);

  return (
    <View style={styles.container}>
      {/* 오버레이 하단 레이어 */}
      <VideoAreaSection
        isPlaying={isPlaying}
        onTogglePlay={handleTogglePlay}
        videoUrl={videoUrl}
        requiredHeaders={requiredHeaders}
        isLoading={isLoading}
        errorMessage={errorMessage}
      />

      {/* 오버레이 중단 레이어 */}
      <ThreeAvatarOverlay />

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
