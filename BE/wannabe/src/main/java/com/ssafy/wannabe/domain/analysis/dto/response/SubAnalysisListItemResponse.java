package com.ssafy.wannabe.domain.analysis.dto.response;

import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;

/**
 * GET /api/v1/analyses/{total_analysis_id}/sub-analyses 응답 내 개별 클립 항목
 */
public record SubAnalysisListItemResponse(
	@JsonProperty("sub_analysis_id")
	UUID subAnalysisId,

	@JsonProperty("best_worst")
	BestWorst bestWorst,

	AnalysisStatus status
) {
	public static SubAnalysisListItemResponse from(SubAnalyses subAnalysis) {
		return new SubAnalysisListItemResponse(
			subAnalysis.getId(),
			subAnalysis.getBestWorst(),
			subAnalysis.getStatus()
		);
	}
}
