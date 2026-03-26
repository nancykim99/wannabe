package com.ssafy.wannabe.domain.analysis.entity.enums;

/**
 * AI 서버가 콜백 시 전달할 수 있는 완료 상태.
 * 내부 AnalysisStatus 와 분리해 콜백 API 입력값을 명확히 제한합니다.
 */
public enum AnalysisCallbackStatus {
	SUCCEEDED,  // 분석 성공 — result_json 필수
	FAILED      // 분석 실패 — error_message 권장
}
