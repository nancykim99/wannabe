import client from '@/services/api/client';
import type {
  AnalysisDetailResponseDto,
  AnalysisPhaseDto,
  SubAnalysisDetailResponseDto,
} from '@/types/analysis';

type FetchSubAnalysisDetailOptions = {
  // 테스트 환경에서 X-User-Id를 명시적으로 덮어쓸 때 사용
  userId?: string;
};

export async function fetchAnalysisDetail(analysisId: string): Promise<{
  analysisId: string;
  status: AnalysisDetailResponseDto['data']['status'];
  resultJson: AnalysisDetailResponseDto['data']['result_json'];
  phases: AnalysisPhaseDto[];
}> {
  const response = await client.get<AnalysisDetailResponseDto>(`/api/v1/analyses/${analysisId}`);
  const data = response.data.data;

  return {
    analysisId: data.analysis_id,
    status: data.status,
    resultJson: data.result_json,
    phases: data.result_json?.timeline?.phases ?? [],
  };
}

export async function fetchSubAnalysisDetail(
  subAnalysisId: string,
  options?: FetchSubAnalysisDetailOptions,
): Promise<{
  subAnalysisId: string;
  totalAnalysisId: string;
  bestWorst: string;
  status: SubAnalysisDetailResponseDto['data']['status'];
  presignedUrl: string;
  resultJson: NonNullable<SubAnalysisDetailResponseDto['data']['resultJson']> | null;
  phases: AnalysisPhaseDto[];
  errorMessage: string | null;
}> {
  const response = await client.get<SubAnalysisDetailResponseDto>(
    `/api/v1/analyses/sub-analyses/${subAnalysisId}`,
    options?.userId
      ? {
          headers: {
            'X-User-Id': options.userId,
          },
        }
      : undefined,
  );

  const data = response.data.data;
  // 백엔드 응답이 camelCase/snake_case 중 무엇이든 처리할 수 있게 맞춤
  const resultJson = data.resultJson ?? data.result_json;
  const subAnalysisDetail = {
    subAnalysisId: data.subAnalysisId ?? data.sub_analysis_id ?? '',
    totalAnalysisId: data.totalAnalysisId ?? data.total_analysis_id ?? '',
    bestWorst: data.bestWorst ?? data.best_worst ?? '',
    status: data.status,
    presignedUrl: data.presignedUrl ?? data.presigned_url ?? '',
    resultJson: resultJson ?? null,
    phases: resultJson?.timeline?.phases ?? [],
    errorMessage: data.errorMsg ?? data.error_msg ?? null,
  };

  // 응답 필드와 presigned URL 상태를 빠르게 확인하기 위한 로그
  console.log('fetchSubAnalysisDetail success:', {
    subAnalysisId: subAnalysisDetail.subAnalysisId,
    status: subAnalysisDetail.status,
    presignedUrl: subAnalysisDetail.presignedUrl,
    presignedUrlLength: subAnalysisDetail.presignedUrl.length,
    hasPresignedUrl: Boolean(subAnalysisDetail.presignedUrl),
    hasResultJson: Boolean(subAnalysisDetail.resultJson),
    phaseCount: subAnalysisDetail.phases.length,
    errorMessage: subAnalysisDetail.errorMessage,
  });
  console.log('fetchSubAnalysisDetail resultJson:', subAnalysisDetail.resultJson);

  return subAnalysisDetail;
}
