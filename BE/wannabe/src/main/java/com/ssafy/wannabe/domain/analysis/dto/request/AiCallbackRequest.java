package com.ssafy.wannabe.domain.analysis.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.JsonNode;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

/**
 * AI 서버 → BE 콜백 Request DTO
 * POST /api/analyses/{analysisId}/complete
 */
public record AiCallbackRequest(

	@NotNull(message = "status 는 필수입니다 (SUCCEEDED | FAILED)")
	AnalysisCallbackStatus status,

	@Min(value = 0, message = "progress_pct 는 0 이상이어야 합니다")
	@Max(value = 100, message = "progress_pct 는 100 이하이어야 합니다")
	@JsonProperty("progress_pct")
	Integer progressPct,

	@JsonProperty("result_json")
	JsonNode resultJson,          // status=SUCCEEDED 일 때 필수 (서비스에서 검증)

	@JsonProperty("error_message")
	String errorMessage           // status=FAILED 일 때 권장
) {
}