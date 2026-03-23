import type { ApiResponse, AnalysisStatus } from './analysis';

export type AnalysisListItemDto = {
  total_analysis_id: string;
  wannabe_id: string | null;
  wannabe_name: string | null;
  analysis_name: string | null;
  status: AnalysisStatus;
  progress_pct: number | null;
  created_at: string;
};

export type AnalysisListDataDto = {
  content: AnalysisListItemDto[];
  total_elements: number;
};

export type AnalysisListResponseDto = ApiResponse<AnalysisListDataDto>;
