package com.ssafy.wannabe.domain.video.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.List;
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
        @Valid
        @JsonProperty("player_info")
        @Schema(description = "영상 내 플레이어 정보")
        PlayerInfo playerInfo

) {
    @Schema(description = "영상 내 플레이어 정보")
    public record PlayerInfo(

            @JsonProperty("serve_start_time")
            @Schema(description = "서브 시작 시각 (초)", example = "2.5")
            Double serveStartTime,

            @JsonProperty("player_index")
            @Schema(description = "프레임 내 플레이어 인덱스", example = "0")
            Integer playerIndex,

            @Schema(description = "포즈 키포인트 데이터 (frames × landmarks × [x, y, z, visibility])")
            List<List<List<Double>>> keypoints

    ) {}
}
