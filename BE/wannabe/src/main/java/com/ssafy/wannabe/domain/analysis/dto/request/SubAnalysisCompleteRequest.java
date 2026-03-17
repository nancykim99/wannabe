package com.ssafy.wannabe.domain.analysis.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.JsonNode;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;

import jakarta.validation.constraints.NotNull;

/**
 * AI 서버 → BE 클립 분석 완료 통보 Request DTO
 * POST /api/v1/analyses/sub/{sub_analysis_id}/complete
 */
public record SubAnalysisCompleteRequest(

	@NotNull(message = "status 는 필수입니다 (SUCCEEDED | FAILED)")
	AnalysisCallbackStatus status,

	@JsonProperty("result_json")
	JsonNode resultJson,

	@JsonProperty("error_message")
	String errorMessage

) {
}
