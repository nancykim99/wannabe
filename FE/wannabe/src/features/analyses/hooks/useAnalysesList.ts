import { useEffect, useRef, useState, useCallback } from 'react';
import { useAuthStore } from '@/shared/store/authStore';
import { fetchAnalysesList } from '@/entities/analysis/api/analysisList';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';
import type { AnalysisStatus } from '@/entities/analysis/types/analysis';

const POLL_INTERVAL_MS = 3000;
export const PAGE_SIZE = 6;

const POLLING_STATUSES = new Set<AnalysisStatus>(['QUEUED', 'UPLOADING', 'UPLOADED', 'PROCESSING']);
const needsPolling = (item: AnalysisListItemDto) => POLLING_STATUSES.has(item.status);

type UseAnalysesListResult = {
  items: AnalysisListItemDto[];
  totalElements: number;
  isLoading: boolean;
  isFetchingMore: boolean;
  error: Error | null;
  refetch: () => Promise<void>;
  fetchMore: () => Promise<void>;
  hasMore: boolean;
  recentlyFailed: AnalysisListItemDto[];
  clearRecentlyFailed: () => void;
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
  const pollingIdsRef = useRef<Set<string>>(new Set());
  const pageRef = useRef(page);
  const [recentlyFailed, setRecentlyFailed] = useState<AnalysisListItemDto[]>([]);
  const clearRecentlyFailed = useCallback(() => setRecentlyFailed([]), []);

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

  // polling 전용: 현재 로드된 페이지 수만큼 한 번에 다시 가져와서 덮어씀
  const pollLoad = useCallback(
    async (loadedPage: number) => {
      if (!userId) return null;
      try {
        const result = await fetchAnalysesList({
          userId,
          page: 0,
          size: (loadedPage + 1) * PAGE_SIZE,
        });
        setItems(result.items);
        setTotalElements(result.totalElements);
        setError(null);
        return result.items;
      } catch {
        return null;
      }
    },
    [userId],
  );

  const startPolling = useCallback(() => {
    if (intervalRef.current !== null) {
      return;
    }

    intervalRef.current = setInterval(async () => {
      const polled = await pollLoad(pageRef.current);
      if (polled) {
        const newlyFailed = polled.filter(
          (item) => item.status === 'FAILED' && pollingIdsRef.current.has(item.total_analysis_id),
        );
        pollingIdsRef.current = new Set(
          polled.filter(needsPolling).map((i) => i.total_analysis_id),
        );
        if (newlyFailed.length > 0) {
          setRecentlyFailed((prev) => [...prev, ...newlyFailed]);
        }
        if (!polled.some(needsPolling)) {
          clearPolling();
        }
      }
    }, POLL_INTERVAL_MS);
  }, [pollLoad]);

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
    pageRef.current = nextPage;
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

      if (result && result.some(needsPolling)) {
        pollingIdsRef.current = new Set(
          result.filter(needsPolling).map((i) => i.total_analysis_id),
        );
        startPolling();
      }
    };

    void initialLoad();
    return () => {
      cancelled = true;
      clearPolling();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [startPolling, userId]);

  useEffect(() => {
    const pendingItems = items.filter(needsPolling);
    if (pendingItems.length === 0) {
      clearPolling();
      pollingIdsRef.current = new Set();
      return;
    }

    pollingIdsRef.current = new Set(pendingItems.map((item) => item.total_analysis_id));
    startPolling();
  }, [items, startPolling]);

  return {
    items,
    totalElements,
    isLoading,
    isFetchingMore,
    error,
    refetch,
    fetchMore,
    hasMore,
    recentlyFailed,
    clearRecentlyFailed,
  };
}
