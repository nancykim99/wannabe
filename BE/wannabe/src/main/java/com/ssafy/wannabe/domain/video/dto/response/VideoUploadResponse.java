package com.ssafy.wannabe.domain.video.dto.response;

import java.util.List;
import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonProperty;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "Multipart 업로드 시작 응답 (FE/AI 공통)")
public record VideoUploadResponse(

	@JsonProperty("analysis_id")
	@Schema(description = "생성된 분석 레코드 UUID (FE: total_analyses.id / AI: sub_analyses.id)")
	UUID analysisId,

	@Schema(description = "MinIO 버킷명", example = "total")
	String bucket,

	@JsonProperty("s3_key")
	@Schema(description = "MinIO 객체 키")
	String s3Key,

	@JsonProperty("upload_id")
	@Schema(description = "MinIO Multipart Upload ID")
	String uploadId,

	@JsonProperty("parts")
	@Schema(description = "파트별 Presigned PUT URL 목록")
	List<PartPresignedUrl> parts

) {

	@Schema(description = "파트별 Presigned URL 정보")
	public record PartPresignedUrl(

		@JsonProperty("part_number")
		@Schema(description = "파트 번호 (1부터 시작)", example = "1")
		Integer partNumber,

		@JsonProperty("upload_url")
		@Schema(description = "해당 파트 업로드용 Presigned PUT URL")
		String uploadUrl

	) {
	}
}
