package com.ssafy.wannabe.domain.analysis.dto.response;

import java.util.List;

import com.fasterxml.jackson.annotation.JsonProperty;

public record TotalAnalysisListResponse(
	List<TotalAnalysisListItemResponse> content,

	@JsonProperty("total_elements")
	long totalElements
) {
	public static TotalAnalysisListResponse of(List<TotalAnalysisListItemResponse> content, long totalElements) {
		return new TotalAnalysisListResponse(content, totalElements);
	}
}
