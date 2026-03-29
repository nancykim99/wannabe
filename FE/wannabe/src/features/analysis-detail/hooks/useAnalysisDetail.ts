import { useEffect, useState } from 'react';
import { fetchSubAnalysisDetail } from '@/entities/analysis/api/analysis';
import type {
  AnalysisPhaseDto,
  AnalysisSimilarityDto,
  AnalysisTimelineDto,
  MotionFrame,
} from '@/entities/analysis/types/analysis';
import { useAuthStore } from '@/shared/store/authStore';

type Params = {
  totalAnalysisId?: string;
  subAnalysisId?: string;
};

// export const STATIC_USER_ID = 'aaaaaaaa-0000-0000-0000-000000000001';
// export const STATIC_TOTAL_ANALYSIS_ID = 'cccccccc-0000-0000-0000-000000000555';
// export const STATIC_SUB_ANALYSIS_ID = 'dddddddd-0000-0000-0000-000000000444';
export function useAnalysisDetailPage({ totalAnalysisId, subAnalysisId }: Params) {
  const userId = useAuthStore((s) => s.userId);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [timeline, setTimeline] = useState<AnalysisTimelineDto | null>(null);
  const [phases, setPhases] = useState<AnalysisPhaseDto[]>([]);
  const [motionFrames, setMotionFrames] = useState<MotionFrame[]>([]);
  const [referenceFrames, setReferenceFrames] = useState<MotionFrame[]>([]);
  const [similarity, setSimilarity] = useState<AnalysisSimilarityDto | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    console.log('[useAnalysisDetail] useEffect triggered with:', {
      totalAnalysisId,
      subAnalysisId,
    });
    if (!totalAnalysisId || !subAnalysisId) {
      console.log('[useAnalysisDetail] Missing analysis IDs, aborting fetch.');
      setIsLoading(false);
      setErrorMessage('analysis id가 없습니다.');
      return;
    }

    let isMounted = true;

    const loadAnalysisPageData = async () => {
      try {
        console.log('[useAnalysisDetail] Starting fetchSubAnalysisDetail API call...', {
          totalAnalysisId,
          subAnalysisId,
        });
        setIsLoading(true);
        setErrorMessage(null);

        const subAnalysisResult = await fetchSubAnalysisDetail(
          totalAnalysisId,
          subAnalysisId,
          userId ? { userId } : undefined,
        );

        if (!isMounted) return;

        setVideoUrl(subAnalysisResult.presignedUrl);

        const rawMotionFrames = subAnalysisResult.resultJson?.pose_2d_user?.frames ?? [];
        const rawReferenceFrames = subAnalysisResult.resultJson?.pose_2d_reference?.frames ?? [];
        const rawPhases = subAnalysisResult.timeline?.phases ?? [];

        // [최종 해결] 프론트엔드에서의 인위적인 시간 조작(Zero-shift, 오프셋 등)을 전면 제거합니다.
        // 백엔드에서 전달되는 JSON 타임스탬프(time_sec, start_ms)는 이미 트리밍된 비디오 플레이어의 재생 시간과 1:1로 일치합니다!
        // 첫 프레임의 시간을 오프셋으로 빼거나 더할 경우 패딩 시간만큼 싱크가 어긋나는 부작용이 발견되어 원본대로 유지합니다.
        setMotionFrames(rawMotionFrames);
        setReferenceFrames(rawReferenceFrames);
        setPhases(rawPhases);

        if (subAnalysisResult.timeline) {
          setTimeline({
            ...subAnalysisResult.timeline,
            phases: rawPhases,
          });
        } else {
          setTimeline(null);
        }

        setSimilarity(subAnalysisResult.resultJson?.similarity ?? null);

        if (subAnalysisResult.errorMessage) {
          console.error(
            '[useAnalysisDetail] API returned an error message:',
            subAnalysisResult.errorMessage,
          );
          setErrorMessage(subAnalysisResult.errorMessage);
        }
      } catch (error) {
        console.error('[useAnalysisDetail] Exception caught during fetch:', error);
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
  }, [subAnalysisId, totalAnalysisId, userId]);

  return {
    videoUrl,
    timeline,
    phases,
    motionFrames,
    referenceFrames,
    similarity,
    isLoading,
    errorMessage,
  };
}
