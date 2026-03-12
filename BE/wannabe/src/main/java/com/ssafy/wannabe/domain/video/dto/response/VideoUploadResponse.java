package com.ssafy.wannabe.domain.video.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import io.swagger.v3.oas.annotations.media.Schema;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

@Schema(description = "영상 업로드 Presigned URL 발급 응답 (FE/AI 공통)")
public record VideoUploadResponse(

        @JsonProperty("analysis_id")
        @Schema(description = "생성된 분석 레코드 UUID (FE: total_analyses.id / AI: sub_analyses.id)")
        UUID analysisId,

        @Schema(description = "MinIO 버킷명", example = "total")
        String bucket,

        @JsonProperty("s3_key")
        @Schema(description = "MinIO 객체 키")
        String s3Key,

        @JsonProperty("upload_url")
        @Schema(description = "MinIO Presigned PUT URL")
        String uploadUrl,

        @JsonProperty("required_headers")
        @Schema(description = "업로드 시 필요한 헤더", example = "{\"Content-Type\": \"video/mp4\"}")
        Map<String, String> requiredHeaders,

        @JsonProperty("expires_at")
        @Schema(description = "Presigned URL 만료 시각 (ISO-8601 UTC)", example = "2026-03-12T08:15:00Z")
        Instant expiresAt

) {}