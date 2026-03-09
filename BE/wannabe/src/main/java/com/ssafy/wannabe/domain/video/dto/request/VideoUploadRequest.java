package com.ssafy.wannabe.domain.video.dto.request;

import com.ssafy.wannabe.domain.video.entity.enums.VideoKind;
import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
@Schema(description = "영상 업로드 Presigned URL 발급 요청")
public class VideoUploadRequest {

    @NotBlank(message = "fileName은 필수입니다")
    @Schema(description = "업로드할 파일명 (확장자 포함)", example = "my_swing.mp4", requiredMode = Schema.RequiredMode.REQUIRED)
    private String fileName;

    @NotNull(message = "kind는 필수입니다")
    @Schema(description = "영상 종류. TARGET: 분석 대상 영상 / WANNABES: 참고 선수 영상",
            example = "TARGET", requiredMode = Schema.RequiredMode.REQUIRED,
            allowableValues = {"TARGET", "WANNABES"})
    private VideoKindRequest kind;

    /**
     * API 요청 시 사용하는 kind 값.
     * TARGET   → 분석 대상 영상 (VideoKind.ANALYSIS_TARGET)
     * WANNABES → 참고 선수 영상 (VideoKind.REFERENCE)
     */
    public enum VideoKindRequest {
        TARGET, WANNABES;

        public VideoKind toVideoKind() {
            return switch (this) {
                case TARGET   -> VideoKind.ANALYSIS_TARGET;
                case WANNABES -> VideoKind.REFERENCE;
            };
        }
    }
}
