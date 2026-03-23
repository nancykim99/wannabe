import { useEffect, useState } from 'react';
import { fetchSubAnalysisDetail } from '@/entities/analysis/api/analysis';
import type { AnalysisPhaseDto, AnalysisTimelineDto } from '@/entities/analysis/types/analysis';
import type { MotionFrame } from '@/entities/analysis/types/analysis';
import { useAuthStore } from '@/shared/store/authStore';

type Params = {
  totalAnalysisId?: string;
  subAnalysisId?: string;
};

export const STATIC_TOTAL_ANALYSIS_ID = 'cccccccc-0000-0000-0000-000000000555';
export const STATIC_SUB_ANALYSIS_ID = 'dddddddd-0000-0000-0000-000000000444';

export function useAnalysisDetailPage({ totalAnalysisId, subAnalysisId }: Params) {
  const userId = useAuthStore((s) => s.userId);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<AnalysisTimelineDto | null>(null);
  const [phases, setPhases] = useState<AnalysisPhaseDto[]>([]);
  const [motionFrames, setMotionFrames] = useState<MotionFrame[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!totalAnalysisId || !subAnalysisId) {
      setIsLoading(false);
      setErrorMessage('analysis id가 없습니다.');
      return;
    }

    let isMounted = true;

    const loadAnalysisPageData = async () => {
      try {
        setIsLoading(true);
        setErrorMessage(null);

        const subAnalysisResult = await fetchSubAnalysisDetail(
          STATIC_TOTAL_ANALYSIS_ID,
          STATIC_SUB_ANALYSIS_ID,
          userId ? { userId } : undefined,
        );

        if (!isMounted) return;

        setVideoUrl(subAnalysisResult.presignedUrl);
        setTimeline(subAnalysisResult.timeline);
        setPhases(subAnalysisResult.timeline?.phases ?? []);
        setMotionFrames(subAnalysisResult.resultJson?.pose_2d?.frames ?? []);

        if (subAnalysisResult.errorMessage) {
          setErrorMessage(subAnalysisResult.errorMessage);
        }
      } catch {
        if (!isMounted) return;
        setErrorMessage('분석 상세 데이터를 불러오지 못했습니다.');
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    };

    void loadAnalysisPageData();

    return () => {
      isMounted = false;
    };
  }, [totalAnalysisId, subAnalysisId]);

  return {
    videoUrl,
    timeline,
    phases,
    motionFrames,
    isLoading,
    errorMessage,
  };
}
