package com.ssafy.wannabe.domain.video.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

/**
 * FE / AI 공통 업로드 완료 통보 요청 DTO.
 *
 * <ul>
 *   <li>{@code upload_type: TOTAL} + {@code X-User-Id} 헤더 → FE 원본 영상 업로드 완료</li>
 *   <li>{@code upload_type: SUB}   + {@code X-AI-Key} 헤더  → AI 클립 영상 업로드 완료</li>
 * </ul>
 */
@Schema(description = "영상 업로드 완료 통보 요청")
public record VideoUploadCompleteRequest(

        @NotBlank(message = "s3_key 는 필수입니다")
        @JsonProperty("s3_key")
        @Schema(
                description = "업로드된 오브젝트 키. 레코드 조회 기준값",
                example = "8f2a1b3c-e29b-41d4-a716-446655440000/serve.mp4",
                requiredMode = Schema.RequiredMode.REQUIRED
        )
        String s3Key,

        @NotNull(message = "upload_type 은 필수입니다")
        @JsonProperty("upload_type")
        @Schema(
                description = "업로드 타입. TOTAL: 원본 영상(FE), SUB: 클립 영상(AI)",
                example = "TOTAL",
                allowableValues = {"TOTAL", "SUB"},
                requiredMode = Schema.RequiredMode.REQUIRED
        )
        UploadType uploadType

) {
    /**
     * 업로드 타입 구분.
     * <ul>
     *   <li>{@code TOTAL} — FE 가 업로드한 원본 서브 영상 → total_analyses 레코드 업데이트</li>
     *   <li>{@code SUB}   — AI 가 업로드한 클립 영상       → sub_analyses 레코드 업데이트</li>
     * </ul>
     */
    public enum UploadType {
        TOTAL, SUB
    }
}
