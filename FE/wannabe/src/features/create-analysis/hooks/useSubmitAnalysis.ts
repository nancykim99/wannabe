import { Alert } from 'react-native';

import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { useVideoUpload } from '@/features/create-analysis/hooks/useVideoUpload';

export function useSubmitAnalysis() {
  const { getPayload, video } = useAnalysisRequestStore();
  const { upload } = useVideoUpload();

  const handleAnalyze = async () => {
    const payload = getPayload();

    if (!payload || !video) {
      Alert.alert('데이터 누락', '업로드 및 플레이어 선택 데이터가 없습니다.');
      return;
    }

    await upload(
      video.uri, // VideoUploadData.uri (로컬 파일 경로)
      payload.wannabe_id, // 워너비 UUID
      payload.player_info, // 플레이어 정보 (jsonb로 전달)
      payload.analysis_name,
      payload.recorded_at,
    );
  };

  return { handleAnalyze };
}
