import * as ImagePicker from 'expo-image-picker';
import * as MediaLibrary from 'expo-media-library';
import { useRouter } from 'expo-router';
import type { Href } from 'expo-router';

import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';

export function useVideoUpload() {
  const router = useRouter();
  const setVideo = useAnalysisRequestStore((s) => s.setVideo);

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

    setVideo({
      uri: asset.uri,
      fileName: asset.fileName ?? `video_${Date.now()}.mp4`,
      partCount: 1, // TODO: 멀티파트 연동 시 다른 팀원이 수정 예정
      fileSize: asset.fileSize ?? undefined,
      mimeType: asset.mimeType ?? 'video/mp4',
      creationTime,
    });

    router.push('/player-select' as Href);
  };

  return { pickVideo };
}
