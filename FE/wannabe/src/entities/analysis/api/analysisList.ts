import client from '@/shared/lib/client';
import type {
  AnalysisListItemDto,
  AnalysisListResponseDto,
} from '@/entities/analysis/types/analysisList';

type FetchAnalysesListParams = {
  userId: string;
  page?: number;
  size?: number;
  status?: string;
};

export async function fetchAnalysesList({
  userId,
  page = 0,
  size = 20,
  status,
}: FetchAnalysesListParams): Promise<{ items: AnalysisListItemDto[]; totalElements: number }> {
  const params: Record<string, string | number> = { page, size };
  if (status) {
    params.status = status;
  }

  const response = await client.get<AnalysisListResponseDto>('/api/v1/analyses', {
    headers: { 'X-User-Id': userId },
    params,
  });

  const data = response.data.data;
  return {
    items: data.content,
    totalElements: data.total_elements,
  };
}
