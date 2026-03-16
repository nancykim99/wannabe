export type ApiResponse<T> = {
  status: string;
  message: string;
  data: T;
  code: number;
};

export type AnalysisStatus = 'QUEUED' | 'PROCESSING' | 'SUCCEEDED' | 'FAILED' | 'CANCELLED';

export type AnalysisPhaseDto = {
  name: string;
  start_ms: number;
  end_ms: number;
};

export type AnalysisTimelineDto = {
  phases: AnalysisPhaseDto[];
};

export type AnalysisResultJsonDto = {
  timeline?: AnalysisTimelineDto;
};

export type AnalysisDetailDataDto = {
  analysis_id: string;
  user_id: string;
  video_id: string;
  wannabe_id: string | null;
  status: AnalysisStatus;
  progress_pct: number | null;
  retry_count: number;
  error_message: string | null;
  result_json: AnalysisResultJsonDto | null;
  created_at: string;
  updated_at: string;
};

export type AnalysisDetailResponseDto = ApiResponse<AnalysisDetailDataDto>;

export type SubAnalysisResultJsonDto = {
  meta?: {
    generated_at?: string;
    schema_version?: string;
  };
  video?: {
    user_serve_video_s3_uri?: string;
  };
  pose_2d?: {
    type?: string;
    frames?: unknown[];
  };
  phase_scores?: Record<string, number>;
  phaseScores?: Record<string, number>;
  feedback?: string[];
  joint_angles?: Record<string, number>;
  jointAngles?: Record<string, number>;
  timeline?: AnalysisTimelineDto;
  [key: string]: unknown;
};

export type SubAnalysisDetailDataDto = {
  // 백엔드 응답 포맷이 혼용되는 기간을 고려해 둘 다 허용
  sub_analysis_id?: string;
  subAnalysisId?: string;
  total_analysis_id?: string;
  totalAnalysisId?: string;
  best_worst?: string;
  bestWorst?: string;
  status: AnalysisStatus;
  presigned_url?: string;
  presignedUrl?: string;
  result_json?: SubAnalysisResultJsonDto | null;
  resultJson?: SubAnalysisResultJsonDto | null;
  error_msg?: string | null;
  errorMsg?: string | null;
  created_at?: string;
  createdAt?: string;
  updated_at?: string;
  updatedAt?: string;
};

export type SubAnalysisDetailResponseDto = ApiResponse<SubAnalysisDetailDataDto>;
