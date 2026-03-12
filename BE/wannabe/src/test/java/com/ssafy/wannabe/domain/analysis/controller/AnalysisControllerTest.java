package com.ssafy.wannabe.domain.analysis.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDateTime;
import java.util.UUID;

import static org.mockito.BDDMockito.given;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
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

	// users.id
	private static final UUID USER_ID          = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");
	// total_analyses.id
	private static final UUID TOTAL_ANALYSIS_ID = UUID.fromString("cccccccc-0000-0000-0000-000000000001");
	// sub_analyses.id
	private static final UUID SUB_ANALYSIS_ID  = UUID.fromString("dddddddd-0000-0000-0000-000000000001");

	// ════════════════════════════════════════════════════════════════════════
	// 1. 클립 분석 상세 조회 GET /analyses/sub-analyses/{sub_analysis_id}
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 분석 상세 조회")
	class GetSubAnalysisDetail {

		private static final String URL = "/analyses/sub-analyses/{sub_analysis_id}";

		@Test
		@DisplayName("SUCCEEDED 상태 → 200 OK, presignedUrl 포함 응답")
		void getSubAnalysisDetail_success() throws Exception {
			SubAnalysisDetailResponse mockResponse = new SubAnalysisDetailResponse(
				SUB_ANALYSIS_ID,
				TOTAL_ANALYSIS_ID,
				BestWorst.BEST1,
				AnalysisStatus.SUCCEEDED,
				"http://minio/sub/clip_best1.mp4?X-Amz-Signature=test",
				"{\"phase_scores\":{\"trophy\":82}}",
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
		@DisplayName("X-User-Id 헤더 누락 → 400 Bad Request")
		void getSubAnalysisDetail_missingHeader() throws Exception {
			mockMvc.perform(get(URL, SUB_ANALYSIS_ID))
				.andDo(print())
				.andExpect(status().isBadRequest());
		}

		@Test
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
}