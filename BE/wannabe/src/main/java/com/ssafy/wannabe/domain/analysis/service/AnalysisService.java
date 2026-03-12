package com.ssafy.wannabe.domain.analysis.service;

import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;

import java.util.UUID;

public interface AnalysisService {

	/**
	 * 클립 분석 상세 조회
	 *
	 * <p>sub_analyses 테이블에서 id 로 단건 조회합니다.
	 * 요청자가 해당 클립의 소유자인지 검증합니다.</p>
	 *
	 * @param requestUserId 요청자 ID (X-User-Id 헤더)
	 * @param subAnalysisId 조회할 클립 분석 ID (sub_analyses.id)
	 * @return 클립 분석 상세 정보
	 */
	SubAnalysisDetailResponse getSubAnalysisDetail(UUID requestUserId, UUID subAnalysisId);
}