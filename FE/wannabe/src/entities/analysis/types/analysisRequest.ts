// ─── 업로드 페이지에서 채워야 할 데이터 ────────────────────────────────────────
export type VideoUploadData = {
  /** expo-image-picker / expo-document-picker 로 얻은 로컬 파일 URI */
  uri: string;
  fileName: string;
  /** 업로드할 파트 수 (클라이언트가 파일 크기 기반으로 계산, 최소 1) */
  partCount: number;
  fileSize?: number;
  mimeType?: string; // e.g. "video/mp4"
  /** 영상 촬영/생성 일시 (ms 타임스탬프, expo-file-system FileInfo.modificationTime * 1000) */
  creationTime?: number;
};

// ─── 플레이어 선택 페이지에서 채워야 할 데이터 ─────────────────────────────────
export type PlayerSelectionData = {
  // TODO: AI 붙인 후 데이터 수정 예정
  // *********** 아래는 임시 데이터 ***********
  playerId: string;
  playerLabel: string;
  /** 영상 프레임 내 플레이어 바운딩 박스 좌표 (API 스펙에 맞게 수정 가능) */
  bbox?: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
  /** YOLO 스코어링으로 선택된 프레임의 시간 (ms) */
  frameTimeMs?: number;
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
  /** 목표 선수 ID (uuid) */
  wannabe_id: string;
  /** 업로드할 파트 수 (클라이언트가 직접 지정, 최소 1) */
  part_count: number;
  /** FE ONNX 추론 결과 (서브 시작 시점 + 선택 플레이어 좌표) */
  player_info: PlayerSelectionData;
};
