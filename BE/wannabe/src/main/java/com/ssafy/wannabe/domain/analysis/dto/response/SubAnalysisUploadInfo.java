package com.ssafy.wannabe.domain.analysis.dto.response;

import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import io.swagger.v3.oas.annotations.media.Schema;

import java.util.UUID;

/**
 * upload-complete 흐름에서 VideoService 가 AI 요청 body 를 구성할 때 필요한 정보.
 *
 * <p>analysis 도메인이 엔티티를 직접 노출하지 않고 이 DTO 를 통해 VideoService 에 데이터를 전달합니다.</p>
 */
@Schema(description = "클립 분석 업로드 완료 처리용 내부 DTO")
public record SubAnalysisUploadInfo(

        @Schema(description = "sub_analyses.id")
        UUID id,

        @Schema(description = "상위 total_analyses.id")
        UUID totalAnalysisId,

        @Schema(description = "MinIO 버킷명")
        String s3Bucket,

        @Schema(description = "MinIO 오브젝트 키")
        String s3Key,

        @Schema(description = "베스트/워스트 구분 (BEST1 / BEST2 / BEST3 / WORST1 / WORST2 / WORST3)")
        String bestWorst,

        @Schema(description = "목표 선수 UUID")
        UUID wannabeId,

        @Schema(description = "목표 선수 이름")
        String wannabeName,

        @Schema(description = "목표 선수 주손 (RIGHT / LEFT)")
        String wannabeHandedness

) {
    public static SubAnalysisUploadInfo from(SubAnalyses entity) {
        return new SubAnalysisUploadInfo(
                entity.getId(),
                entity.getTotalAnalysis().getId(),
                entity.getS3Bucket(),
                entity.getS3Key(),
                entity.getBestWorst().name(),
                entity.getTotalAnalysis().getWannabe().getId(),
                entity.getTotalAnalysis().getWannabe().getName(),
                entity.getTotalAnalysis().getWannabe().getHandedness().name()
        );
    }
}
