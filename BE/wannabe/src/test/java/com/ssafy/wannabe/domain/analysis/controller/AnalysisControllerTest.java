package com.ssafy.wannabe.domain.analysis.controller;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.jwt.JwtService;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisListItemResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisListItemResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;

@WebMvcTest(AnalysisController.class)
@MockBean(JpaMetamodelMappingContext.class)
@TestPropertySource(properties = "ai.api-key=test-ai-key")
@DisplayName("AnalysisController 슬라이스 테스트")
class AnalysisControllerTest {

	@Autowired
	private MockMvc mockMvc;

	@Autowired
	private ObjectMapper objectMapper;

	@MockBean
	private JwtService jwtService;

	@MockBean
	private AnalysisService analysisService;

	private static final String VALID_AI_KEY = "test-ai-key";
	private static final String INVALID_AI_KEY = "wrong-key";
	// users.id
	private static final UUID USER_ID = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");
	// total_analyses.id
	private static final UUID TOTAL_ANALYSIS_ID = UUID.fromString("cccccccc-0000-0000-0000-000000000001");
	// sub_analyses.id
	private static final UUID SUB_ANALYSIS_ID = UUID.fromString("dddddddd-0000-0000-0000-000000000001");

	@Nested
	@DisplayName("전체 분석 목록 조회")
	class GetTotalAnalyses {

		private static final String URL = "/analyses";
		private static final UUID WANNABE_ID = UUID.fromString("bbbbbbbb-0000-0000-0000-000000000001");

		@Test
		@WithMockUser
		@DisplayName("기본 파라미터로 조회 시 200 OK")
		void getTotalAnalyses_successDefault() throws Exception {
			TotalAnalysisListResponse response = TotalAnalysisListResponse.of(
				List.of(new TotalAnalysisListItemResponse(
					TOTAL_ANALYSIS_ID,
					"Carlos Alcaraz",
					WANNABE_ID,
					"analysis-name",
					AnalysisStatus.SUCCEEDED,
					100,
					LocalDateTime.of(2026, 3, 11, 12, 0, 0)
				)),
				1
			);

			given(analysisService.getTotalAnalyses(USER_ID, 0, 20, null)).willReturn(response);

			mockMvc.perform(get(URL)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("분석 목록 조회 성공"))
				.andExpect(jsonPath("$.data.total_elements").value(1))
				.andExpect(jsonPath("$.data.content[0].total_analysis_id").value(TOTAL_ANALYSIS_ID.toString()))
				.andExpect(jsonPath("$.data.content[0].wannabe_name").value("Carlos Alcaraz"))
				.andExpect(jsonPath("$.data.content[0].wannabe_id").value(WANNABE_ID.toString()))
				.andExpect(jsonPath("$.data.content[0].analysis_name").value("analysis-name"))
				.andExpect(jsonPath("$.data.content[0].status").value("SUCCEEDED"))
				.andExpect(jsonPath("$.data.content[0].progress_pct").value(100))
				.andExpect(jsonPath("$.data.content[0].created_at").exists());
		}

		@Test
		@WithMockUser
		@DisplayName("status 필터가 있으면 서비스로 전달된다")
		void getTotalAnalyses_withStatus() throws Exception {
			TotalAnalysisListResponse response = TotalAnalysisListResponse.of(
				List.<TotalAnalysisListItemResponse>of(), 0);
			given(analysisService.getTotalAnalyses(USER_ID, 1, 10, AnalysisStatus.PROCESSING)).willReturn(response);

			mockMvc.perform(get(URL)
					.header("X-User-Id", USER_ID.toString())
					.param("page", "1")
					.param("size", "10")
					.param("status", "PROCESSING"))
				.andDo(print())
				.andExpect(status().isOk());

			then(analysisService).should().getTotalAnalyses(USER_ID, 1, 10, AnalysisStatus.PROCESSING);
		}

		@Test
		@WithMockUser
		@DisplayName("status 값이 허용 범위를 벗어나면 400")
		void getTotalAnalyses_invalidStatus() throws Exception {
			mockMvc.perform(get(URL)
					.header("X-User-Id", USER_ID.toString())
					.param("status", "QUEUED"))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));

