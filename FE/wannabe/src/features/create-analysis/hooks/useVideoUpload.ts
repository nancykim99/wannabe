import * as ImagePicker from 'expo-image-picker';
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

    setVideo({
      uri: asset.uri,
      fileName: asset.fileName ?? `video_${Date.now()}.mp4`,
      partCount: 1, // TODO: 멀티파트 연동 시 다른 팀원이 수정 예정
      fileSize: asset.fileSize ?? undefined,
      mimeType: asset.mimeType ?? 'video/mp4',
    });

    router.push('/player-select' as Href);
  };

  return { pickVideo };
}
