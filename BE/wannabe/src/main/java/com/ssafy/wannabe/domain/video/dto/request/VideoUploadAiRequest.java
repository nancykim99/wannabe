package com.ssafy.wannabe.domain.video.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

@Schema(description = "AI → BE 분석 결과 영상 업로드 Presigned URL 발급 요청")
public record VideoUploadAiRequest(

        @NotBlank(message = "file_name은 필수입니다")
        @JsonProperty("file_name")
        @Schema(description = "업로드할 파일명 (확장자 포함)", example = "best1_shot.mp4")
        String fileName,

        @NotNull(message = "total_analysis_id는 필수입니다")
        @JsonProperty("total_analysis_id")
        @Schema(description = "연결할 TotalAnalyses UUID")
        UUID totalAnalysisId,

        @NotNull(message = "best_worst는 필수입니다") // 이
        @JsonProperty("best_worst")
        @Schema(description = "베스트/워스트 구분", allowableValues = {"BEST1", "BEST2", "BEST3", "WORST1", "WORST2", "WORST3"})
        BestWorst bestWorst

) {}
