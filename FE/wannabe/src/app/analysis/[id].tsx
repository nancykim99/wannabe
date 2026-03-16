import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';

import VideoAreaSection from '@/components/analysis/VideoAreaSection';
import AvatarOverlay from '@/components/analysis/AvatarOverlay';
import OverlayHeader from '@/components/common/header/OverlayHeader';
import { fetchSubAnalysisDetail } from '@/services/api/analysis';
import type { AnalysisPhaseDto, AnalysisTimelineDto } from '@/types/analysis';

// 현재 백엔드 테스트에 사용하는 고정 식별자
const STATIC_USER_ID = 'eb3246ac-9747-4216-b5cb-103231611cca';
const STATIC_SUB_ANALYSIS_ID = 'dddddddd-0000-0000-0000-000000000001';

export default function AnalysisDetailPage() {
  const [isPlaying, setIsPlaying] = useState(true);
  const { id } = useLocalSearchParams<{ id: string }>();

  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<AnalysisTimelineDto | null>(null);
  const [phases, setPhases] = useState<AnalysisPhaseDto[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [currentTime, setCurrentTime] = useState(0);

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

    const loadAnalysisPageData = async () => {
      try {
        setIsLoading(true);
        setErrorMessage(null);

        console.log('loadAnalysisPageData request:', {
          userId: STATIC_USER_ID,
          subAnalysisId: STATIC_SUB_ANALYSIS_ID,
        });

        // 우선 sub-analysis만 호출해 영상 URL과 타임라인을 가져옴
        const subAnalysisResult = await fetchSubAnalysisDetail(STATIC_SUB_ANALYSIS_ID, {
          userId: STATIC_USER_ID,
        });

        if (!isMounted) {
          return;
        }

        setVideoUrl(subAnalysisResult.presignedUrl);
        // - resultJson 전체는 API 레이어에 두고
        // - 화면은 timeline/phases만 분리해서 사용
        setTimeline(subAnalysisResult.timeline);
        setPhases(subAnalysisResult.timeline?.phases ?? []);

        console.log('AnalysisDetailPage timeline:', subAnalysisResult.timeline);

        if (subAnalysisResult.errorMessage) {
          setErrorMessage(subAnalysisResult.errorMessage);
        }

        // 전체 analysis API는 잠시 비활성화
        // fetchAnalysisDetail(id)
        //   .then((analysisResult) => {
        //     if (!isMounted || analysisResult.phases.length === 0) {
        //       return;
        //     }
        //
        //     setPhases(analysisResult.phases);
        //   })
        //   .catch((error) => {
        //     console.error('fetchAnalysisDetail error:', error);
        //   });
      } catch (error) {
        if (!isMounted) {
          return;
        }

        setErrorMessage('분석 정보를 불러오지 못했습니다.');
        console.error('fetchSubAnalysisDetail failed:', error);
        console.error('loadAnalysisPageData error:', error);
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    };

    loadAnalysisPageData();

    return () => {
      isMounted = false;
    };
  }, [id]);

  return (
    <View style={styles.container}>
      <VideoAreaSection
        isPlaying={isPlaying}
        onTogglePlay={handleTogglePlay}
        onTimeUpdate={(time) => {
          setCurrentTime(time);
        }}
        videoUrl={videoUrl}
        isLoading={isLoading}
        errorMessage={errorMessage}
        timeline={timeline}
        phases={timeline?.phases ?? phases}
      />

      <AvatarOverlay isPlaying={isPlaying} currentTime={currentTime} />
      <OverlayHeader title="경기 분석" />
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
