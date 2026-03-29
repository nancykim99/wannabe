import { useEffect, useRef, useState, useCallback } from 'react';
import { useAuthStore } from '@/shared/store/authStore';
import { fetchAnalysesList } from '@/entities/analysis/api/analysisList';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';
import type { AnalysisStatus } from '@/entities/analysis/types/analysis';

const BASE_INTERVAL_MS = 15000;
const MAX_INTERVAL_MS = 120000;
export const PAGE_SIZE = 6;
const FETCH_SIZE = 8;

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

export function useAnalysesList({
  enabled = true,
}: { enabled?: boolean } = {}): UseAnalysesListResult {
  const userId = useAuthStore((s) => s.userId);
  const [items, setItems] = useState<AnalysisListItemDto[]>([]);
  const [totalElements, setTotalElements] = useState(0);
  const [page, setPage] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [isFetchingMore, setIsFetchingMore] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pollingActiveRef = useRef(false);
  const pollingIdsRef = useRef<Set<string>>(new Set());
  const pageRef = useRef(page);
  const [recentlyFailed, setRecentlyFailed] = useState<AnalysisListItemDto[]>([]);
  const clearRecentlyFailed = useCallback(() => setRecentlyFailed([]), []);

  const hasMore = items.length < totalElements;

  const clearPolling = useCallback(() => {
    if (timeoutRef.current !== null) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }
    pollingActiveRef.current = false;
    console.log('[Poll] 폴링 중단');
  }, []);

  const load = useCallback(
    async (pageNum = 0, append = false) => {
      if (!userId) return null;
      try {
        const result = await fetchAnalysesList({ userId, page: pageNum, size: FETCH_SIZE });

        console.log(
          '[AnalysesList] 목록 status:',
          result.items.map((i) => ({
            id: i.total_analysis_id,
            status: i.status,
            progress_pct: i.progress_pct,
          })),
        );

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
          size: (loadedPage + 1) * FETCH_SIZE,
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
    if (pollingActiveRef.current) return;
    pollingActiveRef.current = true;
    console.log('[Poll] 폴링 시작');

    const tick = async (interval: number) => {
      timeoutRef.current = setTimeout(async () => {
        timeoutRef.current = null;
        if (!pollingActiveRef.current) return;

        console.log(`[Poll] tick (${interval / 1000}s)`);
        const polled = await pollLoad(pageRef.current);
        if (!polled || !pollingActiveRef.current) return;

        const newlyFailed = polled.filter(
          (item) => item.status === 'FAILED' && pollingIdsRef.current.has(item.total_analysis_id),
        );
        pollingIdsRef.current = new Set(
          polled.filter(needsPolling).map((i) => i.total_analysis_id),
        );
        if (newlyFailed.length > 0) {
          setRecentlyFailed((prev) => [...prev, ...newlyFailed]);
        }

        if (polled.some(needsPolling)) {
          const nextInterval = Math.min(interval * 2, MAX_INTERVAL_MS);
          tick(nextInterval);
        } else {
          pollingActiveRef.current = false;
          console.log('[Poll] 폴링 완료');
        }
      }, interval);
    };

    tick(BASE_INTERVAL_MS);
  }, [pollLoad]);

  // 최신 items 기준으로 polling 시작/중단을 동기화
  const syncPolling = useCallback(
    (latestItems: AnalysisListItemDto[]) => {
      if (latestItems.some(needsPolling)) {
        pollingIdsRef.current = new Set(
          latestItems.filter(needsPolling).map((i) => i.total_analysis_id),
        );
        startPolling();
      } else {
        clearPolling();
      }
    },
    [startPolling, clearPolling],
  );

  const refetch = useCallback(async () => {
    setPage(0);
    setIsLoading(true);
    const result = await load(0, false);
    setIsLoading(false);
    if (result) syncPolling(result);
  }, [load, syncPolling]);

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
    if (!userId || !enabled) {
      clearPolling();
      return;
    }

    let cancelled = false;

    const initialLoad = async () => {
      setIsLoading(true);
      const result = await load(0, false);
      if (cancelled) return;
      setIsLoading(false);
      if (result) syncPolling(result);
    };

    void initialLoad();
    return () => {
      cancelled = true;
      clearPolling();
    };
  }, [userId, enabled, load, syncPolling, clearPolling]);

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
