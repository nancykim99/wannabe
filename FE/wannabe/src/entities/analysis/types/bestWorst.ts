import type { ApiResponse, AnalysisStatus } from './analysis';

export type SubAnalysisBestWorstCode =
  | 'BEST1'
  | 'BEST2'
  | 'BEST3'
  | 'WORST1'
  | 'WORST2'
  | 'WORST3'
  | 'NORMAL';

export type SubAnalysisListItemDto = {
  sub_analysis_id: string;
  best_worst: SubAnalysisBestWorstCode;
  status: AnalysisStatus;
};

export type SubAnalysisListDataDto = {
  total_analysis_id: string;
  wannabe_name: string | null;
  status: AnalysisStatus;
  sub_analyses: SubAnalysisListItemDto[];
};

export type SubAnalysisListResponseDto = ApiResponse<SubAnalysisListDataDto>;

export type BestWorstType = 'BEST' | 'WORST';

export type ParsedSubAnalysis = {
  subAnalysisId: string;
  type: BestWorstType;
  rank: number;
  status: AnalysisStatus;
  presignedUrl?: string;
  feedbackMessage?: string | null;
  worstPhase?: string | null;
  worstJoint?: string | null;
  thumbnailUrl?: string | null;
};
