import { create } from 'zustand'; // Zustand : 상태 관리 라이브러리

import {
  AnalysisRequestPayload,
  PlayerSelectionData,
  VideoUploadData,
  WannabeSelectionData,
} from '@/entities/analysis/types/analysisRequest';
import { toAnalysisName } from '@/shared/lib/dateUtils';

// ─────────────────────────────────────────────────────────────────────────────
// 3개 페이지(업로드 → 플레이어 선택 → 워너비 선택)를 거치며 데이터가 누적
//
// [업로드 페이지]         setVideo(data)   를 호출
// [플레이어 선택 페이지]  setPlayer(data)  를 호출
// [워너비 선택 페이지]    setWannabe(data) 를 호출하고, handleAnalyze()로 업로드 시작
// ─────────────────────────────────────────────────────────────────────────────

export type UploadStatus = 'idle' | 'uploading' | 'done' | 'error';

// 상태 타입 정의 (이 파일에서만 쓰이는 내부 타입)
type AnalysisRequestState = {
  video: VideoUploadData | null;
  player: PlayerSelectionData | null;
  wannabe: WannabeSelectionData | null;

  // ── 업로드 진행 상태 ───────────────────────
  // useVideoUpload 훅이 업로드 진행되면서 이 값을 업데이트
  // 워너비 선택 페이지에서 구독해서 진행률 UI에 사용
  uploadStatus: UploadStatus;
  uploadProgress: number; // 0~100
  // ──────────────────────────────────────────

  setVideo: (data: VideoUploadData) => void;
  setPlayer: (data: PlayerSelectionData) => void;
  setWannabe: (data: WannabeSelectionData) => void;
  setUploadStatus: (status: UploadStatus) => void;
  setUploadProgress: (progress: number) => void;

  /**
   * 3개 페이지 데이터가 모두 채워졌으면 AnalysisRequestPayload 를 반환
   * 하나라도 없으면 null 을 반환하므로, null 체크 후 API 를 호출
   */
  getPayload: () => AnalysisRequestPayload | null;

  /** 분석 완료 또는 흐름 초기화 시 호출 */
  reset: () => void;
};

export const useAnalysisRequestStore = create<AnalysisRequestState>((set, get) => ({
  video: null,
  player: null,
  wannabe: null,

  // 업로드 진행 상태 초기값
  uploadStatus: 'idle',
  uploadProgress: 0,

  // 상태 변경 함수
  setVideo: (data) => set({ video: data }),
  setPlayer: (data) => set({ player: data }),
  setWannabe: (data) => set({ wannabe: data }),
  setUploadStatus: (status) => set({ uploadStatus: status }),
  setUploadProgress: (progress) => set({ uploadProgress: progress }),

  // 데이터 취합 함수
  getPayload: () => {
    const { video, player, wannabe } = get();
    if (!video || !player || !wannabe) return null;
    const now = Date.now();
    return {
      file_name: video.fileName,
      analysis_name: toAnalysisName(now),
      recorded_at: new Date(now).toISOString(),
      wannabe_id: wannabe.wannabeId,
      part_count: video.partCount,
      player_info: player,
    };
  },

  // 초기화 함수 (업로드 상태도 함께 초기화)
  reset: () =>
    set({
      video: null,
      player: null,
      wannabe: null,
      uploadStatus: 'idle',
      uploadProgress: 0,
    }),
}));
