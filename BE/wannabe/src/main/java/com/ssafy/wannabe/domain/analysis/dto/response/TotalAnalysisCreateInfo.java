package com.ssafy.wannabe.domain.analysis.dto.response;

import io.swagger.v3.oas.annotations.media.Schema;

import java.util.UUID;

/**
 * VideoService 가 Presigned URL 생성 후 S3 Key 를 반영할 때 필요한 정보.
 */
@Schema(description = "전체 분석 레코드 생성 결과")
public record TotalAnalysisCreateInfo(

        @Schema(description = "total_analyses.id")
        UUID id,

        @Schema(description = "MinIO 버킷명")
        String s3Bucket

) {}
