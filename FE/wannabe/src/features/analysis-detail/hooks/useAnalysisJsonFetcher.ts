import { useQuery } from '@tanstack/react-query';
import type { AnalysisResultJsonDto } from '@/entities/analysis/types/analysis';

export function useAnalysisJsonFetcher(url?: string | null) {
  return useQuery<AnalysisResultJsonDto, Error>({
    queryKey: ['analysisJson', url],
    queryFn: async () => {
      if (!url) throw new Error('No URL provided');
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error('Network response was not ok while fetching analysis JSON');
      }
      return response.json();
    },
    enabled: !!url,
    staleTime: 1000 * 60 * 30, // 30 minutes cache
    gcTime: 1000 * 60 * 60, // 1 hour garbage collection
  });
}
