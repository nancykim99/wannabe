package com.ssafy.wannabe.domain.analysis.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

/**
 * AI 서버 → BE 전체 분석 완료 통보 Request DTO
 * POST /api/v1/analyses/total/{total_analysis_id}/complete
 */
public record TotalAnalysisCompleteRequest(

	@NotNull(message = "status 는 필수입니다 (SUCCEEDED | FAILED)")
	AnalysisCallbackStatus status,

	@Min(value = 0, message = "progress_pct 는 0 이상이어야 합니다")
	@Max(value = 100, message = "progress_pct 는 100 이하이어야 합니다")
	@JsonProperty("progress_pct")
	Integer progressPct,

	@JsonProperty("error_message")
	String errorMessage

) {
}
