import client from '@/shared/lib/client';
import type { PlayerSelectionData } from '@/entities/analysis/types/analysisRequest';

// ─────────────────────────────────────────
// 타입 정의
// ─────────────────────────────────────────
export interface PartPresignedUrl {
  part_number: number;
  upload_url: string;
}

export interface StartUploadResult {
  analysis_id: string;
  s3_key: string;
  upload_id: string;
  parts: PartPresignedUrl[];
  bucket: string;
}

export interface PartResult {
  part_number: number;
  e_tag: string;
}

// ─────────────────────────────────────────
// 1단계: Multipart 업로드 시작
// POST /videos/multipart/start
// → upload_id, s3_key, 파트별 presigned PUT URL 목록 반환
// ─────────────────────────────────────────
export async function startMultipartUpload(
  fileName: string,
  wannabeId: string,
  partCount: number,
  playerInfo: PlayerSelectionData,
  analysisName: string,
  recordedAt: string,
): Promise<StartUploadResult> {
  console.log('[upload] POST /api/v1/videos/multipart/start', {
    fileName,
    wannabeId,
    partCount,
    playerInfo,
    analysisName,
    recordedAt,
  });
  const { data } = await client.post('/api/v1/videos/multipart/start', {
    file_name: fileName,
    analysis_name: analysisName,
    recorded_at: recordedAt,
    wannabe_id: wannabeId,
    part_count: partCount,
    player_info: playerInfo,
  });
  return data.data; // ApiResponse<VideoUploadResponse>.data
}

// ─────────────────────────────────────────
// 3단계: Multipart 업로드 완료
// POST /videos/multipart/complete
// → MinIO에 파트 합치기 요청
// 200 OK 받은 후에만 notifyUploadComplete 호출할 것
// (useVideoUpload.ts에서 await으로 순서 보장)
// ─────────────────────────────────────────
export async function completeMultipartUpload(
  uploadId: string,
  objectKey: string,
  bucket: string,
  parts: PartResult[],
): Promise<void> {
  console.log('[upload] POST /api/v1/videos/multipart/complete', {
    uploadId,
    objectKey,
    bucket,
    partCount: parts.length,
  });
  await client.post('/api/v1/videos/multipart/complete', {
    upload_id: uploadId,
    object_key: objectKey,
    bucket,
    parts,
  });
}

// ─────────────────────────────────────────
// 4단계: BE에 업로드 완료 통보
// POST /videos/upload-complete
// → BE가 AI 분석 시작, status: PROCESSING으로 전이
// completeMultipartUpload 200 OK 이후에만 호출됨
// ─────────────────────────────────────────
export async function notifyUploadComplete(s3Key: string): Promise<void> {
  await client.post('/api/v1/videos/upload-complete', {
    s3_key: s3Key,
    upload_type: 'TOTAL',
  });
}

// ─────────────────────────────────────────
// 에러/취소 시: Multipart 업로드 중단
// POST /videos/multipart/abort
// → MinIO 임시 파트 정리 + DB status CANCELLED
// ─────────────────────────────────────────
export async function abortMultipartUpload(
  uploadId: string,
  objectKey: string,
  bucket: string,
): Promise<void> {
  await client.post('/api/v1/videos/multipart/abort', {
    upload_id: uploadId,
    object_key: objectKey,
    bucket,
  });
}
