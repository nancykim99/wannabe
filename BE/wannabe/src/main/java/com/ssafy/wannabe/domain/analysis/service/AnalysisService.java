package com.ssafy.wannabe.domain.analysis.service;

import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;

import java.util.UUID;

public interface AnalysisService {

	/**
	 * 분석 상세 조회
	 *
	 * @param requestUserId 요청자 ID (X-User-Id 헤더)
	 * @param analysisId    조회할 분석 ID
	 * @return 분석 상세 정보
	 */
	AnalysisDetailResponse getAnalysisDetail(UUID requestUserId, UUID analysisId);
}