package com.ssafy.wannabe.domain.analysis.controller;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import org.junit.jupiter.api.DisplayName;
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

	@MockBean
	private AnalysisService analysisService;

	private static final String BASE_URL   = "/analyses/{analysis_id}";
	private static final UUID USER_ID      = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
	private static final UUID ANALYSIS_ID  = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
	private static final UUID VIDEO_ID     = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");

	@Test
	@DisplayName("정상 조회 → 200 OK, ApiResponse 래퍼 포함 응답")
	void getAnalysisDetail_success() throws Exception {
		AnalysisDetailResponse mockResponse = new AnalysisDetailResponse(
			ANALYSIS_ID, USER_ID, VIDEO_ID, null,
			AnalysisStatus.QUEUED, 0, 0, null, null,
			LocalDateTime.now(), LocalDateTime.now()
		);
		given(analysisService.getAnalysisDetail(USER_ID, ANALYSIS_ID)).willReturn(mockResponse);

		mockMvc.perform(get(BASE_URL, ANALYSIS_ID)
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
		mockMvc.perform(get(BASE_URL, ANALYSIS_ID))
			.andDo(print())
			.andExpect(status().isBadRequest());
	}

	@Test
	@DisplayName("존재하지 않는 analysisId → 404 Not Found")
	void getAnalysisDetail_notFound() throws Exception {
		given(analysisService.getAnalysisDetail(USER_ID, ANALYSIS_ID))
			.willThrow(new BusinessException(ErrorCode.ANALYSIS_NOT_FOUND));

		mockMvc.perform(get(BASE_URL, ANALYSIS_ID)
				.header("X-User-Id", USER_ID.toString()))
			.andDo(print())
			.andExpect(status().isNotFound());
	}

	@Test
	@DisplayName("다른 유저의 analysis 조회 → 403 Forbidden")
	void getAnalysisDetail_forbidden() throws Exception {
		given(analysisService.getAnalysisDetail(USER_ID, ANALYSIS_ID))
			.willThrow(new BusinessException(ErrorCode.ANALYSIS_FORBIDDEN));

		mockMvc.perform(get(BASE_URL, ANALYSIS_ID)
				.header("X-User-Id", USER_ID.toString()))
			.andDo(print())
			.andExpect(status().isForbidden());
	}
}