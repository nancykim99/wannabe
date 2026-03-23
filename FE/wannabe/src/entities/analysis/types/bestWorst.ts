import type { ApiResponse, AnalysisStatus } from './analysis';

export type SubAnalysisListItemDto = {
  sub_analysis_id: string;
  best_worst: string; // 'BEST1' | 'BEST2' | 'BEST3' | 'WORST1' | 'WORST2' | 'WORST3'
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
  rank: number; // 1 | 2 | 3
  status: AnalysisStatus;
  presignedUrl?: string;
  feedbackMessage?: string | null;
  worstPhase?: string | null;
  worstJoint?: string | null;
  thumbnailUrl?: string | null; // 백엔드 추가 예정 — null이면 폴백 UI 사용
};
