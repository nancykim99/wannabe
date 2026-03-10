package com.ssafy.wannabe.domain.analysis.service;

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
import org.mockito.quality.Strictness;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
@DisplayName("AnalysisServiceImpl 단위 테스트")
class AnalysisServiceImplTest {

	@InjectMocks
	private AnalysisServiceImpl analysisService;

	@Mock
	private AnalysisRepository analysisRepository;

	@Mock
	private ObjectMapper objectMapper;

	private static final String VALID_API_KEY = "test-api-key";

	private UUID userId;
	private UUID analysisId;
	private UUID videoId;
	private User mockUser;
	private Video mockVideo;
	private Analyses mockAnalysis;

	@BeforeEach
	void setUp() throws Exception {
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

		// @Value 필드 직접 주입
		ReflectionTestUtils.setField(analysisService, "validApiKey", VALID_API_KEY);

		// ObjectMapper 기본 직렬화 stub
		given(objectMapper.writeValueAsString(any(JsonNode.class))).willReturn("{\"serve_speed\":185}");
	}

	// ════════════════════════════════════════════════════════════════════════
	// 1. 분석 상세 조회 (getAnalysisDetail)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("분석 상세 조회")
	class GetAnalysisDetail {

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

	// ════════════════════════════════════════════════════════════════════════
	// 2. AI 콜백 — 분석 완료 처리 (completeAnalysis)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("AI 콜백 — 분석 완료 처리")
	class CompleteAnalysis {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("SUCCEEDED 콜백 — result_json 있으면 정상 처리")
			void completeAnalysis_succeeded() throws Exception {
				JsonNode resultJson = new ObjectMapper().readTree("{\"serve_speed\":185}");
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, resultJson, null
				);
				given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

				assertThatCode(() -> analysisService.completeAnalysis(VALID_API_KEY, analysisId, request))
					.doesNotThrowAnyException();

				verify(mockAnalysis).succeed("{\"serve_speed\":185}");
			}

			@Test
			@DisplayName("FAILED 콜백 — error_message 있으면 정상 처리")
			void completeAnalysis_failed() {
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.FAILED, 45, null, "포즈 추정 모델 오류"
				);
				given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

				assertThatCode(() -> analysisService.completeAnalysis(VALID_API_KEY, analysisId, request))
					.doesNotThrowAnyException();

				verify(mockAnalysis).fail("포즈 추정 모델 오류");
			}

			@Test
			@DisplayName("FAILED 콜백 — error_message 없어도(null) 정상 처리")
			void completeAnalysis_failed_withoutMessage() {
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.FAILED, null, null, null
				);
				given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

				assertThatCode(() -> analysisService.completeAnalysis(VALID_API_KEY, analysisId, request))
					.doesNotThrowAnyException();

				verify(mockAnalysis).fail(null);
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("잘못된 API Key → INVALID_API_KEY (DB 조회 없음)")
			void completeAnalysis_invalidApiKey() {
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, mock(JsonNode.class), null
				);

				assertThatThrownBy(() -> analysisService.completeAnalysis("wrong-key", analysisId, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.INVALID_API_KEY));

				// API Key 실패 시 DB 조회 아예 안 해야 함
				verifyNoInteractions(analysisRepository);
			}

			@Test
			@DisplayName("존재하지 않는 analysisId → ANALYSIS_NOT_FOUND")
			void completeAnalysis_notFound() {
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, mock(JsonNode.class), null
				);
				given(analysisRepository.findById(analysisId)).willReturn(Optional.empty());

				assertThatThrownBy(() -> analysisService.completeAnalysis(VALID_API_KEY, analysisId, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("이미 SUCCEEDED 상태 → ANALYSIS_ALREADY_COMPLETED")
			void completeAnalysis_alreadySucceeded() {
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, mock(JsonNode.class), null
				);
				given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

				assertThatThrownBy(() -> analysisService.completeAnalysis(VALID_API_KEY, analysisId, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));
			}

			@Test
			@DisplayName("이미 FAILED 상태 → ANALYSIS_ALREADY_COMPLETED")
			void completeAnalysis_alreadyFailed() {
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.FAILED, 50, null, "재시도 오류"
				);
				given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

				assertThatThrownBy(() -> analysisService.completeAnalysis(VALID_API_KEY, analysisId, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));
			}

			@Test
			@DisplayName("SUCCEEDED 인데 result_json null → ANALYSIS_RESULT_REQUIRED")
			void completeAnalysis_succeededWithoutResultJson() {
				AiCallbackRequest request = new AiCallbackRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null, null
				);
				given(mockAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(analysisRepository.findById(analysisId)).willReturn(Optional.of(mockAnalysis));

				assertThatThrownBy(() -> analysisService.completeAnalysis(VALID_API_KEY, analysisId, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_RESULT_REQUIRED));
			}
		}
	}
}