			verify(analysisService, never()).getTotalAnalyses(any(), anyInt(), anyInt(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("X-User-Id 누락 시 400")
		void getTotalAnalyses_missingHeader() throws Exception {
			mockMvc.perform(get(URL))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));

			verify(analysisService, never()).getTotalAnalyses(any(), anyInt(), anyInt(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("X-User-Id 형식 오류 시 400")
		void getTotalAnalyses_invalidHeader() throws Exception {
			mockMvc.perform(get(URL)
					.header("X-User-Id", "not-a-uuid"))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));

			verify(analysisService, never()).getTotalAnalyses(any(), anyInt(), anyInt(), any());
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// [추가] 클립 목록 조회 GET /analyses/{total_analysis_id}/sub-analyses
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 목록 조회 (BEST/WORST)")
	class GetSubAnalysesList {

		private static final String URL = "/analyses/{total_analysis_id}/sub-analyses";
		private static final UUID SUB_ANALYSIS_ID_2 = UUID.fromString("dddddddd-0000-0000-0000-000000000002");

		@Test
		@WithMockUser
		@DisplayName("정상 조회 시 200 OK, BEST/WORST 클립 목록 반환")
		void getSubAnalysesList_success() throws Exception {
			SubAnalysisListResponse response = new SubAnalysisListResponse(
				TOTAL_ANALYSIS_ID,
				"Carlos Alcaraz",
				AnalysisStatus.SUCCEEDED,
				List.of(
					new SubAnalysisListItemResponse(SUB_ANALYSIS_ID, BestWorst.BEST1, AnalysisStatus.SUCCEEDED),
					new SubAnalysisListItemResponse(SUB_ANALYSIS_ID_2, BestWorst.WORST1, AnalysisStatus.SUCCEEDED)
				)
			);

			given(analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID)).willReturn(response);

			mockMvc.perform(get(URL, TOTAL_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("클립 목록 조회 성공"))
				.andExpect(jsonPath("$.data.total_analysis_id").value(TOTAL_ANALYSIS_ID.toString()))
				.andExpect(jsonPath("$.data.wannabe_name").value("Carlos Alcaraz"))
				.andExpect(jsonPath("$.data.status").value("SUCCEEDED"))
				.andExpect(jsonPath("$.data.sub_analyses").isArray())
				.andExpect(jsonPath("$.data.sub_analyses.length()").value(2))
				.andExpect(jsonPath("$.data.sub_analyses[0].sub_analysis_id").value(SUB_ANALYSIS_ID.toString()))
				.andExpect(jsonPath("$.data.sub_analyses[0].best_worst").value("BEST1"))
				.andExpect(jsonPath("$.data.sub_analyses[0].status").value("SUCCEEDED"))
				.andExpect(jsonPath("$.data.sub_analyses[1].sub_analysis_id").value(SUB_ANALYSIS_ID_2.toString()))
				.andExpect(jsonPath("$.data.sub_analyses[1].best_worst").value("WORST1"));
		}

		@Test
		@WithMockUser
		@DisplayName("BEST/WORST 클립이 없으면 빈 배열 반환")
		void getSubAnalysesList_emptyList() throws Exception {
			SubAnalysisListResponse response = new SubAnalysisListResponse(
				TOTAL_ANALYSIS_ID,
				"Carlos Alcaraz",
				AnalysisStatus.PROCESSING,
				List.<SubAnalysisListItemResponse>of()
			);

			given(analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID)).willReturn(response);

			mockMvc.perform(get(URL, TOTAL_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.data.sub_analyses").isArray())
				.andExpect(jsonPath("$.data.sub_analyses.length()").value(0));
		}

		@Test
		@WithMockUser
		@DisplayName("X-User-Id 헤더 누락 → 400 Bad Request")
		void getSubAnalysesList_missingHeader() throws Exception {
			mockMvc.perform(get(URL, TOTAL_ANALYSIS_ID))
				.andDo(print())
				.andExpect(status().isBadRequest());

			verify(analysisService, never()).getSubAnalysesList(any(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("존재하지 않는 totalAnalysisId → 404 Not Found")
		void getSubAnalysesList_notFound() throws Exception {
			given(analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID))
				.willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

			mockMvc.perform(get(URL, TOTAL_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isNotFound());
		}

		@Test
		@WithMockUser
		@DisplayName("다른 유저의 분석 조회 → 403 Forbidden")
		void getSubAnalysesList_forbidden() throws Exception {
			given(analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID))
				.willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_FORBIDDEN));

			mockMvc.perform(get(URL, TOTAL_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isForbidden());
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 1. 클립 분석 상세 조회 GET /analyses/sub-analyses/{sub_analysis_id}
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 분석 상세 조회")
	class GetSubAnalysisDetail {

		private static final String URL = "/analyses/sub-analyses/{sub_analysis_id}";

		@Test
		@WithMockUser
		@DisplayName("SUCCEEDED 상태 → 200 OK, presignedUrl 포함 응답")
		void getSubAnalysisDetail_success() throws Exception {
			SubAnalysisDetailResponse mockResponse = new SubAnalysisDetailResponse(
				SUB_ANALYSIS_ID,
				TOTAL_ANALYSIS_ID,
				BestWorst.BEST1,
				AnalysisStatus.SUCCEEDED,
				"http://minio/sub/clip_best1.mp4?X-Amz-Signature=test",
				objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}"),
				null,
				LocalDateTime.now(),
				LocalDateTime.now()
			);
			given(analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
				.willReturn(mockResponse);

			mockMvc.perform(get(URL, SUB_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("클립 분석 상세 조회 성공"))
				.andExpect(jsonPath("$.data.subAnalysisId").value(SUB_ANALYSIS_ID.toString()))
				.andExpect(jsonPath("$.data.totalAnalysisId").value(TOTAL_ANALYSIS_ID.toString()))
				.andExpect(jsonPath("$.data.status").value("SUCCEEDED"))
				.andExpect(jsonPath("$.data.presignedUrl").exists())
				.andExpect(jsonPath("$.data.errorMsg").doesNotExist());
		}

		@Test
		@WithMockUser
		@DisplayName("X-User-Id 헤더 누락 → 400 Bad Request")
		void getSubAnalysisDetail_missingHeader() throws Exception {
			mockMvc.perform(get(URL, SUB_ANALYSIS_ID))
				.andDo(print())
				.andExpect(status().isBadRequest());
		}

		@Test
		@WithMockUser
		@DisplayName("존재하지 않는 subAnalysisId → 404 Not Found")
		void getSubAnalysisDetail_notFound() throws Exception {
			given(analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
				.willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

			mockMvc.perform(get(URL, SUB_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isNotFound());
		}

		@Test
		@WithMockUser
		@DisplayName("다른 유저의 클립 분석 조회 → 403 Forbidden")
		void getSubAnalysisDetail_forbidden() throws Exception {
			given(analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
				.willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_FORBIDDEN));

			mockMvc.perform(get(URL, SUB_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isForbidden());
		}

		@Test
		@WithMockUser
		@DisplayName("SUCCEEDED 아닌 상태 클립 조회 → 422 Unprocessable Entity")
		void getSubAnalysisDetail_notSucceeded() throws Exception {
			given(analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
				.willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED));

			mockMvc.perform(get(URL, SUB_ANALYSIS_ID)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isUnprocessableEntity());
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. 전체 분석 완료 통보 POST /analyses/total/{total_analysis_id}/complete
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("전체 분석 완료 통보")
	class CompleteTotalAnalysis {

		private static final String URL = "/analyses/total/{total_analysis_id}/complete";

		// ── 정상 케이스 ──────────────────────────────────────────────────────

		@Test
		@WithMockUser
		@DisplayName("SUCCEEDED 요청 → 200 OK")
		void completeTotalAnalysis_succeeded() throws Exception {
			willDoNothing().given(analysisService)
				.completeTotalAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"progress_pct", 100
			));

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("분석 완료 처리 성공"))
				.andExpect(jsonPath("$.data").isEmpty());
		}

		@Test
		@WithMockUser
		@DisplayName("FAILED 요청 → 200 OK")
		void completeTotalAnalysis_failed() throws Exception {
			willDoNothing().given(analysisService)
				.completeTotalAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "FAILED",
				"error_message", "AI 서버 내부 오류"
			));

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200));
		}

		// ── 인증 실패 ─────────────────────────────────────────────────────────

		@Test
		@WithMockUser
		@DisplayName("X-AI-Key 헤더 누락 → 400 Bad Request")
		void completeTotalAnalysis_missingAiKeyHeader() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"progress_pct", 100
			));

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());

			verify(analysisService, never()).completeTotalAnalysis(any(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("X-AI-Key 값 불일치 → 401 Unauthorized")
		void completeTotalAnalysis_invalidAiKey() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"progress_pct", 100
			));

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", INVALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isUnauthorized());

			verify(analysisService, never()).completeTotalAnalysis(any(), any());
		}

