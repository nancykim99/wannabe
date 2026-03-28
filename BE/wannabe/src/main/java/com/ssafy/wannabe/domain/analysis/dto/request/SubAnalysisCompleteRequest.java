package com.ssafy.wannabe.domain.analysis.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.JsonNode;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;

import jakarta.validation.constraints.Min;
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
	String errorMessage,

	// AI가 감지한 총 클립 수
	// — 매 sub complete 콜백마다 전달되며, total 테이블에 아직 저장되지 않은 경우에만 반영
	// — 진행률 계산(60 + 완료수/총수 * 40) 및 전체 완료 조건 판단에 사용
	@Min(value = 1, message = "total_clip_count 는 1 이상이어야 합니다")
	@JsonProperty("total_clip_count")
	Integer totalClipCount
) {
}
