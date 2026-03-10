package com.ssafy.wannabe.domain.analysis.service;

import com.ssafy.wannabe.domain.analysis.dto.request.AiCallbackRequest;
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

	/**
	 * AI 서버 콜백 — 분석 완료 처리
	 *
	 * <p>AI 서버가 분석을 마친 뒤 결과(또는 실패 메시지)를 전달하는 내부 API입니다.
	 * {@code X-API-Key} 헤더로 AI 서버를 인증한 뒤 호출해야 합니다.</p>
	 *
	 * @param apiKey     요청 헤더의 AI 서버 인증 키 (X-API-Key)
	 * @param analysisId 완료 처리할 분석 ID
	 * @param request    콜백 요청 본문 (status, progress_pct, result_json, error_message)
	 */
	void completeAnalysis(String apiKey, UUID analysisId, AiCallbackRequest request);
}