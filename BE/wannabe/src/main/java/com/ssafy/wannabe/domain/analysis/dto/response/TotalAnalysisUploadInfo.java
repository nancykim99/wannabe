package com.ssafy.wannabe.domain.analysis.dto.response;

import com.fasterxml.jackson.databind.JsonNode;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import io.swagger.v3.oas.annotations.media.Schema;

import java.util.UUID;

/**
 * upload-complete 흐름에서 VideoService 가 AI 요청 body 를 구성할 때 필요한 정보.
 *
 * <p>analysis 도메인이 엔티티를 직접 노출하지 않고 이 DTO 를 통해 VideoService 에 데이터를 전달합니다.</p>
 */
@Schema(description = "전체 분석 업로드 완료 처리용 내부 DTO")
public record TotalAnalysisUploadInfo(

        @Schema(description = "total_analyses.id")
        UUID id,

        @Schema(description = "MinIO 버킷명")
        String s3Bucket,

        @Schema(description = "MinIO 오브젝트 키")
        String s3Key,

        @Schema(description = "FE ONNX 추론 결과 (serve_start_time, player_index, keypoints 등)")
        JsonNode playerInfo,

        @Schema(description = "목표 선수 UUID")
        UUID wannabeId,

        @Schema(description = "목표 선수 이름")
        String wannabeName,

        @Schema(description = "목표 선수 주손 (RIGHT / LEFT)")
        String wannabeHandedness

) {
    public static TotalAnalysisUploadInfo from(TotalAnalyses entity) {
        return new TotalAnalysisUploadInfo(
                entity.getId(),
                entity.getS3Bucket(),
                entity.getS3Key(),
                entity.getPlayerInfo(),
                entity.getWannabe().getId(),
                entity.getWannabe().getName(),
                entity.getWannabe().getHandedness().name()
        );
    }
}
