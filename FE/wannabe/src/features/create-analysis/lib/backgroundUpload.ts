import * as FileSystem from 'expo-file-system/legacy';
import Upload from 'react-native-background-upload';
import type { PartPresignedUrl, PartResult } from '@/entities/video/api/uploadService';

const CHUNK_SIZE = 10 * 1024 * 1024;
const MAX_PART_RETRIES = 3;
const RETRY_DELAY_MS = 1500;

export function calculatePartCount(fileSizeBytes: number): number {
  const count = Math.ceil(fileSizeBytes / CHUNK_SIZE);
  return Math.min(count, 10000);
}

async function sliceFileToChunk(
  fileUri: string,
  partNumber: number,
  totalSize: number,
): Promise<string> {
  const start = (partNumber - 1) * CHUNK_SIZE;
  const length = Math.min(CHUNK_SIZE, totalSize - start);

  const base64Chunk = await FileSystem.readAsStringAsync(fileUri, {
    encoding: FileSystem.EncodingType.Base64,
    position: start,
    length,
  });

  const chunkUri = `${FileSystem.cacheDirectory}chunk_part${partNumber}.tmp`;
  await FileSystem.writeAsStringAsync(chunkUri, base64Chunk, {
    encoding: FileSystem.EncodingType.Base64,
  });

  return chunkUri;
}

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => {
    setTimeout(resolve, ms);
  });
}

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
      type: 'raw',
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
          const headers = (data as { responseHeaders?: Record<string, string> }).responseHeaders;
          const eTag = headers?.ETag ?? headers?.etag;

          if (!eTag) {
            reject(new Error(`part ${partNumber}: missing ETag`));
            return;
          }

          resolve(eTag);
        });
      })
      .catch(reject);
  });
}

async function uploadPartWithRetry(
  chunkUri: string,
  presignedUrl: string,
  partNumber: number,
  onProgress?: (partNumber: number, progress: number) => void,
): Promise<string> {
  let lastError: unknown;

  for (let attempt = 1; attempt <= MAX_PART_RETRIES; attempt += 1) {
    try {
      console.log(`[upload][part ${partNumber}] attempt ${attempt}/${MAX_PART_RETRIES} start`);
      return await uploadSinglePart(chunkUri, presignedUrl, partNumber, onProgress);
    } catch (error) {
      lastError = error;
      console.warn(
        `[upload][part ${partNumber}] attempt ${attempt}/${MAX_PART_RETRIES} failed`,
        error,
      );

      if (attempt === MAX_PART_RETRIES) {
        break;
      }

      console.log(
        `[upload][part ${partNumber}] retrying after ${RETRY_DELAY_MS * attempt}ms delay`,
      );
      await wait(RETRY_DELAY_MS * attempt);
    }
  }

  console.error(`[upload][part ${partNumber}] exhausted retries`);
  throw lastError instanceof Error
    ? lastError
    : new Error(`part ${partNumber} upload failed after retries`);
}

export async function uploadPartsInBackground(
  fileUri: string,
  parts: PartPresignedUrl[],
  onProgress?: (percent: number) => void,
): Promise<PartResult[]> {
  const fileInfo = await FileSystem.getInfoAsync(fileUri);
  if (!fileInfo.exists) {
    throw new Error('파일을 찾을 수 없습니다.');
  }

  const totalSize = fileInfo.size ?? 0;
  const results: PartResult[] = [];

  for (const part of parts) {
    const chunkUri = await sliceFileToChunk(fileUri, part.part_number, totalSize);

    try {
      console.log(`[upload][part ${part.part_number}] chunk prepared`);
      const eTag = await uploadPartWithRetry(
        chunkUri,
        part.upload_url,
        part.part_number,
        (_, partProgress) => {
          const overall =
            ((part.part_number - 1) / parts.length) * 100 + partProgress / parts.length;
          onProgress?.(Math.round(overall));
        },
      );

      results.push({ part_number: part.part_number, e_tag: eTag });
      console.log(`[upload][part ${part.part_number}] upload complete`);
    } finally {
      await FileSystem.deleteAsync(chunkUri, { idempotent: true });
      console.log(`[upload][part ${part.part_number}] chunk cleaned up`);
    }
  }

  return results;
}
