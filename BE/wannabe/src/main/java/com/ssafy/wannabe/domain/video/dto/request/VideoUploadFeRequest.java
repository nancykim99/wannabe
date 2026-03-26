package com.ssafy.wannabe.domain.video.dto.request;

import java.time.LocalDateTime;
import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.JsonNode;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

@Schema(description = "FE → BE 영상 업로드 Presigned URL 발급 요청")
public record VideoUploadFeRequest(

	@NotBlank(message = "file_name은 필수입니다")
	@JsonProperty("file_name")
	@Schema(description = "업로드할 파일명 (확장자 포함)", example = "my_swing.mp4")
	String fileName,

	@NotBlank(message = "analysis_name은 필수입니다")
	@JsonProperty("analysis_name")
	@Schema(description = "분석 이름", example = "2026년 3월 연습 서브")
	String analysisName,

	@NotNull(message = "recorded_at은 필수입니다")
	@JsonProperty("recorded_at")
	@Schema(description = "영상 촬영 일시", example = "2026-03-25T14:30:00")
	LocalDateTime recordedAt,

	@NotNull(message = "wannabe_id는 필수입니다")
	@JsonProperty("wannabe_id")
	@Schema(description = "참고 선수(Wannabe) UUID")
	UUID wannabeId,

	@NotNull(message = "part_count는 필수입니다")
	@Min(value = 1, message = "part_count는 1 이상이어야 합니다")
	@JsonProperty("part_count")
	@Schema(description = "업로드할 파트 수 (클라이언트가 직접 지정)", example = "5")
	Integer partCount,

	@JsonProperty("player_info")
	@Schema(description = "FE ONNX 추론 결과 (서브 시작 시점 + 선택 플레이어 좌표)")
	JsonNode playerInfo

) {
}
