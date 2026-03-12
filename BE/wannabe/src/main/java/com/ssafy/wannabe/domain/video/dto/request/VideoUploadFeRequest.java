package com.ssafy.wannabe.domain.video.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.JsonNode;
import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

@Schema(description = "FE → BE 영상 업로드 Presigned URL 발급 요청")
public record VideoUploadFeRequest(

        @NotBlank(message = "file_name은 필수입니다")
        @JsonProperty("file_name")
        @Schema(description = "업로드할 파일명 (확장자 포함)", example = "my_swing.mp4")
        String fileName,

        @NotNull(message = "wannabe_id는 필수입니다")
        @JsonProperty("wannabe_id")
        @Schema(description = "참고 선수(Wannabe) UUID")
        UUID wannabeId,

        @NotNull(message = "player_info는 필수입니다")
        @JsonProperty("player_info")
        @Schema(description = "FE ONNX 추론 결과 (서브 시작 시점 + 선택 플레이어 좌표)")
        JsonNode playerInfo

) {}