import { useCallback, useEffect, useReducer, useState } from 'react';
import { fetchBestWorstList } from '@/entities/analysis/api/bestWorst';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import { useAuthStore } from '@/shared/store/authStore';

type AsyncState = { isLoading: boolean; error: Error | null };

export function useBestWorst(analysisId: string, wannabeName: string) {
  const userId = useAuthStore((s) => s.userId);
  const [bestItems, setBestItems] = useState<ParsedSubAnalysis[]>([]);
  const [worstItems, setWorstItems] = useState<ParsedSubAnalysis[]>([]);
  const [resolvedWannabeName, setResolvedWannabeName] = useState(wannabeName);
  const [{ isLoading, error }, setAsyncState] = useReducer(
    (_: AsyncState, next: AsyncState) => next,
    { isLoading: true, error: null },
  );

  const loadData = useCallback(async () => {
    if (!analysisId || !userId) {
      setBestItems([]);
      setWorstItems([]);
      setResolvedWannabeName(wannabeName);
      setAsyncState({
        isLoading: false,
        error: !analysisId ? new Error('analysisId is required') : new Error('userId is required'),
      });
      return;
    }

    setAsyncState({ isLoading: true, error: null });

    try {
      const result = await fetchBestWorstList({ userId, totalAnalysisId: analysisId });

      const best: ParsedSubAnalysis[] = [];
      const worst: ParsedSubAnalysis[] = [];
      for (const item of result.items) {
        if (item.type === 'BEST') best.push(item);
        else if (item.type === 'WORST') worst.push(item);
      }
      setBestItems(best);
      setWorstItems(worst);
      setResolvedWannabeName(result.wannabeName ?? wannabeName);
    } catch (e) {
      setAsyncState({
        isLoading: false,
        error: e instanceof Error ? e : new Error('서브 분석 목록을 불러오지 못했습니다.'),
      });
      return;
    }

    setAsyncState({ isLoading: false, error: null });
  }, [analysisId, userId, wannabeName]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return {
    bestItems,
    worstItems,
    wannabeName: resolvedWannabeName,
    isLoading,
    error,
    refetch: loadData,
  };
}
