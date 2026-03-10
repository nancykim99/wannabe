package com.ssafy.wannabe.domain.analysis.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDateTime;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willDoNothing;
import static org.mockito.BDDMockito.willThrow;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.print;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(AnalysisController.class)
@MockBean(JpaMetamodelMappingContext.class)
@DisplayName("AnalysisController 슬라이스 테스트")
class AnalysisControllerTest {

	@Autowired
	private MockMvc mockMvc;

	@Autowired
	private ObjectMapper objectMapper;

	@MockBean
	private AnalysisService analysisService;

	private static final UUID USER_ID     = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
	private static final UUID ANALYSIS_ID = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
	private static final UUID VIDEO_ID    = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
	private static final String VALID_KEY = "test-api-key";

	// ════════════════════════════════════════════════════════════════════════
	// 1. 분석 상세 조회 GET /analyses/{analysis_id}
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("분석 상세 조회")
	class GetAnalysisDetail {

		private static final String URL = "/analyses/{analysis_id}";

		@Test
		@DisplayName("정상 조회 → 200 OK, ApiResponse 래퍼 포함 응답")
		void getAnalysisDetail_success() throws Exception {
			AnalysisDetailResponse mockResponse = new AnalysisDetailResponse(
				ANALYSIS_ID, USER_ID, VIDEO_ID, null,
				AnalysisStatus.QUEUED, 0, 0, null, null,
				LocalDateTime.now(), LocalDateTime.now()
			);
			given(analysisService.getAnalysisDetail(USER_ID, ANALYSIS_ID)).willReturn(mockResponse);

			mockMvc.perform(get(URL, ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("분석 상세 조회 성공"))
				.andExpect(jsonPath("$.data.analysisId").value(ANALYSIS_ID.toString()))
				.andExpect(jsonPath("$.data.userId").value(USER_ID.toString()))
				.andExpect(jsonPath("$.data.status").value("QUEUED"));
		}

		@Test
		@DisplayName("X-User-Id 헤더 누락 → 400 Bad Request")
		void getAnalysisDetail_missingHeader() throws Exception {
			mockMvc.perform(get(URL, ANALYSIS_ID))
				.andDo(print())
				.andExpect(status().isBadRequest());
		}

		@Test
		@DisplayName("존재하지 않는 analysisId → 404 Not Found")
		void getAnalysisDetail_notFound() throws Exception {
			given(analysisService.getAnalysisDetail(USER_ID, ANALYSIS_ID))
				.willThrow(new BusinessException(ErrorCode.ANALYSIS_NOT_FOUND));

			mockMvc.perform(get(URL, ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isNotFound());
		}

		@Test
		@DisplayName("다른 유저의 analysis 조회 → 403 Forbidden")
		void getAnalysisDetail_forbidden() throws Exception {
			given(analysisService.getAnalysisDetail(USER_ID, ANALYSIS_ID))
				.willThrow(new BusinessException(ErrorCode.ANALYSIS_FORBIDDEN));

			mockMvc.perform(get(URL, ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isForbidden());
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. AI 콜백 — 분석 완료 처리 POST /analyses/{analysis_id}/complete
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("AI 콜백 — 분석 완료 처리")
	class CompleteAnalysis {

		private static final String URL = "/analyses/{analysis_id}/complete";

		@Test
		@DisplayName("SUCCEEDED 콜백 정상 처리 → 200 OK")
		void completeAnalysis_succeeded() throws Exception {
			String body = """
				{
				  "status": "SUCCEEDED",
				  "progress_pct": 100,
				  "result_json": {
				    "serve_speed": 185,
				    "accuracy": 0.91,
				    "pose_score": 78.5,
				    "feedback": ["팔꿈치 각도 양호", "토스 높이 조정 필요"]
				  }
				}
				""";
			willDoNothing().given(analysisService)
				.completeAnalysis(eq(VALID_KEY), eq(ANALYSIS_ID), any());

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.header("X-API-Key", VALID_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("분석 완료 처리 성공"));
		}

		@Test
		@DisplayName("FAILED 콜백 정상 처리 → 200 OK")
		void completeAnalysis_failed() throws Exception {
			String body = """
				{
				  "status": "FAILED",
				  "progress_pct": 45,
				  "error_message": "포즈 추정 모델 오류"
				}
				""";
			willDoNothing().given(analysisService)
				.completeAnalysis(eq(VALID_KEY), eq(ANALYSIS_ID), any());

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.header("X-API-Key", VALID_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("분석 완료 처리 성공"));
		}

		@Test
		@DisplayName("X-API-Key 헤더 누락 → 400 Bad Request")
		void completeAnalysis_missingApiKeyHeader() throws Exception {
			String body = """
				{
				  "status": "SUCCEEDED",
				  "progress_pct": 100,
				  "result_json": {}
				}
				""";

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());
		}

		@Test
		@DisplayName("잘못된 API Key → 401 Unauthorized")
		void completeAnalysis_invalidApiKey() throws Exception {
			String body = """
				{
				  "status": "SUCCEEDED",
				  "progress_pct": 100,
				  "result_json": {}
				}
				""";
			willThrow(new BusinessException(ErrorCode.INVALID_API_KEY))
				.given(analysisService).completeAnalysis(eq("wrong-key"), eq(ANALYSIS_ID), any());

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.header("X-API-Key", "wrong-key")
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isUnauthorized());
		}

		@Test
		@DisplayName("존재하지 않는 analysisId → 404 Not Found")
		void completeAnalysis_notFound() throws Exception {
			String body = """
				{
				  "status": "SUCCEEDED",
				  "progress_pct": 100,
				  "result_json": {}
				}
				""";
			willThrow(new BusinessException(ErrorCode.ANALYSIS_NOT_FOUND))
				.given(analysisService).completeAnalysis(eq(VALID_KEY), eq(ANALYSIS_ID), any());

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.header("X-API-Key", VALID_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isNotFound());
		}

		@Test
		@DisplayName("이미 완료된 분석 → 409 Conflict")
		void completeAnalysis_alreadyCompleted() throws Exception {
			String body = """
				{
				  "status": "SUCCEEDED",
				  "progress_pct": 100,
				  "result_json": {}
				}
				""";
			willThrow(new BusinessException(ErrorCode.ANALYSIS_ALREADY_COMPLETED))
				.given(analysisService).completeAnalysis(eq(VALID_KEY), eq(ANALYSIS_ID), any());

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.header("X-API-Key", VALID_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isConflict());
		}

		@Test
		@DisplayName("status 필드 누락 → 400 Bad Request")
		void completeAnalysis_missingStatus() throws Exception {
			String body = """
				{
				  "progress_pct": 100,
				  "result_json": {}
				}
				""";

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.header("X-API-Key", VALID_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());
		}

		@Test
		@DisplayName("progress_pct 범위 초과(101) → 400 Bad Request")
		void completeAnalysis_invalidProgressPct() throws Exception {
			String body = """
				{
				  "status": "SUCCEEDED",
				  "progress_pct": 101,
				  "result_json": {}
				}
				""";

			mockMvc.perform(post(URL, ANALYSIS_ID)
					.header("X-API-Key", VALID_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());
		}
	}
}