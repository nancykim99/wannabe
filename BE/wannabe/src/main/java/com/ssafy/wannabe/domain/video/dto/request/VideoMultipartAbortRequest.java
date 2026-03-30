package com.ssafy.wannabe.domain.video.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;

@Schema(description = "Multipart 업로드 중단 요청 (FE/AI 공통)")
public record VideoMultipartAbortRequest(

	@NotBlank(message = "upload_id는 필수입니다")
	@JsonProperty("upload_id")
	@Schema(description = "중단할 Multipart Upload ID")
	String uploadId,

	@NotBlank(message = "object_key는 필수입니다")
	@JsonProperty("object_key")
	@Schema(description = "MinIO 객체 키")
	String objectKey,

	@NotBlank(message = "bucket은 필수입니다")
	@Schema(description = "MinIO 버킷명")
	String bucket

) {
}
