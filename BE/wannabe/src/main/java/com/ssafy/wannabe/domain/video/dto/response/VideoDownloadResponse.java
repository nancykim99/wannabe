package com.ssafy.wannabe.domain.video.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import io.swagger.v3.oas.annotations.media.Schema;

import java.time.OffsetDateTime;
import java.util.Map;
import java.util.UUID;

@Schema(description = "영상 다운로드 Presigned URL 발급 응답")
public record VideoDownloadResponse(

        @JsonProperty("video_id")
        @Schema(description = "Video UUID", example = "550e8400-e29b-41d4-a716-446655440000")
        UUID videoId,

        @JsonProperty("presigned_url")
        @Schema(description = "MinIO에서 직접 GET 다운로드할 수 있는 Presigned URL (1시간 유효)",
                example = "http://localhost:9000/videos/550e8400.../swing.mp4?X-Amz-Signature=...")
        String presignedUrl,

        @JsonProperty("required_headers")
        @Schema(description = "요청 시 포함해야 하는 헤더 목록. GET Presigned URL은 일반적으로 비어 있음.")
        Map<String, String> requiredHeaders,

        @JsonProperty("expires_at")
        @Schema(description = "Presigned URL 만료 시각 (ISO-8601 UTC Offset)", example = "2024-08-01T13:00:00Z")
        OffsetDateTime expiresAt

) {}
