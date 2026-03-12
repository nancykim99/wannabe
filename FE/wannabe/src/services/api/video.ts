import client from '@/services/api/client';
import type { VideoDownloadInfo, VideoDownloadUrlResponseDto } from '@/types/video';

// total_analysis.id를 받아서 presigned URL을 발급받는 함수
export async function fetchVideoDownloadUrl(videoId: string): Promise<VideoDownloadInfo> {
  const response = await client.get<VideoDownloadUrlResponseDto>(
    `/api/v1/videos/${videoId}/download`,
  );

  const data = response.data.data;

  // 서버 DTO를 프론트 내부 형식으로 변환
  return {
    videoId: data.video_id,
    presignedUrl: data.presigned_url,
    requiredHeaders: data.required_headers,
    expiresAt: data.expires_at,
  };
}
