package com.ssafy.wannabe.domain.analysis.dto.response;

import java.time.LocalDateTime;
import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;

public record TotalAnalysisListItemResponse(
	@JsonProperty("total_analysis_id")
	UUID totalAnalysisId,

	@JsonProperty("wannabe_name")
	String wannabeName,

	@JsonProperty("wannabe_id")
	UUID wannabeId,

	@JsonProperty("analysis_name")
	String analysisName,

	AnalysisStatus status,

	@JsonProperty("progress_pct")
	int progressPct,

	@JsonProperty("created_at")
	LocalDateTime createdAt
) {
	public static TotalAnalysisListItemResponse from(TotalAnalyses totalAnalysis) {
		return new TotalAnalysisListItemResponse(
			totalAnalysis.getId(),
			totalAnalysis.getWannabe().getName(),
			totalAnalysis.getWannabe().getId(),
			totalAnalysis.getAnalysisName(),
			totalAnalysis.getStatus(),
			totalAnalysis.getProgressPct(),
			totalAnalysis.getCreatedAt()
		);
	}
}
