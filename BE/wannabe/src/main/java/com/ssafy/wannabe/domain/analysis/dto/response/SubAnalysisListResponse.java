package com.ssafy.wannabe.domain.analysis.dto.response;

import java.util.List;
import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;

/**
 * [신규] GET /api/v1/analyses/{total_analysis_id}/sub-analyses 응답 DTO
 */
public record SubAnalysisListResponse(
	@JsonProperty("total_analysis_id")
	UUID totalAnalysisId,

	@JsonProperty("wannabe_name")
	String wannabeName,

	AnalysisStatus status,

	@JsonProperty("sub_analyses")
	List<SubAnalysisListItemResponse> subAnalyses
) {
	public static SubAnalysisListResponse of(
		TotalAnalyses totalAnalysis,
		List<SubAnalysisListItemResponse> subAnalyses
	) {
		return new SubAnalysisListResponse(
			totalAnalysis.getId(),
			totalAnalysis.getWannabe().getName(),
			totalAnalysis.getStatus(),
			subAnalyses
		);
	}
}
