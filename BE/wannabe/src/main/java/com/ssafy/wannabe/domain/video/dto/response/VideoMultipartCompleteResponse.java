package com.ssafy.wannabe.domain.video.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "Multipart 업로드 완료 응답 (FE/AI 공통)")
public record VideoMultipartCompleteResponse(

	@JsonProperty("object_key")
	@Schema(description = "MinIO 객체 키")
	String objectKey,

	@JsonProperty("completed")
	@Schema(description = "완료 여부", example = "true")
	Boolean completed

) {
}
