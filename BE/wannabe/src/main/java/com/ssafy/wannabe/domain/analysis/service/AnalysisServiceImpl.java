package com.ssafy.wannabe.domain.analysis.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.Analyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.repository.AnalysisRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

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

	@Override
	public AnalysisDetailResponse getAnalysisDetail(UUID requestUserId, UUID analysisId) {

		// 1. 분석 조회 (user / video / wannabe JOIN FETCH)
		Analyses analysis = analysisRepository.findById(analysisId)
			.orElseThrow(() -> new BusinessException(ErrorCode.ANALYSIS_NOT_FOUND));

		// 2. 요청자 본인 소유 검증
		if (!analysis.getUser().getId().equals(requestUserId)) {
			throw new BusinessException(ErrorCode.ANALYSIS_FORBIDDEN);
		}

		// 3. resultJson 파싱 (SUCCEEDED 일 때만 존재, 그 외 null)
		JsonNode resultJson = parseResultJson(analysis);

		return AnalysisDetailResponse.of(analysis, resultJson);
	}

	// ── private helpers ──────────────────────────────────────────────────────

	/**
	 * 분석 상태가 SUCCEEDED 이고 resultJson 문자열이 존재할 때만 JsonNode 로 파싱합니다.
	 * 그 외 상황에서는 null 을 반환합니다.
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
			return null;
		}
	}
}