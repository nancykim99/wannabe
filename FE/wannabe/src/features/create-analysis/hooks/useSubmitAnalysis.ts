import { Alert } from 'react-native';

import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';

export function useSubmitAnalysis() {
  const { getPayload } = useAnalysisRequestStore();

  const handleAnalyze = () => {
    const payload = getPayload();

    if (!payload) {
      // 업로드·플레이어 선택이 아직 안 됐을 때 (개발 중에만 노출)
      Alert.alert('데이터 누락', '업로드 및 플레이어 선택 데이터가 없습니다.');
      return;
    }

    /******************************************/
    /*         TODO: 이곳에 API 연결           */
    /******************************************/

    console.log('분석 API 페이로드:', payload);
  };

  return { handleAnalyze };
}
