import * as ImagePicker from 'expo-image-picker';
import * as MediaLibrary from 'expo-media-library';
import { useRouter } from 'expo-router';
import type { Href } from 'expo-router';

import { useCallback, useRef } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as FileSystem from 'expo-file-system/legacy';

import {
  startMultipartUpload,
  completeMultipartUpload,
  notifyUploadComplete,
  abortMultipartUpload,
} from '@/entities/video/api/uploadService';
import type { PlayerSelectionData } from '@/entities/analysis/types/analysisRequest';
import {
  calculatePartCount,
  uploadPartsInBackground,
} from '@/features/create-analysis/lib/backgroundUpload';

import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';

// ─────────────────────────────────────────
// 업로드 재개를 위해 AsyncStorage에 저장할 상태
// 앱이 중간에 종료되더라도 이 값이 남아있으면 재개 가능
// ─────────────────────────────────────────
const UPLOAD_STATE_KEY = 'pending_upload_state';

interface PendingUploadState {
  uploadId: string;
  s3Key: string;
  bucket: string;
  fileUri: string;
}

// ─────────────────────────────────────────
// useVideoUpload
// 전체 업로드 흐름을 관리하는 훅
// 진행 상태는 useAnalysisRequestStore에 업데이트해서
// 어느 페이지에서든 uploadStatus, uploadProgress를 구독할 수 있음
//
// 흐름:
// 1. /videos/multipart/start → upload_id, presigned URLs 획득
// 2. 파일 파트 슬라이싱 + 백그라운드 업로드 (ETag 수집)
// 3. /videos/multipart/complete → MinIO 파일 합치기 (200 OK 확인)
// 4. /videos/upload-complete → BE 통보 → AI 분석 시작
//
// 중단 시:
// - abort() 호출 또는 에러 발생 → /videos/multipart/abort
// ─────────────────────────────────────────
export function useVideoUpload() {
  const router = useRouter();
  const { setVideo, setUploadStatus, setUploadProgress } = useAnalysisRequestStore();
  // abort를 위해 현재 업로드 상태를 ref로 보관
  const currentUploadRef = useRef<PendingUploadState | null>(null);

  // ─────────────────────────────────────────
  // 영상 선택 (갤러리 picker)
  // ─────────────────────────────────────────
  const pickVideo = async () => {
    const { granted } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!granted) return;

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['videos'],
      allowsEditing: false,
      quality: 1,
    });

    if (result.canceled) return;

    const asset = result.assets[0];

    let creationTime: number | undefined;
    if (asset.assetId) {
      const info = await MediaLibrary.getAssetInfoAsync(asset.assetId);
      creationTime = info.creationTime;
    } else if (asset.duration) {
      const { granted: mediaGranted } = await MediaLibrary.requestPermissionsAsync(false, [
        'video',
      ]);
      if (mediaGranted) {
        try {
          const { assets } = await MediaLibrary.getAssetsAsync({
            mediaType: MediaLibrary.MediaType.video,
            first: 50,
          });
          // ImagePicker duration은 ms, MediaLibrary duration은 초 단위
          const durationSec = asset.duration / 1000;
          const found = assets.find((a) => Math.abs(a.duration - durationSec) < 1);
          creationTime = found?.creationTime;
        } catch {
          // creationTime 조회 실패 시 undefined로 유지
        }
      }
    }

    const fileInfo = await FileSystem.getInfoAsync(asset.uri);
    const fileSize = fileInfo.exists
      ? (fileInfo.size ?? asset.fileSize ?? undefined)
      : (asset.fileSize ?? undefined);
    const partCount = calculatePartCount(fileSize ?? 0);

    setVideo({
      uri: asset.uri,
      fileName: asset.fileName ?? `video_${Date.now()}.mp4`,
      partCount,
      fileSize,
      mimeType: asset.mimeType ?? 'video/mp4',
      creationTime,
    });
  };

  // ─────────────────────────────────────────
  // 업로드 시작
  // ─────────────────────────────────────────
  const upload = useCallback(
    async (fileUri: string, wannabeId: string, playerInfo: PlayerSelectionData) => {
      const fileName = `swing_${Date.now()}.mp4`;
      let startResult;

      try {
        setUploadStatus('uploading');
        setUploadProgress(0);

        // 파일 크기 기반 파트 수 계산
        const fileInfo = await FileSystem.getInfoAsync(fileUri);
        if (!fileInfo.exists) throw new Error('파일을 찾을 수 없습니다.');
        const partCount = calculatePartCount(fileInfo.size ?? 0);

        // 1. 업로드 시작 요청
        startResult = await startMultipartUpload(fileName, wannabeId, partCount, playerInfo);

        // 재개를 위해 상태 저장
        const pendingState: PendingUploadState = {
          uploadId: startResult.upload_id,
          s3Key: startResult.s3_key,
          bucket: startResult.bucket,
          fileUri,
        };
        currentUploadRef.current = pendingState;
        await AsyncStorage.setItem(UPLOAD_STATE_KEY, JSON.stringify(pendingState));

        // 2. 파트 슬라이싱 + 백그라운드 업로드
        const parts = await uploadPartsInBackground(
          fileUri,
          startResult.parts,
          (percent) => setUploadProgress(percent), // store에 진행률 업데이트
        );

        // 3. MinIO 파일 합치기 (200 OK 받아야만 다음으로 넘어감)
        await completeMultipartUpload(
          startResult.upload_id,
          startResult.s3_key,
          startResult.bucket,
          parts,
        );

        // 4. BE 완료 통보 → AI 분석 시작 (status: PROCESSING)
        await notifyUploadComplete(startResult.s3_key);

        setUploadStatus('done');
        setUploadProgress(100);

        // 저장된 재개 상태 정리
        currentUploadRef.current = null;
        await AsyncStorage.removeItem(UPLOAD_STATE_KEY);
      } catch (err) {
        setUploadStatus('error');

        // 에러 시 MinIO 임시 파트 정리
        if (startResult) {
          await abortMultipartUpload(
            startResult.upload_id,
            startResult.s3_key,
            startResult.bucket,
          ).catch(() => {}); // abort 자체 실패는 무시
        }

        currentUploadRef.current = null;
        await AsyncStorage.removeItem(UPLOAD_STATE_KEY).catch(() => {});

        throw err;
      }
    },
    [setUploadStatus, setUploadProgress],
  );

  // ─────────────────────────────────────────
  // 사용자가 직접 업로드 취소 시 호출
  // ─────────────────────────────────────────
  const abort = useCallback(async () => {
    const state = currentUploadRef.current;
    if (!state) return;

    await abortMultipartUpload(state.uploadId, state.s3Key, state.bucket).catch(() => {});

    currentUploadRef.current = null;
    await AsyncStorage.removeItem(UPLOAD_STATE_KEY).catch(() => {});
    setUploadStatus('idle');
    setUploadProgress(0);
    router.push('/player-select' as Href);
  }, [setUploadStatus, setUploadProgress, router]);

  // ─────────────────────────────────────────
  // 앱 재시작 시 미완료 업로드 정리
  // _layout.tsx 같은 앱 초기화 시점에 한 번 호출
  // ─────────────────────────────────────────
  const resumeIfPending = useCallback(async () => {
    const raw = await AsyncStorage.getItem(UPLOAD_STATE_KEY);
    if (!raw) return;

    const state: PendingUploadState = JSON.parse(raw);
    await abortMultipartUpload(state.uploadId, state.s3Key, state.bucket).catch(() => {});
    await AsyncStorage.removeItem(UPLOAD_STATE_KEY);
  }, []);

  return { pickVideo, upload, abort, resumeIfPending };
}
