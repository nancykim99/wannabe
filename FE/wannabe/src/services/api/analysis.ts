import client from '@/services/api/client';
import type { AnalysisDetailResponseDto, AnalysisPhaseDto } from '@/types/analysis';

// 분석 상세 조회 API 호출
// analysis_id를 받아 result_json.timeline.phases를 꺼내 반환
export async function fetchAnalysisDetail(analysisId: string): Promise<{
  analysisId: string;
  status: AnalysisDetailResponseDto['data']['status'];
  phases: AnalysisPhaseDto[];
}> {
  const response = await client.get<AnalysisDetailResponseDto>(`/api/v1/analyses/${analysisId}`);

  const data = response.data.data;

  return {
    analysisId: data.analysis_id,
    status: data.status,
    // 분석 성공 전이면 result_json이 없을 수 있으므로 기본값 [] 처리
    phases: data.result_json?.timeline?.phases ?? [],
  };
}
