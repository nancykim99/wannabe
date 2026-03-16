package com.ssafy.wannabe.domain.video.dto.response;

import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest.UploadType;
import io.swagger.v3.oas.annotations.media.Schema;

import java.util.UUID;

/**
 * 영상 업로드 완료 통보 응답 DTO.
 *
 * <p>AI 호출까지 성공하면 status 는 {@code PROCESSING} 으로 반환됩니다.</p>
 */
@Schema(description = "영상 업로드 완료 통보 응답")
public record VideoUploadCompleteResponse(

        @Schema(
                description = "분석 레코드 UUID. upload_type=TOTAL 이면 total_analyses.id, SUB 이면 sub_analyses.id",
                example = "8f2a1b3c-e29b-41d4-a716-446655440000"
        )
        UUID analysisId,

        @Schema(
                description = "요청 그대로 echo",
                example = "TOTAL",
                allowableValues = {"TOTAL", "SUB"}
        )
        UploadType uploadType,

        @Schema(
                description = "AI 호출 성공 시 PROCESSING",
                example = "PROCESSING"
        )
        String status

) {
    public static VideoUploadCompleteResponse of(UUID analysisId, UploadType uploadType) {
        return new VideoUploadCompleteResponse(analysisId, uploadType, "PROCESSING");
    }
}
