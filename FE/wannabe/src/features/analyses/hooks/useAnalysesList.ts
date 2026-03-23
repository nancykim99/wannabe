import { useEffect, useRef, useState, useCallback } from 'react';
import { useAuthStore } from '@/shared/store/authStore';
import { fetchAnalysesList } from '@/entities/analysis/api/analysisList';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';

const POLL_INTERVAL_MS = 3000;
const PAGE_SIZE = 6;

type UseAnalysesListResult = {
  items: AnalysisListItemDto[];
  totalElements: number;
  isLoading: boolean;
  isFetchingMore: boolean;
  error: Error | null;
  refetch: () => Promise<void>;
  fetchMore: () => Promise<void>;
  hasMore: boolean;
};

export function useAnalysesList(): UseAnalysesListResult {
  const userId = useAuthStore((s) => s.userId);
  const [items, setItems] = useState<AnalysisListItemDto[]>([]);
  const [totalElements, setTotalElements] = useState(0);
  const [page, setPage] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [isFetchingMore, setIsFetchingMore] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const hasMore = items.length < totalElements;

  const clearPolling = () => {
    if (intervalRef.current !== null) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  };

  const load = useCallback(
    async (pageNum = 0, append = false) => {
      if (!userId) {
        return null;
      }
      try {
        const result = await fetchAnalysesList({ userId, page: pageNum, size: PAGE_SIZE });

        if (append) {
          setItems((prev) => [...prev, ...result.items]);
        } else {
          setItems(result.items);
        }
        setTotalElements(result.totalElements);
        setError(null);

        return result.items;
      } catch (err) {
        setError(err instanceof Error ? err : new Error('목록을 불러오지 못했습니다.'));
        return null;
      }
    },
    [userId],
  );

  const refetch = useCallback(async () => {
    setPage(0);
    setIsLoading(true);
    await load(0, false);
    setIsLoading(false);
  }, [load]);

  const fetchMore = useCallback(async () => {
    if (isFetchingMore || !hasMore) return;
    const nextPage = page + 1;
    setIsFetchingMore(true);
    await load(nextPage, true);
    setPage(nextPage);
    setIsFetchingMore(false);
  }, [isFetchingMore, hasMore, page, load]);

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;

    const initialLoad = async () => {
      setIsLoading(true);
      const result = await load(0, false);
      if (cancelled) return;
      setIsLoading(false);

      if (
        result &&
        result.some((item) => item.status === 'PROCESSING' || item.status === 'QUEUED')
      ) {
        intervalRef.current = setInterval(async () => {
          const polled = await load(0, false);
          if (
            polled &&
            !polled.some((item) => item.status === 'PROCESSING' || item.status === 'QUEUED')
          ) {
            clearPolling();
          }
        }, POLL_INTERVAL_MS);
      }
    };

    void initialLoad();
    return () => {
      cancelled = true;
      clearPolling();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userId]);

  useEffect(() => {
    const needsPolling = items.some(
      (item) => item.status === 'PROCESSING' || item.status === 'QUEUED',
    );
    if (!needsPolling) {
      clearPolling();
    }
  }, [items]);

  return { items, totalElements, isLoading, isFetchingMore, error, refetch, fetchMore, hasMore };
}
