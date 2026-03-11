// 공통 API 응답 타입
// 백엔드 응답이 { status, message, data, code } 구조이므로 재사용 가능하게 정의
export type ApiResponse<T> = {
  status: string;
  message: string;
  data: T;
  code: number;
};

// 다운로드 presigned URL 발급 API의 data 영역 DTO
// 서버 응답 필드명은 명세대로 snake_case를 유지
export type VideoDownloadUrlDataDto = {
  video_id: string;
  presigned_url: string;
  required_headers: Record<string, string>;
  expires_at: string;
};

// 전체 응답 DTO
export type VideoDownloadUrlResponseDto = ApiResponse<VideoDownloadUrlDataDto>;

// 프론트 내부에서 쓰기 좋은 형태
// 내부에서는 camelCase로 바꿔서 사용
export type VideoDownloadInfo = {
  videoId: string;
  presignedUrl: string;
  requiredHeaders: Record<string, string>;
  expiresAt: string;
};
