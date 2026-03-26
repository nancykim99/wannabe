import client from '@/shared/lib/client';
import type {
  ParsedSubAnalysis,
  SubAnalysisBestWorstCode,
  SubAnalysisListResponseDto,
} from '@/entities/analysis/types/bestWorst';

type FetchBestWorstListParams = {
  userId: string;
  totalAnalysisId: string;
};

function parseBestWorstCode(code: SubAnalysisBestWorstCode): ParsedSubAnalysis | null {
  const match = /^(BEST|WORST)([1-3])$/.exec(code);

  if (!match) {
    return null;
  }

  const [, type, rank] = match;

  return {
    subAnalysisId: '',
    type: type as ParsedSubAnalysis['type'],
    rank: Number(rank),
    status: 'QUEUED',
  };
}

export async function fetchBestWorstList({
  userId,
  totalAnalysisId,
}: FetchBestWorstListParams): Promise<{
  totalAnalysisId: string;
  wannabeName: string | null;
  status: SubAnalysisListResponseDto['data']['status'];
  items: ParsedSubAnalysis[];
}> {
  const response = await client.get<SubAnalysisListResponseDto>(
    `/api/v1/analyses/${totalAnalysisId}/sub-analyses`,
    {
      headers: {
        'X-User-Id': userId,
      },
    },
  );

  const data = response.data.data;
  const items = data.sub_analyses
    .map((item) => {
      const parsed = parseBestWorstCode(item.best_worst);

      if (!parsed) {
        return null;
      }

      return {
        ...parsed,
        subAnalysisId: item.sub_analysis_id,
        status: item.status,
      };
    })
    .filter((item): item is ParsedSubAnalysis => item !== null)
    .sort((left, right) => {
      if (left.type !== right.type) {
        return left.type === 'BEST' ? -1 : 1;
      }

      return left.rank - right.rank;
    });

  return {
    totalAnalysisId: data.total_analysis_id,
    wannabeName: data.wannabe_name,
    status: data.status,
    items,
  };
}
