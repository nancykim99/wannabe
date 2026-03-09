package com.ssafy.wannabe.domain.analysis.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.Analyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.repository.AnalysisRepository;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.video.entity.Video;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;

import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.*;
import org.mockito.quality.Strictness;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)  // ← 추가
@DisplayName("AnalysisServiceImpl 단위 테스트")
class AnalysisServiceImplTest {

	@InjectMocks
	private AnalysisServiceImpl analysisService;

	@Mock
	private AnalysisRepository analysisRepository;

	@Mock
	private ObjectMapper objectMapper;

	private UUID userId;
	private UUID analysisId;
	private UUID videoId;
	private User mockUser;
	private Video mockVideo;
	private Analyses mockAnalysis;

	@BeforeEach
	void setUp() {
		userId     = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
		analysisId = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
		videoId    = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");

		mockUser = mock(User.class);
		given(mockUser.getId()).willReturn(userId);

		mockVideo = mock(Video.class);
		given(mockVideo.getId()).willReturn(videoId);

		mockAnalysis = mock(Analyses.class);
		given(mockAnalysis.getId()).willReturn(analysisId);
		given(mockAnalysis.getUser()).willReturn(mockUser);
		given(mockAnalysis.getVideo()).willReturn(mockVideo);
		given(mockAnalysis.getWannabe()).willReturn(null);
		given(mockAnalysis.getRetryCount()).willReturn(0);
		given(mockAnalysis.getProgressPct()).willReturn(null);
		given(mockAnalysis.getErrorMessage()).willReturn(null);
		given(mockAnalysis.getResultJson()).willReturn(null);
	}

	@Nested
	@DisplayName("정상 조회")
	class Success {

		@Test
		@DisplayName("QUEUED 상태 분석 조회 시 resultJson 은 null 반환")
		void getAnalysisDetail_queued() {
			given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.QUEUED);
			given(mockAnalysis.getProgressPct()).willReturn(0);
			given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

			AnalysisDetailResponse response = analysisService.getAnalysisDetail(userId, analysisId);

			assertThat(response.analysisId()).isEqualTo(analysisId);
			assertThat(response.userId()).isEqualTo(userId);
			assertThat(response.videoId()).isEqualTo(videoId);
			assertThat(response.wannabeId()).isNull();
			assertThat(response.status()).isEqualTo(AnalysisStatus.QUEUED);
			assertThat(response.resultJson()).isNull();
		}

		@Test
		@DisplayName("SUCCEEDED 상태 분석 조회 시 resultJson 파싱 후 반환")
		void getAnalysisDetail_succeeded() throws Exception {
			String rawJson = "{\"speed\":180}";
			var parsedNode = new ObjectMapper().readTree(rawJson);

			given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
			given(mockAnalysis.getProgressPct()).willReturn(100);
			given(mockAnalysis.getResultJson()).willReturn(rawJson);
			given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));
			given(objectMapper.readTree(rawJson)).willReturn(parsedNode);

			AnalysisDetailResponse response = analysisService.getAnalysisDetail(userId, analysisId);

			assertThat(response.status()).isEqualTo(AnalysisStatus.SUCCEEDED);
			assertThat(response.progressPct()).isEqualTo(100);
			assertThat(response.resultJson()).isNotNull();
			assertThat(response.resultJson().get("speed").asInt()).isEqualTo(180);
		}

		@Test
		@DisplayName("FAILED 상태 분석 조회 시 errorMessage 반환, resultJson 은 null")
		void getAnalysisDetail_failed() {
			given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
			given(mockAnalysis.getErrorMessage()).willReturn("AI 서버 오류");
			given(mockAnalysis.getRetryCount()).willReturn(1);
			given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

			AnalysisDetailResponse response = analysisService.getAnalysisDetail(userId, analysisId);

			assertThat(response.status()).isEqualTo(AnalysisStatus.FAILED);
			assertThat(response.errorMessage()).isEqualTo("AI 서버 오류");
			assertThat(response.retryCount()).isEqualTo(1);
			assertThat(response.resultJson()).isNull();
		}
	}

	@Nested
	@DisplayName("예외 케이스")
	class Failure {

		@Test
		@DisplayName("존재하지 않는 analysisId → ANALYSIS_NOT_FOUND")
		void getAnalysisDetail_notFound() {
			given(analysisRepository.findById(analysisId)).willReturn(Optional.empty());

			assertThatThrownBy(() -> analysisService.getAnalysisDetail(userId, analysisId))
				.isInstanceOf(BusinessException.class)
				.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
					.isEqualTo(ErrorCode.ANALYSIS_NOT_FOUND));
		}

		@Test
		@DisplayName("다른 유저의 analysis 조회 시 → ANALYSIS_FORBIDDEN")
		void getAnalysisDetail_forbidden() {
			UUID otherUserId = UUID.randomUUID();
			given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.QUEUED);
			given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

			assertThatThrownBy(() -> analysisService.getAnalysisDetail(otherUserId, analysisId))
				.isInstanceOf(BusinessException.class)
				.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
					.isEqualTo(ErrorCode.ANALYSIS_FORBIDDEN));
		}
	}
}