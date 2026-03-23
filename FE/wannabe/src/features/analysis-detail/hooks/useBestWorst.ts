import { useState, useEffect, useCallback } from 'react';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import { STATIC_SUB_ANALYSIS_ID } from '@/features/analysis-detail/hooks/useAnalysisDetail';

// TODO: API 연결 후 제거
function buildMockItems(wannabeName: string): ParsedSubAnalysis[] {
  return [
    {
      subAnalysisId: STATIC_SUB_ANALYSIS_ID,
      type: 'BEST',
      rank: 1,
      status: 'SUCCEEDED',
      presignedUrl: undefined,
      feedbackMessage: `거의 ${wannabeName}과 비슷해요`,
      worstPhase: null,
      worstJoint: null,
      thumbnailUrl: null,
    },
    {
      subAnalysisId: `${STATIC_SUB_ANALYSIS_ID}-b2`,
      type: 'BEST',
      rank: 2,
      status: 'SUCCEEDED',
      presignedUrl: undefined,
      feedbackMessage: `${wannabeName}의 동작에 가까워요`,
      worstPhase: null,
      worstJoint: null,
      thumbnailUrl: null,
    },
    {
      subAnalysisId: `${STATIC_SUB_ANALYSIS_ID}-b3`,
      type: 'BEST',
      rank: 3,
      status: 'SUCCEEDED',
      presignedUrl: undefined,
      feedbackMessage: `${wannabeName}처럼 잘 하고 있어요`,
      worstPhase: null,
      worstJoint: null,
      thumbnailUrl: null,
    },
    {
      subAnalysisId: `${STATIC_SUB_ANALYSIS_ID}-w1`,
      type: 'WORST',
      rank: 1,
      status: 'SUCCEEDED',
      presignedUrl: undefined,
      feedbackMessage: `${wannabeName}에 비해 이 부분은 좀 아쉬워요`,
      worstPhase: 'trophy',
      worstJoint: 'elbow',
      thumbnailUrl: null,
    },
    {
      subAnalysisId: `${STATIC_SUB_ANALYSIS_ID}-w2`,
      type: 'WORST',
      rank: 2,
      status: 'SUCCEEDED',
      presignedUrl: undefined,
      feedbackMessage: `${wannabeName}처럼 되려면 조금 더 다듬어야 해요`,
      worstPhase: 'swing',
      worstJoint: 'knee',
      thumbnailUrl: null,
    },
    {
      subAnalysisId: `${STATIC_SUB_ANALYSIS_ID}-w3`,
      type: 'WORST',
      rank: 3,
      status: 'SUCCEEDED',
      presignedUrl: undefined,
      feedbackMessage: `${wannabeName}의 동작과 차이가 있어요`,
      worstPhase: 'follow_through',
      worstJoint: 'shoulder',
      thumbnailUrl: null,
    },
  ];
}

export function useBestWorst(analysisId: string, wannabeName: string) {
  const [bestItems, setBestItems] = useState<ParsedSubAnalysis[]>([]);
  const [worstItems, setWorstItems] = useState<ParsedSubAnalysis[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const loadData = useCallback(() => {
    setIsLoading(true);
    setError(null);
    try {
      // TODO: API 연결 시 실제 fetch로 교체
      // GET /api/v1/analyses/${analysisId}/sub-analyses
      const items = buildMockItems(wannabeName);
      setBestItems(items.filter((i) => i.type === 'BEST'));
      setWorstItems(items.filter((i) => i.type === 'WORST'));
    } catch (e) {
      setError(e instanceof Error ? e : new Error('데이터를 불러오지 못했습니다.'));
    } finally {
      setIsLoading(false);
    }
  }, [wannabeName]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return {
    bestItems,
    worstItems,
    wannabeName,
    isLoading,
    error,
    refetch: loadData,
  };
}
