package com.ssafy.wannabe.domain.analysis.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.analysis.dto.request.AiCallbackRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.Analyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.repository.AnalysisRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class AnalysisServiceImpl implements AnalysisService {

	private final AnalysisRepository analysisRepository;
	private final ObjectMapper objectMapper;

	// ✅ 다른 도메인(user, video, wannabe)의 DB 직접 접근이 필요한 경우
	// 해당 도메인의 Service 를 주입받아 사용합니다. (Repository 직접 의존 금지)
	// 현재 API 는 Analyses 엔티티에 이미 FK 로 연결된 ID 만 필요하므로
	// JOIN FETCH 로 한 번에 로딩 후 getId() 를 사용합니다.
	//
	// 만약 추후 user 의 닉네임, video 의 URL 등 타 도메인 데이터가 필요해지면:
	//   private final UserService userService;
	//   private final VideoService videoService;
	// 형태로 주입받아 사용하세요.

	@Value("${ai.api-key}")
	private String validApiKey;

	// ── 분석 상세 조회 ────────────────────────────────────────────────────────

	@Override
	public AnalysisDetailResponse getAnalysisDetail(UUID requestUserId, UUID analysisId) {

		// 1. 분석 조회
		Analyses analysis = findAnalysisOrThrow(analysisId);

		// 2. 요청자 본인 소유 검증
		if (!analysis.getUser().getId().equals(requestUserId)) {
			throw new BusinessException(ErrorCode.ANALYSIS_FORBIDDEN);
		}

		// 3. resultJson 파싱 (SUCCEEDED 일 때만 존재, 그 외 null)
		JsonNode resultJson = parseResultJson(analysis);

		return AnalysisDetailResponse.of(analysis, resultJson);
	}

	// ── AI 콜백 — 분석 완료 처리 ──────────────────────────────────────────────

	@Override
	@Transactional
	public void completeAnalysis(String apiKey, UUID analysisId, AiCallbackRequest request) {

		// 1. AI 서버 인증 키 검증
		validateApiKey(apiKey);

		// 2. 분석 조회
		Analyses analysis = findAnalysisOrThrow(analysisId);

		// 3. 이미 완료된 분석인지 검증 (멱등성 보호)
		validateNotAlreadyCompleted(analysis);

		// 4. 상태별 처리
		if (request.status() == AnalysisCallbackStatus.SUCCEEDED) {
			handleSuccess(analysis, request);
		} else {
			handleFailure(analysis, request);
		}

		log.info("[AI 콜백] analysisId={} → status={}", analysisId, request.status());
	}

	// ── private helpers ──────────────────────────────────────────────────────

	/**
	 * PK 로 Analyses 조회. 없으면 ANALYSIS_NOT_FOUND 예외.
	 */
	private Analyses findAnalysisOrThrow(UUID analysisId) {
		return analysisRepository.findById(analysisId)
			.orElseThrow(() -> new BusinessException(ErrorCode.ANALYSIS_NOT_FOUND));
	}

	/**
	 * AI 서버 API Key 검증.
	 */
	private void validateApiKey(String apiKey) {
		if (!validApiKey.equals(apiKey)) {
			throw new BusinessException(ErrorCode.INVALID_API_KEY);
		}
	}

	/**
	 * 이미 SUCCEEDED / FAILED / CANCELLED 상태라면 재처리 방지.
	 */
	private void validateNotAlreadyCompleted(Analyses analysis) {
		AnalysisStatus status = analysis.getStatus();
		if (status == AnalysisStatus.SUCCEEDED
			|| status == AnalysisStatus.FAILED
			|| status == AnalysisStatus.CANCELLED) {
			throw new BusinessException(ErrorCode.ANALYSIS_ALREADY_COMPLETED);
		}
	}

	/**
	 * SUCCEEDED 처리: result_json 필수 검증 후 엔티티 업데이트.
	 */
	private void handleSuccess(Analyses analysis, AiCallbackRequest request) {
		if (request.resultJson() == null) {
			throw new BusinessException(ErrorCode.ANALYSIS_RESULT_REQUIRED);
		}
		String resultJsonStr = serializeResultJson(request.resultJson());
		analysis.succeed(resultJsonStr);
	}

	/**
	 * FAILED 처리: 엔티티 업데이트.
	 */
	private void handleFailure(Analyses analysis, AiCallbackRequest request) {
		analysis.fail(request.errorMessage());
	}

	/**
	 * JsonNode → String 직렬화.
	 * 실패 시 INVALID_INPUT 예외 (데이터 정합성 문제).
	 */
	private String serializeResultJson(JsonNode resultJson) {
		try {
			return objectMapper.writeValueAsString(resultJson);
		} catch (JsonProcessingException e) {
			log.error("[AI 콜백] result_json 직렬화 실패: {}", e.getMessage());
			throw new BusinessException(ErrorCode.INVALID_INPUT);
		}
	}

	/**
	 * 분석 상태가 SUCCEEDED 이고 resultJson 문자열이 존재할 때만 JsonNode 로 파싱.
	 * 그 외 상황에서는 null 반환.
	 */
	private JsonNode parseResultJson(Analyses analysis) {
		if (analysis.getStatus() != AnalysisStatus.SUCCEEDED) {
			return null;
		}
		String raw = analysis.getResultJson();
		if (raw == null || raw.isBlank()) {
			return null;
		}
		try {
			return objectMapper.readTree(raw);
		} catch (Exception e) {
			// JSON 파싱 실패 시 null 반환 (데이터 정합성 문제는 로깅으로 추적)
			log.warn("[분석 조회] resultJson 파싱 실패, analysisId={}", analysis.getId());
			return null;
		}
	}
}