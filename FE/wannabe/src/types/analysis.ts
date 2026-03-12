// 분석 상세 조회 API의 timeline phase 1개 타입
export type AnalysisPhaseDto = {
  name: string;
  start_ms: number;
  end_ms: number;
};

// result_json.timeline 타입
export type AnalysisTimelineDto = {
  phases: AnalysisPhaseDto[];
};

// result_json 타입
export type AnalysisResultJsonDto = {
  timeline?: AnalysisTimelineDto;
};

// 분석 상세 조회 API의 data 영역 타입
export type AnalysisDetailDataDto = {
  analysis_id: string;
  user_id: string;
  video_id: string;
  wannabe_id: string | null;
  status: 'QUEUED' | 'PROCESSING' | 'SUCCEEDED' | 'FAILED' | 'CANCELLED';
  progress_pct: number | null;
  retry_count: number;
  error_message: string | null;
  result_json: AnalysisResultJsonDto | null;
  created_at: string;
  updated_at: string;
};

// 분석 상세 조회 API 전체 응답 타입
export type AnalysisDetailResponseDto = {
  status: string;
  message: string;
  data: AnalysisDetailDataDto;
  code: number;
};
