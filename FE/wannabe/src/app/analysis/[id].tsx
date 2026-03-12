import { useState, useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';
import VideoAreaSection from '@/components/analysis/VideoAreaSection';
import AvatarOverlay from '@/components/analysis/AvatarOverlay';
import OverlayHeader from '@/components/common/header/OverlayHeader';
import { fetchVideoDownloadUrl } from '@/services/api/video';
import { fetchAnalysisDetail } from '@/services/api/analysis';
import type { AnalysisPhaseDto } from '@/types/analysis';

export default function AnalysisDetailPage() {
  const [isPlaying, setIsPlaying] = useState(true);

  // 라우트 파라미터의 id
  // 명세 기준으로 total_analysis.id를 의미
  const { id } = useLocalSearchParams<{ id: string }>();

  // presigned URL과 헤더 상태
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [requiredHeaders, setRequiredHeaders] = useState<Record<string, string>>({});

  // 분석 단계 상태
  const [phases, setPhases] = useState<AnalysisPhaseDto[]>([]);

  // 페이지 로딩/에러 상태
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // 비디오 재생 시간 상태 -> skia 오버레이와 비디오 재생시간 동기화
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

        // 현재는 테스트용 static id 사용
        // 이후 const analysisId = id 로 교체 필요
        const analysisId = '2a1f9e0d-35cd-4219-8444-d452a850c97a';

        // 영상 URL API와 분석 상세 API를 동시에 호출
        //백엔드 연동 전 테스트를 위해 주석처리1
        // const [videoResult, analysisResult] = await Promise.all([
        //   fetchVideoDownloadUrl(analysisId),
        //   fetchAnalysisDetail(analysisId),
        // ]);

        // console.log('analysis id:', analysisId);
        // console.log('presigned url result:', videoResult);
        // console.log('analysis phases:', analysisResult.phases);

        if (!isMounted) return;

        // setVideoUrl(videoResult.presignedUrl);
        // setRequiredHeaders(videoResult.requiredHeaders);

        // // 단계 타임라인용 phases 저장
        // setPhases(analysisResult.phases);

        // 백엔드 연동 전 더미 데이터 삽
        setVideoUrl(require('../../../assets/video/yellow.mp4') as any); // 로컬 비디오로 강제 지정
        setRequiredHeaders({});
        setPhases([]); // 페이즈(단계)는 빈 배열로 임시 우회
      } catch (error) {
        if (!isMounted) return;

        setErrorMessage('분석 정보를 불러오지 못했습니다.');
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
      {/* 오버레이 하단 레이어 */}
      <VideoAreaSection
        isPlaying={isPlaying}
        onTogglePlay={handleTogglePlay}
        // 비디오 시간 상태를 비디오 영역 컴포넌트에서 실시간으로 받아와서
        // skia 오버레이와 비디오 재생시간 동기화
        onTimeUpdate={(time) => { setCurrentTime(time); }}
        videoUrl={videoUrl}
        requiredHeaders={requiredHeaders}
        isLoading={isLoading}
        errorMessage={errorMessage}
        phases={phases}
      />

      {/* Skia 실루엣 오버레이(시간 동기화) */}
      <AvatarOverlay isPlaying={isPlaying} currentTime={currentTime} />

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