		// ── 요청 유효성 실패 ──────────────────────────────────────────────────

		@Test
		@WithMockUser
		@DisplayName("status 필드 누락 → 400 Bad Request")
		void completeTotalAnalysis_missingStatus() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"progress_pct", 100
			));

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());

			verify(analysisService, never()).completeTotalAnalysis(any(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("status 에 유효하지 않은 값 → 400 Bad Request")
		void completeTotalAnalysis_invalidStatusValue() throws Exception {
			String body = "{\"status\": \"INVALID_STATUS\", \"progress_pct\": 100}";

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());

			verify(analysisService, never()).completeTotalAnalysis(any(), any());
		}

		// ── 서비스 예외 ───────────────────────────────────────────────────────

		@Test
		@WithMockUser
		@DisplayName("존재하지 않는 totalAnalysisId → 404 Not Found")
		void completeTotalAnalysis_notFound() throws Exception {
			willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND))
				.given(analysisService).completeTotalAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"progress_pct", 100
			));

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isNotFound());
		}

		@Test
		@WithMockUser
		@DisplayName("이미 완료된 분석 (SUCCEEDED/FAILED) → 409 Conflict")
		void completeTotalAnalysis_alreadyCompleted() throws Exception {
			willThrow(new BusinessException(ErrorCode.ANALYSIS_ALREADY_COMPLETED))
				.given(analysisService).completeTotalAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"progress_pct", 100
			));

			mockMvc.perform(post(URL, TOTAL_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isConflict());
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 3. 클립 분석 완료 통보 POST /analyses/sub/{sub_analysis_id}/complete
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 분석 완료 통보")
	class CompleteSubAnalysis {

		private static final String URL = "/analyses/sub/{sub_analysis_id}/complete";

		@Test
		@WithMockUser
		@DisplayName("SUCCEEDED 요청 → 200 OK")
		void completeSubAnalysis_succeeded() throws Exception {
			willDoNothing().given(analysisService)
				.completeSubAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"result_json", Map.of("phase_scores", Map.of("trophy", 82))
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.message").value("클립 분석 결과가 저장되었습니다."))
				.andExpect(jsonPath("$.data").isEmpty());
		}

		@Test
		@WithMockUser
		@DisplayName("FAILED 요청 → 200 OK")
		void completeSubAnalysis_failed() throws Exception {
			willDoNothing().given(analysisService)
				.completeSubAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "FAILED",
				"error_message", "AI 처리 중 오류"
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200));
		}

		@Test
		@WithMockUser
		@DisplayName("X-AI-Key 헤더 누락 → 400 Bad Request")
		void completeSubAnalysis_missingAiKeyHeader() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"result_json", Map.of("phase_scores", Map.of("trophy", 82))
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());

			verify(analysisService, never()).completeSubAnalysis(any(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("X-AI-Key 값 불일치 → 401 Unauthorized")
		void completeSubAnalysis_invalidAiKey() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"result_json", Map.of("phase_scores", Map.of("trophy", 82))
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", INVALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isUnauthorized());

			verify(analysisService, never()).completeSubAnalysis(any(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("status 필드 누락 → 400 Bad Request")
		void completeSubAnalysis_missingStatus() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"result_json", Map.of("phase_scores", Map.of("trophy", 82))
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest());

			verify(analysisService, never()).completeSubAnalysis(any(), any());
		}

		@Test
		@WithMockUser
		@DisplayName("존재하지 않는 subAnalysisId → 404 Not Found")
		void completeSubAnalysis_notFound() throws Exception {
			willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND))
				.given(analysisService).completeSubAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"result_json", Map.of("phase_scores", Map.of("trophy", 82))
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isNotFound());
		}

		@Test
		@WithMockUser
		@DisplayName("이미 완료된 클립 분석 → 409 Conflict")
		void completeSubAnalysis_alreadyCompleted() throws Exception {
			willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_ALREADY_COMPLETED))
				.given(analysisService).completeSubAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"result_json", Map.of("phase_scores", Map.of("trophy", 82))
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isConflict());
		}

		@Test
		@WithMockUser
		@DisplayName("PROCESSING 아닌 상태 → 409 Conflict")
		void completeSubAnalysis_invalidState() throws Exception {
			willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_INVALID_STATE))
				.given(analysisService).completeSubAnalysis(any(UUID.class), any());

			String body = objectMapper.writeValueAsString(Map.of(
				"status", "SUCCEEDED",
				"result_json", Map.of("phase_scores", Map.of("trophy", 82))
			));

			mockMvc.perform(post(URL, SUB_ANALYSIS_ID)
					.with(csrf())
					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isConflict());
		}
	}
}