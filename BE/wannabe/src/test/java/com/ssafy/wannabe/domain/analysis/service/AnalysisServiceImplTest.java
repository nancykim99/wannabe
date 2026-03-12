package com.ssafy.wannabe.domain.analysis.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.dto.request.SubAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.request.TotalAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import com.ssafy.wannabe.domain.user.entity.User;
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

import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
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
	private SubAnalysisRepository subAnalysisRepository;

	@Mock
	private TotalAnalysisRepository totalAnalysisRepository;

	@Mock
	private S3PresignService s3PresignService;

	// users.id
	private static final UUID USER_ID           = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");
	// total_analyses.id
	private static final UUID TOTAL_ANALYSIS_ID = UUID.fromString("cccccccc-0000-0000-0000-000000000001");
	// sub_analyses.id
	private static final UUID SUB_ANALYSIS_ID   = UUID.fromString("dddddddd-0000-0000-0000-000000000001");

	private static final ObjectMapper objectMapper = new ObjectMapper();

	private User mockUser;
	private TotalAnalyses mockTotalAnalysis;
	private SubAnalyses mockSubAnalysis;

	@BeforeEach
	void setUp() throws Exception {
		mockUser = mock(User.class);
		given(mockUser.getId()).willReturn(USER_ID);

		mockTotalAnalysis = mock(TotalAnalyses.class);
		given(mockTotalAnalysis.getId()).willReturn(TOTAL_ANALYSIS_ID);
		given(mockTotalAnalysis.getUser()).willReturn(mockUser);

		mockSubAnalysis = mock(SubAnalyses.class);
		given(mockSubAnalysis.getId()).willReturn(SUB_ANALYSIS_ID);
		given(mockSubAnalysis.getTotalAnalysis()).willReturn(mockTotalAnalysis);
		given(mockSubAnalysis.getS3Bucket()).willReturn("sub");
		given(mockSubAnalysis.getS3Key()).willReturn("sub/cccc.../dddd.../clip.mp4");
		given(mockSubAnalysis.getBestWorst()).willReturn(BestWorst.BEST1);
		given(mockSubAnalysis.getResultJson()).willReturn(
			objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}")
		);
		given(mockSubAnalysis.getErrorMsg()).willReturn(null);
	}

	// ════════════════════════════════════════════════════════════════════════
	// 1. 클립 분석 상세 조회 (getSubAnalysisDetail)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 분석 상세 조회")
	class GetSubAnalysisDetail {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("SUCCEEDED 상태 → presignedUrl, resultJson 포함 응답")
			void getSubAnalysisDetail_succeeded() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(subAnalysisRepository.findByIdWithUser(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				given(s3PresignService.generateGetPresignedUrl("sub", "sub/cccc.../dddd.../clip.mp4"))
					.willReturn("http://minio/sub/clip.mp4?X-Amz-Signature=test");

				SubAnalysisDetailResponse response = analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID);

				assertThat(response.subAnalysisId()).isEqualTo(SUB_ANALYSIS_ID);
				assertThat(response.totalAnalysisId()).isEqualTo(TOTAL_ANALYSIS_ID);
				assertThat(response.status()).isEqualTo(AnalysisStatus.SUCCEEDED);
				assertThat(response.presignedUrl()).isEqualTo("http://minio/sub/clip.mp4?X-Amz-Signature=test");
				assertThat(response.resultJson().get("phase_scores").get("trophy").asInt()).isEqualTo(82);
				assertThat(response.errorMsg()).isNull();
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 subAnalysisId → SUB_ANALYSIS_NOT_FOUND")
			void getSubAnalysisDetail_notFound() {
				given(subAnalysisRepository.findByIdWithUser(SUB_ANALYSIS_ID))
					.willReturn(Optional.empty());

				assertThatThrownBy(() -> analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("다른 유저의 클립 분석 조회 → SUB_ANALYSIS_FORBIDDEN")
			void getSubAnalysisDetail_forbidden() {
				UUID otherUserId = UUID.randomUUID();
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(subAnalysisRepository.findByIdWithUser(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisDetail(otherUserId, SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_FORBIDDEN));
			}

			@Test
			@DisplayName("FAILED 상태 클립 조회 → SUB_ANALYSIS_NOT_SUCCEEDED")
			void getSubAnalysisDetail_failed() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(subAnalysisRepository.findByIdWithUser(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED));
			}

			@Test
			@DisplayName("PROCESSING 상태 클립 조회 → SUB_ANALYSIS_NOT_SUCCEEDED")
			void getSubAnalysisDetail_processing() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findByIdWithUser(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED));
			}

			@Test
			@DisplayName("QUEUED 상태 클립 조회 → SUB_ANALYSIS_NOT_SUCCEEDED")
			void getSubAnalysisDetail_queued() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.QUEUED);
				given(subAnalysisRepository.findByIdWithUser(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. 전체 분석 완료 처리 (completeTotalAnalysis)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("전체 분석 완료 처리")
	class CompleteTotalAnalysis {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("SUCCEEDED 요청 → succeed() 호출, MinIO 원본 영상 삭제 시도")
			void completeTotalAnalysis_succeeded() {
				// given
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(mockTotalAnalysis.getS3Bucket()).willReturn("total");                          // ← 추가
				given(mockTotalAnalysis.getS3Key()).willReturn(TOTAL_ANALYSIS_ID + "/my_swing.mp4"); // ← 추가
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				// when
				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				// then
				verify(mockTotalAnalysis).succeed();
				verify(mockTotalAnalysis, never()).fail(any());
				verify(s3PresignService).deleteObjectSilently("total", TOTAL_ANALYSIS_ID + "/my_swing.mp4");
			}

			@Test
			@DisplayName("FAILED 요청 → fail(errorMessage) 호출, MinIO 삭제 미수행")
			void completeTotalAnalysis_failed() {
				// given
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "AI 서버 내부 오류"
				);

				// when
				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				// then
				verify(mockTotalAnalysis).fail("AI 서버 내부 오류");
				verify(mockTotalAnalysis, never()).succeed();
				verify(s3PresignService, never()).deleteObjectSilently(any(), any());
			}

			@Test
			@DisplayName("MinIO 삭제 실패해도 정상 완료 처리 — deleteObjectSilently 는 예외를 던지지 않음")
			void completeTotalAnalysis_minioDeleteFails_doesNotThrow() {
				// given
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				doNothing().when(s3PresignService)
					.deleteObjectSilently(any(), any()); // 실패해도 void, 예외 없음

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				// when & then — 예외 없이 정상 완료
				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				verify(mockTotalAnalysis).succeed();
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 totalAnalysisId → TOTAL_ANALYSIS_NOT_FOUND")
			void completeTotalAnalysis_notFound() {
				// given
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.empty());

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

				verify(mockTotalAnalysis, never()).succeed();
				verify(mockTotalAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("이미 SUCCEEDED 상태 → ANALYSIS_ALREADY_COMPLETED")
			void completeTotalAnalysis_alreadySucceeded() {
				// given
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));

				verify(mockTotalAnalysis, never()).succeed();
				verify(s3PresignService, never()).deleteObjectSilently(any(), any());
			}

			@Test
			@DisplayName("이미 FAILED 상태 → ANALYSIS_ALREADY_COMPLETED")
			void completeTotalAnalysis_alreadyFailed() {
				// given
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "재시도"
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));

				verify(mockTotalAnalysis, never()).fail(any());
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 3. 클립 분석 완료 처리 (completeSubAnalysis)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 분석 완료 처리")
	class CompleteSubAnalysis {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("SUCCEEDED 요청 → succeed(resultJson) 호출")
			void completeSubAnalysis_succeeded() throws Exception {
				// given
				JsonNode resultJson = objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}");
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null
				);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				// when
				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

				// then
				verify(mockSubAnalysis).succeed(resultJson);
				verify(mockSubAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("FAILED 요청 → fail(errorMessage) 호출")
			void completeSubAnalysis_failed() {
				// given
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "AI 처리 중 오류"
				);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				// when
				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

				// then
				verify(mockSubAnalysis).fail("AI 처리 중 오류");
				verify(mockSubAnalysis, never()).succeed(any());
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 subAnalysisId → SUB_ANALYSIS_NOT_FOUND")
			void completeSubAnalysis_notFound() {
				// given
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.empty());
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, null, null
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("이미 SUCCEEDED 상태 → SUB_ANALYSIS_ALREADY_COMPLETED")
			void completeSubAnalysis_alreadySucceeded() throws Exception {
				// given
				JsonNode resultJson = objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}");
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_ALREADY_COMPLETED));
				verify(mockSubAnalysis, never()).succeed(any());
			}

			@Test
			@DisplayName("이미 FAILED 상태 → SUB_ANALYSIS_ALREADY_COMPLETED")
			void completeSubAnalysis_alreadyFailed() {
				// given
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "재시도"
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_ALREADY_COMPLETED));
				verify(mockSubAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("PROCESSING 아닌 상태 (QUEUED) → SUB_ANALYSIS_INVALID_STATE")
			void completeSubAnalysis_invalidState() throws Exception {
				// given
				JsonNode resultJson = objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}");
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.QUEUED);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_INVALID_STATE));
				verify(mockSubAnalysis, never()).succeed(any());
			}

			@Test
			@DisplayName("SUCCEEDED 요청인데 result_json 없음 → SUB_ANALYSIS_RESULT_REQUIRED")
			void completeSubAnalysis_resultJsonRequired() {
				// given
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, null, null
				);

				// when & then
				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_RESULT_REQUIRED));
				verify(mockSubAnalysis, never()).succeed(any());
			}
		}
	}
}