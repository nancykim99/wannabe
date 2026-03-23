import { useEffect, useRef, useState, useCallback } from 'react';
import { useAuthStore } from '@/shared/store/authStore';
// ⚠️ TODO: mock — API 구현 후 아래 주석 해제
// import { fetchAnalysesList } from '@/entities/analysis/api/analysisList';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';

const POLL_INTERVAL_MS = 3000;
const PAGE_SIZE = 20;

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
      if (!userId) return null;
      try {
        // ⚠️ TODO: mock — API 구현 후 아래 주석 해제하고 mock 제거
        // const result = await fetchAnalysesList({ userId, page: pageNum, size: PAGE_SIZE });

        const allMockItems: AnalysisListItemDto[] = [
          {
            total_analysis_id: '1',
            wannabe_id: 'aaaa-0001',
            wannabe_name: 'Carlos Alcaraz',
            analysis_name: '알카라스처럼 서브',
            status: 'SUCCEEDED',
            progress_pct: 100,
            created_at: '2026-03-18T10:00:00Z',
          },
          {
            total_analysis_id: '2',
            wannabe_id: 'aaaa-0001',
            wannabe_name: 'Rafael Nadal',
            analysis_name: '나달 포핸드 분석',
            status: 'PROCESSING',
            progress_pct: 45,
            created_at: '2026-03-17T10:00:00Z',
          },
          {
            total_analysis_id: '3',
            wannabe_id: 'aaaa-0003',
            wannabe_name: 'Novak Djokovic',
            analysis_name: '조코비치 백핸드',
            status: 'QUEUED',
            progress_pct: 0,
            created_at: '2026-03-16T10:00:00Z',
          },
          {
            total_analysis_id: '4',
            wannabe_id: 'aaaa-0004',
            wannabe_name: 'Andy Murray',
            analysis_name: '머레이 서브 분석',
            status: 'FAILED',
            progress_pct: null,
            created_at: '2026-03-15T10:00:00Z',
          },
          {
            total_analysis_id: '5',
            wannabe_id: 'aaaa-0005',
            wannabe_name: 'Daniil Medvedev',
            analysis_name: '메드베데프 서브',
            status: 'CANCELLED',
            progress_pct: null,
            created_at: '2026-03-14T10:00:00Z',
          },
          {
            total_analysis_id: '6',
            wannabe_id: 'aaaa-0001',
            wannabe_name: 'Carlos Alcaraz',
            analysis_name: '알카라스 2차 분석',
            status: 'SUCCEEDED',
            progress_pct: 100,
            created_at: '2026-03-13T10:00:00Z',
          },
          {
            total_analysis_id: '7',
            wannabe_id: 'aaaa-0002',
            wannabe_name: 'Rafael Nadal',
            analysis_name: '나달 서브 2차',
            status: 'SUCCEEDED',
            progress_pct: 100,
            created_at: '2026-03-12T10:00:00Z',
          },
        ];
        const start = pageNum * PAGE_SIZE;
        const pageItems = allMockItems.slice(start, start + PAGE_SIZE);
        const result = { items: pageItems, totalElements: allMockItems.length };

        if (append) {
          setItems((prev) => [...prev, ...result.items]);
        } else {
          setItems(result.items);
        }
        setTotalElements(result.totalElements);
        setError(null);

        const allItems = append ? [...items, ...result.items] : result.items;
        return allItems;
      } catch (err) {
        setError(err instanceof Error ? err : new Error('목록을 불러오지 못했습니다.'));
        return null;
      }
    },
    [userId, items],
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
