import { useState, useEffect, useCallback } from 'react';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import {
  STATIC_TOTAL_ANALYSIS_ID,
  STATIC_SUB_ANALYSIS_ID,
} from '@/features/analysis-detail/hooks/useAnalysisDetail';

// TODO: API 연결 후 제거
const MOCK_BEST_WORST: ParsedSubAnalysis[] = [
  {
    subAnalysisId: STATIC_SUB_ANALYSIS_ID,
    type: 'BEST',
    rank: 1,
    status: 'SUCCEEDED',
    presignedUrl: undefined,
    feedbackMessage: '팔꿈치 각도가 이상적이에요!',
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
    feedbackMessage: '스윙 궤적이 안정적이에요.',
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
    feedbackMessage: '임팩트 타이밍이 좋아요.',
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
    feedbackMessage: '팔꿈치 각도를 더 높게 유지하세요.',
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
    feedbackMessage: '무릎 굽힘이 부족해요.',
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
    feedbackMessage: '팔로스루가 짧아요.',
    worstPhase: 'follow_through',
    worstJoint: 'shoulder',
    thumbnailUrl: null,
  },
];

// eslint-disable-next-line @typescript-eslint/no-unused-vars
export function useBestWorst(analysisId: string) {
  const [bestItems, setBestItems] = useState<ParsedSubAnalysis[]>([]);
  const [worstItems, setWorstItems] = useState<ParsedSubAnalysis[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error] = useState<Error | null>(null);

  const loadData = useCallback(() => {
    setIsLoading(true);
    // TODO: API 연결 시 실제 fetch로 교체
    // GET /api/v1/analyses/${analysisId}/sub-analyses
    setBestItems(MOCK_BEST_WORST.filter((i) => i.type === 'BEST'));
    setWorstItems(MOCK_BEST_WORST.filter((i) => i.type === 'WORST'));
    setIsLoading(false);
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return {
    bestItems,
    worstItems,
    wannabeName: 'Carlos Alcaraz',
    isLoading,
    error,
    refetch: loadData,
  };
}

export { STATIC_TOTAL_ANALYSIS_ID };
