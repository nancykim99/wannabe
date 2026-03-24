import Upload from 'react-native-background-upload';
import * as FileSystem from 'expo-file-system/legacy';
import type { PartPresignedUrl, PartResult } from '@/entities/video/api/uploadService';

// ─────────────────────────────────────────
// 파트 크기 상수
// MinIO 제약: 마지막 파트 제외 최소 5MB
// 넉넉하게 10MB로 설정
// ─────────────────────────────────────────
const CHUNK_SIZE = 10 * 1024 * 1024; // 10MB

// ─────────────────────────────────────────
// 파일 크기 기반 파트 수 동적 계산
// ex) 45MB 파일 → 5개 파트 (10MB × 4 + 5MB)
// ─────────────────────────────────────────
export function calculatePartCount(fileSizeBytes: number): number {
  const count = Math.ceil(fileSizeBytes / CHUNK_SIZE);
  return Math.min(count, 10000); // MinIO 최대 파트 수 제한
}

// ─────────────────────────────────────────
// 파일을 특정 파트 범위로 잘라 임시 파일로 저장
// expo-file-system의 position + length 옵션으로 바이트 단위 슬라이싱
// ─────────────────────────────────────────
async function sliceFileToChunk(
  fileUri: string,
  partNumber: number, // 1-based
  totalSize: number,
): Promise<string> {
  const start = (partNumber - 1) * CHUNK_SIZE;
  const length = Math.min(CHUNK_SIZE, totalSize - start);

  // 해당 범위만 base64로 읽기 (전체 파일을 메모리에 올리지 않음)
  const base64Chunk = await FileSystem.readAsStringAsync(fileUri, {
    encoding: FileSystem.EncodingType.Base64,
    position: start,
    length,
  });

  // 임시 파일로 저장 (업로드 후 삭제됨)
  const chunkUri = `${FileSystem.cacheDirectory}chunk_part${partNumber}.tmp`;
  await FileSystem.writeAsStringAsync(chunkUri, base64Chunk, {
    encoding: FileSystem.EncodingType.Base64,
  });

  return chunkUri;
}

// ─────────────────────────────────────────
// 단일 파트를 presigned URL로 백그라운드 업로드
// react-native-background-upload 사용
// → iOS NSURLSession / Android WorkManager 기반
// → 앱이 백그라운드로 가거나 종료돼도 OS가 업로드 유지
// ─────────────────────────────────────────
function uploadSinglePart(
  chunkUri: string,
  presignedUrl: string,
  partNumber: number,
  onProgress?: (partNumber: number, progress: number) => void,
): Promise<string> {
  return new Promise((resolve, reject) => {
    Upload.startUpload({
      url: presignedUrl,
      path: chunkUri.replace('file://', ''),
      method: 'PUT',
      type: 'raw', // multipart form이 아닌 raw binary PUT
      headers: {
        'Content-Type': 'video/mp4',
      },
      notification: {
        enabled: true,
        autoClear: true,
        notificationChannel: 'wannabe-upload',
        onProgressTitle: '영상 업로드 중',
        onProgressMessage: `파트 ${partNumber} 업로드 중...`,
        onCompleteTitle: '업로드 완료',
        onCompleteMessage: '영상 업로드가 완료되었습니다.',
      },
    })
      .then((uploadId) => {
        Upload.addListener('progress', uploadId, (data) => {
          onProgress?.(partNumber, data.progress);
        });

        Upload.addListener('error', uploadId, (data) => {
          reject(new Error(data.error));
        });

        Upload.addListener('completed', uploadId, (data) => {
          // MinIO는 PUT 완료 응답 헤더에 ETag를 포함해서 반환
          // 따옴표 포함된 형태 그대로 전달해야 함 ex) "d8e8fca2dc0f896fd7cb4cb0031ba249"
          // eslint-disable-next-line @typescript-eslint/no-explicit-any
          const headers = (data as any).responseHeaders;
          const eTag = headers?.ETag ?? headers?.etag;
          if (!eTag) {
            reject(new Error(`파트 ${partNumber}: ETag 없음`));
          } else {
            resolve(eTag);
          }
        });
      })
      .catch(reject);
  });
}

// ─────────────────────────────────────────
// 전체 파트 슬라이싱 + 백그라운드 업로드 실행
// 파트를 순서대로 하나씩 처리 (병렬 업로드 시 MinIO 부하 주의)
// onProgress: 전체 진행률 0~100 콜백
// ─────────────────────────────────────────
export async function uploadPartsInBackground(
  fileUri: string,
  parts: PartPresignedUrl[],
  onProgress?: (percent: number) => void,
): Promise<PartResult[]> {
  const fileInfo = await FileSystem.getInfoAsync(fileUri);
  if (!fileInfo.exists) throw new Error('파일을 찾을 수 없습니다.');
  const totalSize = fileInfo.size ?? 0;

  const results: PartResult[] = [];

  for (const part of parts) {
    // 1. 파트 범위만큼 임시 파일 생성
    const chunkUri = await sliceFileToChunk(fileUri, part.part_number, totalSize);

    try {
      // 2. 백그라운드 업로드 실행
      const eTag = await uploadSinglePart(
        chunkUri,
        part.upload_url,
        part.part_number,
        (_, partProgress) => {
          // 전체 진행률 = 완료된 파트 비율 + 현재 파트 진행률
          const overall =
            ((part.part_number - 1) / parts.length) * 100 + partProgress / parts.length;
          onProgress?.(Math.round(overall));
        },
      );

      results.push({ part_number: part.part_number, e_tag: eTag });
    } finally {
      // 3. 성공/실패 무관하게 임시 파일 즉시 정리
      await FileSystem.deleteAsync(chunkUri, { idempotent: true });
    }
  }

  return results;
}
