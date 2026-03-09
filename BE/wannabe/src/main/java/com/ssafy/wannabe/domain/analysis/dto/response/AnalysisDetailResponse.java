package com.ssafy.wannabe.domain.analysis.dto.response;

import com.fasterxml.jackson.databind.JsonNode;
import com.ssafy.wannabe.domain.analysis.entity.Analyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;

import java.time.LocalDateTime;
import java.util.UUID;

public record AnalysisDetailResponse(
	UUID analysisId,
	UUID userId,
	UUID videoId,
	UUID wannabeId,          // nullable (wannabe 없을 수 있음)
	AnalysisStatus status,
	Integer progressPct,     // nullable
	int retryCount,
	String errorMessage,     // nullable (FAILED 시에만 존재)
	JsonNode resultJson,     // nullable (SUCCEEDED 시에만 존재)
	LocalDateTime createdAt,
	LocalDateTime updatedAt
) {
	/**
	 * 엔티티 → DTO 변환 팩토리 메서드.
	 * resultJson 은 서비스 레이어에서 파싱된 JsonNode 를 주입합니다.
	 */
	public static AnalysisDetailResponse of(Analyses analysis, JsonNode resultJson) {
		return new AnalysisDetailResponse(
			analysis.getId(),
			analysis.getUser().getId(),
			analysis.getVideo().getId(),
			analysis.getWannabe() != null ? analysis.getWannabe().getId() : null,
			analysis.getStatus(),
			analysis.getProgressPct(),
			analysis.getRetryCount(),
			analysis.getErrorMessage(),
			resultJson,
			analysis.getCreatedAt(),
			analysis.getUpdatedAt()
		);
	}
}