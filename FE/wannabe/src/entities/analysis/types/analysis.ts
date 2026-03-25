export type ApiResponse<T> = {
  status: string;
  message: string;
  data: T;
  code: number;
};

export type AnalysisStatus =
  | 'QUEUED'
  | 'UPLOADING'
  | 'UPLOADED'
  | 'PROCESSING'
  | 'SUCCEEDED'
  | 'FAILED'
  | 'CANCELLED';

// - timeline phase key
export type AnalysisPhaseName = 'toss' | 'backswing' | 'finish' | string;

export type AnalysisPhaseDto = {
  name: AnalysisPhaseName;
  start_ms: number;
  end_ms: number;
  start_frame?: number;
  end_frame?: number;
};

export type AnalysisTimelineDto = {
  fps?: number;
  total_frames?: number;
  total_duration_ms?: number;
  start_frame?: number;
  end_frame?: number;
  frame_times_ms?: number[];
  phases: AnalysisPhaseDto[];
};

export type AnalysisVideoDto = {
  user_serve_video_s3_uri?: string;
};

export type AnalysisSimilarityByPhaseDto = Record<string, Record<string, number>>;

export type AnalysisSimilarityDto = {
  total_score?: number;
  worst_phase?: string;
  worst_joint?: string;
  feedback_message?: string;
  joint_errors_by_phase?: AnalysisSimilarityByPhaseDto;
};

export type Pose2dLandmarkDto = {
  x: number;
  y: number;
  z: number;
};

export type Pose2dCoordinateSystemDto = {
  x?: string;
  y?: string;
  z?: string;
};

export type Pose2dFrameDto = {
  frame_index: number;
  time_sec: number;
  time_ms: number;
  phase?: string;
  landmarks: Pose2dLandmarkDto[];
};

export type Pose2dDto = {
  type?: string;
  landmark_count?: number;
  coordinate_system?: Pose2dCoordinateSystemDto;
  frames?: Pose2dFrameDto[];
};

export type AnalysisMetaDto = {
  generated_at?: string;
  schema_version?: string;
};

export type AnalysisResultJsonDto = {
  video?: AnalysisVideoDto;
  similarity?: AnalysisSimilarityDto;
  timeline?: AnalysisTimelineDto;
  pose_2d_reference?: Pose2dDto;
  pose_2d_user?: Pose2dDto;
  meta?: AnalysisMetaDto;
  [key: string]: unknown;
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

export type SubAnalysisResultJsonDto = AnalysisResultJsonDto;

export type SubAnalysisDetailDataDto = {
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

export interface Landmark {
  x: number;
  y: number;
  z: number;
}

// JSON 데이터 구조에 맞게 타입 정의
// TS 에러 픽스: [id].tsx에서도 이 타입을 쓸 수 있도록 export 키워드를 추가했습니다.
export interface MotionFrame {
  time_sec: number;
  landmarks: Landmark[];
  [key: string]: unknown; // 기타 알 수 없는 속성 허용
}
