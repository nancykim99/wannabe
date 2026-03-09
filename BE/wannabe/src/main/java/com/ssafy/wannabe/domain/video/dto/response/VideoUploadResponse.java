package com.ssafy.wannabe.domain.video.dto.response;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Builder;
import lombok.Getter;

import java.time.Instant;
import java.util.UUID;

@Getter
@Builder
@Schema(description = "영상 업로드 Presigned URL 발급 응답")
public class VideoUploadResponse {

    @Schema(description = "생성된 Video 레코드의 UUID", example = "550e8400-e29b-41d4-a716-446655440000")
    private UUID videoId;

    @Schema(description = "MinIO에 직접 PUT 업로드할 수 있는 Presigned URL. " +
            "PUT 요청 시 Content-Type: video/mp4 헤더를 반드시 포함해야 합니다.",
            example = "http://localhost:9000/videos/550e8400.../my_swing.mp4?X-Amz-Signature=...")
    private String uploadUrl;

    @Schema(description = "Presigned URL 만료 시각 (ISO-8601 UTC)", example = "2024-08-01T12:15:00Z")
    private Instant expiresAt;
}
