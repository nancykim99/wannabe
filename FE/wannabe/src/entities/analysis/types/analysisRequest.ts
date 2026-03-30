// ─── 업로드 페이지에서 채워야 할 데이터 ────────────────────────────────────────
export type VideoUploadData = {
  /** expo-image-picker / expo-document-picker 로 얻은 로컬 파일 URI */
  uri: string;
  fileName: string;
  /** 업로드할 파트 수 (클라이언트가 파일 크기 기반으로 계산, 최소 1) */
  partCount: number;
  fileSize?: number;
  mimeType?: string; // e.g. "video/mp4"
};

// ─── 플레이어 선택 페이지에서 채워야 할 데이터 ─────────────────────────────────
export type PlayerSelectionData = {
  playerId: string;
  playerLabel: string;
  /** 영상 프레임 내 플레이어 바운딩 박스 좌표 (원본 프레임 기준 픽셀) */
  bbox: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
  /** bbox가 속한 프레임의 타임스탬프 (ms) */
  frameTimeMs: number;
};

// ─── 워너비 선택 페이지에서 채워야 할 데이터 ───────────────────────────────────
export type WannabeSelectionData = {
  wannabeId: string;
  wannabeLabel: string;
};

// ─── 분석 API 호출 시 최종 페이로드 ────────────────────────────────────────────
export type AnalysisRequestPayload = {
  /** 업로드할 파일명 (예: serve.mp4) */
  file_name: string;
  /** 분석 이름 (예: "2026-03-25 분석") */
  analysis_name: string;
  /** 영상 촬영/생성 일시 (ISO 8601, 예: "2026-03-25T14:30:00.000Z") */
  recorded_at: string;
  /** 목표 선수 ID (uuid) */
  wannabe_id: string;
  /** 업로드할 파트 수 (클라이언트가 직접 지정, 최소 1) */
  part_count: number;
  /** FE ONNX 추론 결과 (서브 시작 시점 + 선택 플레이어 좌표) */
  player_info: PlayerSelectionData;
};
