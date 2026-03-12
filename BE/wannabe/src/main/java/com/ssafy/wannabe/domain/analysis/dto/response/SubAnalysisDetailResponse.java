package com.ssafy.wannabe.domain.analysis.dto.response;

import com.fasterxml.jackson.annotation.JsonRawValue;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;

import java.time.LocalDateTime;
import java.util.UUID;

public record SubAnalysisDetailResponse(
	UUID subAnalysisId,
	UUID totalAnalysisId,
	BestWorst bestWorst,
	AnalysisStatus status,
	String presignedUrl,
	@JsonRawValue String resultJson,  // null 또는 raw JSON — SUCCEEDED 시에만 존재
	String errorMsg,                  // null 또는 에러 메시지 — FAILED 시에만 존재
	LocalDateTime createdAt,
	LocalDateTime updatedAt
) {
	/**
	 * 엔티티 → DTO 변환 팩토리 메서드.
	 * presignedUrl 은 서비스 레이어에서 S3PresignService 를 통해 생성한 URL 을 주입합니다.
	 */
	public static SubAnalysisDetailResponse of(SubAnalyses subAnalysis, String presignedUrl) {
		return new SubAnalysisDetailResponse(
			subAnalysis.getId(),
			subAnalysis.getTotalAnalysis().getId(),
			subAnalysis.getBestWorst(),
			subAnalysis.getStatus(),
			presignedUrl,
			subAnalysis.getResultJson(),
			subAnalysis.getErrorMsg(),
			subAnalysis.getCreatedAt(),
			subAnalysis.getUpdatedAt()
		);
	}
}