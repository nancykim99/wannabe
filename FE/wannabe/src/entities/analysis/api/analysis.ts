import client from '@/shared/lib/client';
import type {
  AnalysisDetailResponseDto,
  AnalysisPhaseDto,
  AnalysisTimelineDto,
  SubAnalysisDetailResponseDto,
} from '@/entities/analysis/types/analysis';

type FetchSubAnalysisDetailOptions = {
  userId?: string;
};

// - 서버 phase 이름을 FE가 기대하는 순서/형태로 정리
function normalizeTimelinePhases(phases: AnalysisPhaseDto[] | undefined): AnalysisPhaseDto[] {
  if (!phases || phases.length === 0) {
    return [];
  }

  return phases
    .map((phase) => ({
      ...phase,
      name: phase.name.trim().toLowerCase(),
    }))
    .sort((left, right) => left.start_ms - right.start_ms);
}

// - resultJson.timeline을 화면에서 바로 쓰기 좋은 형태로 정규화
function normalizeTimeline(timeline: AnalysisTimelineDto | undefined): AnalysisTimelineDto | null {
  if (!timeline) {
    return null;
  }

  return {
    ...timeline,
    phases: normalizeTimelinePhases(timeline.phases),
  };
}

export async function fetchAnalysisDetail(analysisId: string): Promise<{
  analysisId: string;
  status: AnalysisDetailResponseDto['data']['status'];
  resultJson: AnalysisDetailResponseDto['data']['result_json'];
  timeline: AnalysisTimelineDto | null;
  phases: AnalysisPhaseDto[];
}> {
  const response = await client.get<AnalysisDetailResponseDto>(`/api/v1/analyses/${analysisId}`);
  const data = response.data.data;
  const timeline = normalizeTimeline(data.result_json?.timeline);

  // - 공용 원본 resultJson은 그대로 유지
  // - timeline/phases는 화면 편의용 파생값
  return {
    analysisId: data.analysis_id,
    status: data.status,
    resultJson: data.result_json,
    timeline,
    phases: timeline?.phases ?? [],
  };
}

export async function fetchSubAnalysisDetail(
  totalAnalysisId: string,
  subAnalysisId: string,
  options?: FetchSubAnalysisDetailOptions,
): Promise<{
  subAnalysisId: string;
  totalAnalysisId: string;
  bestWorst: string;
  status: SubAnalysisDetailResponseDto['data']['status'];
  presignedUrl: string;
  resultJson: NonNullable<SubAnalysisDetailResponseDto['data']['resultJson']> | null;
  timeline: AnalysisTimelineDto | null;
  phases: AnalysisPhaseDto[];
  errorMessage: string | null;
}> {
  const response = await client.get<SubAnalysisDetailResponseDto>(
    `/api/v1/analyses/${totalAnalysisId}/sub-analyses/${subAnalysisId}`,
    options?.userId
      ? {
          headers: {
            'X-User-Id': options.userId,
          },
        }
      : undefined,
  );

  const data = response.data.data;
  // - 백엔드 camelCase/snake_case 둘 다 대응
  const resultJson = data.resultJson ?? data.result_json;
  const timeline = normalizeTimeline(resultJson?.timeline);
  const subAnalysisDetail = {
    subAnalysisId: data.subAnalysisId ?? data.sub_analysis_id ?? '',
    totalAnalysisId: data.totalAnalysisId ?? data.total_analysis_id ?? '',
    bestWorst: data.bestWorst ?? data.best_worst ?? '',
    status: data.status,
    presignedUrl: data.presignedUrl ?? data.presigned_url ?? '',
    resultJson: resultJson ?? null,
    timeline,
    phases: timeline?.phases ?? [],
    errorMessage: data.errorMsg ?? data.error_msg ?? null,
  };

  // - API 응답 shape 확인용 로그
  console.log('fetchSubAnalysisDetail success:', {
    subAnalysisId: subAnalysisDetail.subAnalysisId,
    status: subAnalysisDetail.status,
    presignedUrl: subAnalysisDetail.presignedUrl,
    presignedUrlLength: subAnalysisDetail.presignedUrl.length,
    hasPresignedUrl: Boolean(subAnalysisDetail.presignedUrl),
    hasResultJson: Boolean(subAnalysisDetail.resultJson),
    hasTimeline: Boolean(subAnalysisDetail.timeline),
    phaseCount: subAnalysisDetail.phases.length,
    errorMessage: subAnalysisDetail.errorMessage,
  });
  console.log('fetchSubAnalysisDetail resultJson:', subAnalysisDetail.resultJson);
  console.log('fetchSubAnalysisDetail timeline:', subAnalysisDetail.timeline);

  return subAnalysisDetail;
}
