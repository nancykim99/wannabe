package com.ssafy.wannabe.domain.video.dto.request;

import java.util.List;

import com.fasterxml.jackson.annotation.JsonProperty;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;

@Schema(description = "Multipart 업로드 완료 요청 (FE/AI 공통)")
public record VideoMultipartCompleteRequest(

	@NotBlank(message = "upload_id는 필수입니다")
	@JsonProperty("upload_id")
	@Schema(description = "Multipart Upload ID (start 응답에서 수신한 값)")
	String uploadId,

	@NotBlank(message = "object_key는 필수입니다")
	@JsonProperty("object_key")
	@Schema(description = "MinIO 객체 키 (start 응답에서 수신한 s3_key)")
	String objectKey,

	@NotBlank(message = "bucket은 필수입니다")
	@Schema(description = "MinIO 버킷명")
	String bucket,

	@NotEmpty(message = "parts는 최소 1개 이상이어야 합니다")
	@Schema(description = "완료된 파트 목록 (partNumber + eTag)")
	List<PartETag> parts

) {

	@Schema(description = "완료된 파트 정보")
	public record PartETag(

		@NotNull(message = "part_number는 필수입니다")
		@JsonProperty("part_number")
		@Schema(description = "파트 번호 (1부터 시작)", example = "1")
		Integer partNumber,

		@NotBlank(message = "e_tag은 필수입니다")
		@JsonProperty("e_tag")
		@Schema(description = "파트 업로드 후 MinIO가 반환한 ETag", example = "\"d8e8fca2dc0f896fd7cb4cb0031ba249\"")
		String eTag

	) {
	}
}
