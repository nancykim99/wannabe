package com.ssafy.wannabe.domain.analysis.service;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.BDDMockito.*;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.dto.request.SubAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.request.TotalAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.service.UserService;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Handedness;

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
	private UserService userService;

	@Mock
	private S3PresignService s3PresignService;

	private static final UUID USER_ID          = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");
	private static final UUID WANNABE_ID        = UUID.fromString("bbbbbbbb-0000-0000-0000-000000000001");
	private static final UUID TOTAL_ANALYSIS_ID = UUID.fromString("cccccccc-0000-0000-0000-000000000001");
	private static final UUID SUB_ANALYSIS_ID   = UUID.fromString("dddddddd-0000-0000-0000-000000000001");
	private static final String TOTAL_S3_KEY    = TOTAL_ANALYSIS_ID + "/serve.mp4";
	private static final String SUB_S3_KEY      = SUB_ANALYSIS_ID   + "/clip_best1.mp4";

	private static final ObjectMapper objectMapper = new ObjectMapper();

	private User        mockUser;
	private Wannabe     mockWannabe;
	private TotalAnalyses mockTotalAnalysis;
	private SubAnalyses   mockSubAnalysis;

	@BeforeEach
	void setUp() throws Exception {
		mockUser = mock(User.class);
		given(mockUser.getId()).willReturn(USER_ID);

		mockWannabe = mock(Wannabe.class);
		given(mockWannabe.getId()).willReturn(WANNABE_ID);
		given(mockWannabe.getName()).willReturn("Carlos Alcaraz");
		given(mockWannabe.getHandedness()).willReturn(Handedness.RIGHT);

		mockTotalAnalysis = mock(TotalAnalyses.class);
		given(mockTotalAnalysis.getId()).willReturn(TOTAL_ANALYSIS_ID);
		given(mockTotalAnalysis.getUser()).willReturn(mockUser);
		given(mockTotalAnalysis.getWannabe()).willReturn(mockWannabe);
		given(mockTotalAnalysis.getS3Bucket()).willReturn("total");
		given(mockTotalAnalysis.getS3Key()).willReturn(TOTAL_S3_KEY);
		given(mockTotalAnalysis.getAnalysisName()).willReturn("analysis-name");
		given(mockTotalAnalysis.getProgressPct()).willReturn(100);
		given(mockTotalAnalysis.getCreatedAt()).willReturn(LocalDateTime.of(2026, 3, 11, 12, 0, 0));
		given(mockTotalAnalysis.getPlayerInfo()).willReturn(
			objectMapper.readTree("{\"serve_start_time\": 1.23, \"player_index\": 0}")
		);

		mockSubAnalysis = mock(SubAnalyses.class);
		given(mockSubAnalysis.getId()).willReturn(SUB_ANALYSIS_ID);
		given(mockSubAnalysis.getTotalAnalysis()).willReturn(mockTotalAnalysis);
		given(mockSubAnalysis.getS3Bucket()).willReturn("sub");
		given(mockSubAnalysis.getS3Key()).willReturn(SUB_S3_KEY);
		given(mockSubAnalysis.getBestWorst()).willReturn(BestWorst.BEST1);
		given(mockSubAnalysis.getResultJson()).willReturn(
			objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}")
		);
		given(mockSubAnalysis.getErrorMsg()).willReturn(null);
		given(mockSubAnalysis.getTotalScore()).willReturn(null);
	}

	// ════════════════════════════════════════════════════════════════════════
	// 0. 전체 분석 목록 조회 (getTotalAnalyses)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("전체 분석 목록 조회")
	class GetTotalAnalyses {

		@Test
		@DisplayName("status 없이 조회하면 user 검증 후 목록을 반환한다")
		void getTotalAnalyses_withoutStatus() {
			Page<TotalAnalyses> page = new PageImpl<>(List.of(mockTotalAnalysis));
			given(totalAnalysisRepository.findAllByUserId(eq(USER_ID), any(Pageable.class))).willReturn(page);
			willDoNothing().given(userService).validateUserExists(USER_ID);

			TotalAnalysisListResponse response = analysisService.getTotalAnalyses(USER_ID, 0, 20, null);

			assertThat(response.totalElements()).isEqualTo(1);
			assertThat(response.content()).hasSize(1);
			assertThat(response.content().get(0).totalAnalysisId()).isEqualTo(TOTAL_ANALYSIS_ID);
			assertThat(response.content().get(0).wannabeId()).isEqualTo(WANNABE_ID);
			assertThat(response.content().get(0).wannabeName()).isEqualTo("Carlos Alcaraz");
			assertThat(response.content().get(0).analysisName()).isEqualTo("analysis-name");
			assertThat(response.content().get(0).progressPct()).isEqualTo(100);

			ArgumentCaptor<Pageable> pageableCaptor = ArgumentCaptor.forClass(Pageable.class);
			then(userService).should().validateUserExists(USER_ID);
			then(totalAnalysisRepository).should().findAllByUserId(eq(USER_ID), pageableCaptor.capture());
			then(totalAnalysisRepository).should(never()).findAllByUserIdAndStatus(any(), any(), any(Pageable.class));

			Pageable pageable = pageableCaptor.getValue();
			assertThat(pageable.getPageNumber()).isEqualTo(0);
			assertThat(pageable.getPageSize()).isEqualTo(20);
			assertThat(pageable.getSort().getOrderFor("createdAt")).isNotNull();
			assertThat(pageable.getSort().getOrderFor("createdAt").getDirection()).isEqualTo(Sort.Direction.DESC);
		}

		@Test
		@DisplayName("status가 있으면 상태 필터 조회를 수행한다")
		void getTotalAnalyses_withStatus() {
			Page<TotalAnalyses> page = new PageImpl<>(List.of(mockTotalAnalysis));
			given(totalAnalysisRepository.findAllByUserIdAndStatus(
				eq(USER_ID), eq(AnalysisStatus.PROCESSING), any(Pageable.class))).willReturn(page);
			willDoNothing().given(userService).validateUserExists(USER_ID);

			analysisService.getTotalAnalyses(USER_ID, 1, 10, AnalysisStatus.PROCESSING);

			then(userService).should().validateUserExists(USER_ID);
			then(totalAnalysisRepository).should().findAllByUserIdAndStatus(
				eq(USER_ID), eq(AnalysisStatus.PROCESSING), any(Pageable.class));
			then(totalAnalysisRepository).should(never()).findAllByUserId(eq(USER_ID), any(Pageable.class));
		}

		@Test
		@DisplayName("빈 결과도 totalElements=0 으로 정상 반환한다")
		void getTotalAnalyses_emptyResult() {
			Page<TotalAnalyses> emptyPage = new PageImpl<>(List.of());
			given(totalAnalysisRepository.findAllByUserId(eq(USER_ID), any(Pageable.class))).willReturn(emptyPage);
			willDoNothing().given(userService).validateUserExists(USER_ID);

			TotalAnalysisListResponse response = analysisService.getTotalAnalyses(USER_ID, 0, 20, null);

			assertThat(response.totalElements()).isEqualTo(0);
			assertThat(response.content()).isEmpty();
		}

		@Test
		@DisplayName("page 음수이면 INVALID_INPUT 예외를 던진다")
		void getTotalAnalyses_negativePage() {
			assertThatThrownBy(() -> analysisService.getTotalAnalyses(USER_ID, -1, 20, null))
				.isInstanceOf(BusinessException.class)
				.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
					.isEqualTo(ErrorCode.INVALID_INPUT));

			then(userService).shouldHaveNoInteractions();
		}

		@Test
		@DisplayName("size 0이면 INVALID_INPUT 예외를 던진다")
		void getTotalAnalyses_zeroSize() {
			assertThatThrownBy(() -> analysisService.getTotalAnalyses(USER_ID, 0, 0, null))
				.isInstanceOf(BusinessException.class)
				.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
					.isEqualTo(ErrorCode.INVALID_INPUT));

			then(userService).shouldHaveNoInteractions();
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 1. 클립 목록 조회 (getSubAnalysesList)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 목록 조회 (BEST/WORST)")
	class GetSubAnalysesList {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("소유자 요청 + BEST/WORST sub 목록 반환")
			void getSubAnalysesList_success() {
				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(subAnalysisRepository.findAllByTotalAnalysisIdAndBestWorstNot(
					TOTAL_ANALYSIS_ID, BestWorst.NORMAL))
					.willReturn(List.of(mockSubAnalysis));

				SubAnalysisListResponse response =
					analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID);

				assertThat(response).isNotNull();
				then(subAnalysisRepository).should()
					.findAllByTotalAnalysisIdAndBestWorstNot(TOTAL_ANALYSIS_ID, BestWorst.NORMAL);
			}

			@Test
			@DisplayName("BEST/WORST sub가 없으면 빈 목록 반환")
			void getSubAnalysesList_emptySubList() {
				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(subAnalysisRepository.findAllByTotalAnalysisIdAndBestWorstNot(
					TOTAL_ANALYSIS_ID, BestWorst.NORMAL))
					.willReturn(List.of());

				SubAnalysisListResponse response =
					analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID);

				assertThat(response).isNotNull();
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 totalAnalysisId → TOTAL_ANALYSIS_NOT_FOUND")
			void getSubAnalysesList_totalNotFound() {
				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.empty());

				assertThatThrownBy(() ->
					analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

				then(subAnalysisRepository).shouldHaveNoInteractions();
			}

			@Test
			@DisplayName("다른 유저의 전체 분석 → TOTAL_ANALYSIS_FORBIDDEN")
			void getSubAnalysesList_forbidden() {
				UUID otherUserId = UUID.randomUUID();
				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() ->
					analysisService.getSubAnalysesList(otherUserId, TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_FORBIDDEN));

				then(subAnalysisRepository).shouldHaveNoInteractions();
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. 클립 분석 상세 조회 (getSubAnalysisDetail)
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
				given(s3PresignService.generateGetPresignedUrl("sub", SUB_S3_KEY))
					.willReturn("http://minio/sub/clip.mp4?X-Amz-Signature=test");

				SubAnalysisDetailResponse response =
					analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID);

				assertThat(response.subAnalysisId()).isEqualTo(SUB_ANALYSIS_ID);
				assertThat(response.totalAnalysisId()).isEqualTo(TOTAL_ANALYSIS_ID);
				assertThat(response.status()).isEqualTo(AnalysisStatus.SUCCEEDED);
				assertThat(response.presignedUrl())
					.isEqualTo("http://minio/sub/clip.mp4?X-Amz-Signature=test");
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

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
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

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisDetail(otherUserId, SUB_ANALYSIS_ID))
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

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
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

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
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

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED));
			}

			@Test
			@DisplayName("CANCELLED 상태 클립 조회 → SUB_ANALYSIS_NOT_SUCCEEDED")
			void getSubAnalysisDetail_cancelled() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.CANCELLED);
				given(subAnalysisRepository.findByIdWithUser(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisDetail(USER_ID, SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 3. 전체 분석 완료 처리 (completeTotalAnalysis)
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
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(List.of());

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				verify(mockTotalAnalysis).succeed();
				verify(mockTotalAnalysis, never()).fail(any());
				verify(s3PresignService).deleteObjectSilently("total", TOTAL_S3_KEY);
			}

			@Test
			@DisplayName("FAILED 요청 → fail(errorMessage) 호출, MinIO 삭제 미수행")
			void completeTotalAnalysis_failed() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "AI 서버 내부 오류");

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				verify(mockTotalAnalysis).fail("AI 서버 내부 오류");
				verify(mockTotalAnalysis, never()).succeed();
				verify(s3PresignService, never()).deleteObjectSilently(any(), any());
			}

			@Test
			@DisplayName("MinIO 삭제 실패해도 정상 완료 처리 — deleteObjectSilently 는 예외를 던지지 않음")
			void completeTotalAnalysis_minioDeleteFails_doesNotThrow() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(List.of());
				doNothing().when(s3PresignService).deleteObjectSilently(any(), any());

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null);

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
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.empty());

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null);

				assertThatThrownBy(() ->
					analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

				verify(mockTotalAnalysis, never()).succeed();
				verify(mockTotalAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("이미 SUCCEEDED 상태 → ANALYSIS_ALREADY_COMPLETED")
			void completeTotalAnalysis_alreadySucceeded() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null);

				assertThatThrownBy(() ->
					analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));

				verify(mockTotalAnalysis, never()).succeed();
				verify(s3PresignService, never()).deleteObjectSilently(any(), any());
			}

			@Test
			@DisplayName("이미 FAILED 상태 → ANALYSIS_ALREADY_COMPLETED")
			void completeTotalAnalysis_alreadyFailed() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "재시도");

				assertThatThrownBy(() ->
					analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));

				verify(mockTotalAnalysis, never()).fail(any());
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 4. 클립 분석 완료 처리 (completeSubAnalysis)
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
				JsonNode resultJson = objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}");
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

				verify(mockSubAnalysis).succeed(resultJson);
				verify(mockSubAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("SUCCEEDED 요청 (similarity.total_score 포함) → succeed() 호출 후 totalScore 로그 출력")
			void completeSubAnalysis_succeeded_withTotalScore() throws Exception {
				JsonNode resultJson = objectMapper.readTree(
					"{\"video\":{\"user_serve_video_s3_uri\":\"s3://sub/test.mp4\"}," +
						"\"similarity\":{\"total_score\":85.5,\"phase_scores\":{\"trophy\":82,\"swing\":75}}," +
						"\"feedback\":[\"팔꿈치 각도를 더 높게 유지하세요\"]}"
				);
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(mockSubAnalysis.getTotalScore()).willReturn(85.5);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

				ArgumentCaptor<JsonNode> jsonCaptor = ArgumentCaptor.forClass(JsonNode.class);
				verify(mockSubAnalysis).succeed(jsonCaptor.capture());

				JsonNode capturedJson = jsonCaptor.getValue();
				assertThat(capturedJson.has("similarity")).isTrue();
				assertThat(capturedJson.get("similarity").get("total_score").asDouble()).isEqualTo(85.5);

				verify(mockSubAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("SUCCEEDED 요청 (similarity 없는 JSON) → succeed() 호출, totalScore는 null")
			void completeSubAnalysis_succeeded_withoutSimilarity() throws Exception {
				JsonNode resultJson = objectMapper.readTree(
					"{\"phase_scores\":{\"trophy\":82},\"feedback\":[\"Good serve!\"]}");
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(mockSubAnalysis.getTotalScore()).willReturn(null);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

				verify(mockSubAnalysis).succeed(resultJson);
				verify(mockSubAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("FAILED 요청 → fail(errorMessage) 호출")
			void completeSubAnalysis_failed() {
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "AI 처리 중 오류");
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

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
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.empty());
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, null, null);

				assertThatThrownBy(() ->
					analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("이미 SUCCEEDED 상태 → SUB_ANALYSIS_ALREADY_COMPLETED")
			void completeSubAnalysis_alreadySucceeded() throws Exception {
				JsonNode resultJson = objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}");
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null);

				assertThatThrownBy(() ->
					analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_ALREADY_COMPLETED));

				verify(mockSubAnalysis, never()).succeed(any());
			}

			@Test
			@DisplayName("이미 FAILED 상태 → SUB_ANALYSIS_ALREADY_COMPLETED")
			void completeSubAnalysis_alreadyFailed() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "재시도");

				assertThatThrownBy(() ->
					analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_ALREADY_COMPLETED));

				verify(mockSubAnalysis, never()).fail(any());
			}

			@Test
			@DisplayName("PROCESSING 아닌 상태 (QUEUED) → SUB_ANALYSIS_INVALID_STATE")
			void completeSubAnalysis_invalidState() throws Exception {
				JsonNode resultJson = objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}");
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.QUEUED);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null);

				assertThatThrownBy(() ->
					analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_INVALID_STATE));

				verify(mockSubAnalysis, never()).succeed(any());
			}

			@Test
			@DisplayName("SUCCEEDED 요청인데 result_json 없음 → SUB_ANALYSIS_RESULT_REQUIRED")
			void completeSubAnalysis_resultJsonRequired() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, null, null);

				assertThatThrownBy(() ->
					analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_RESULT_REQUIRED));

				verify(mockSubAnalysis, never()).succeed(any());
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 5. s3Key 기반 전체 분석 조회 (getTotalAnalysisByS3Key)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("s3Key 기반 전체 분석 조회")
	class GetTotalAnalysisByS3Key {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("QUEUED 상태 → wannabe 정보 포함 TotalAnalysisUploadInfo 반환")
			void getTotalAnalysisByS3Key_queued() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.QUEUED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisUploadInfo info = analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY);

				assertThat(info.id()).isEqualTo(TOTAL_ANALYSIS_ID);
				assertThat(info.s3Bucket()).isEqualTo("total");
				assertThat(info.s3Key()).isEqualTo(TOTAL_S3_KEY);
				assertThat(info.wannabeId()).isEqualTo(WANNABE_ID);
				assertThat(info.wannabeName()).isEqualTo("Carlos Alcaraz");
				assertThat(info.wannabeHandedness()).isEqualTo("RIGHT");
			}

			@Test
			@DisplayName("UPLOADED 상태 → 정상 반환 (재시도 허용)")
			void getTotalAnalysisByS3Key_uploaded() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.UPLOADED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				TotalAnalysisUploadInfo info = analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY);

				assertThat(info.id()).isEqualTo(TOTAL_ANALYSIS_ID);
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 s3Key → TOTAL_ANALYSIS_NOT_FOUND")
			void getTotalAnalysisByS3Key_notFound() {
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.empty());

				assertThatThrownBy(() ->
					analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("PROCESSING 상태 → UPLOAD_ALREADY_PROCESSING (중복 요청 거부)")
			void getTotalAnalysisByS3Key_processing() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() ->
					analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("SUCCEEDED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getTotalAnalysisByS3Key_succeeded() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() ->
					analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("FAILED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getTotalAnalysisByS3Key_failed() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() ->
					analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("CANCELLED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getTotalAnalysisByS3Key_cancelled() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.CANCELLED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() ->
					analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 6. s3Key 기반 클립 분석 조회 (getSubAnalysisByS3Key)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("s3Key 기반 클립 분석 조회")
	class GetSubAnalysisByS3Key {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("QUEUED 상태 → wannabe 정보 포함 SubAnalysisUploadInfo 반환")
			void getSubAnalysisByS3Key_queued() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.QUEUED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				SubAnalysisUploadInfo info = analysisService.getSubAnalysisByS3Key(SUB_S3_KEY);

				assertThat(info.id()).isEqualTo(SUB_ANALYSIS_ID);
				assertThat(info.totalAnalysisId()).isEqualTo(TOTAL_ANALYSIS_ID);
				assertThat(info.s3Bucket()).isEqualTo("sub");
				assertThat(info.s3Key()).isEqualTo(SUB_S3_KEY);
				assertThat(info.bestWorst()).isEqualTo("BEST1");
				assertThat(info.wannabeId()).isEqualTo(WANNABE_ID);
				assertThat(info.wannabeName()).isEqualTo("Carlos Alcaraz");
				assertThat(info.wannabeHandedness()).isEqualTo("RIGHT");
			}

			@Test
			@DisplayName("UPLOADED 상태 → 정상 반환 (재시도 허용)")
			void getSubAnalysisByS3Key_uploaded() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.UPLOADED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				SubAnalysisUploadInfo info = analysisService.getSubAnalysisByS3Key(SUB_S3_KEY);

				assertThat(info.id()).isEqualTo(SUB_ANALYSIS_ID);
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 s3Key → SUB_ANALYSIS_NOT_FOUND")
			void getSubAnalysisByS3Key_notFound() {
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.empty());

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("PROCESSING 상태 → UPLOAD_ALREADY_PROCESSING (중복 요청 거부)")
			void getSubAnalysisByS3Key_processing() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("SUCCEEDED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getSubAnalysisByS3Key_succeeded() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("FAILED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getSubAnalysisByS3Key_failed() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("CANCELLED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getSubAnalysisByS3Key_cancelled() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.CANCELLED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() ->
					analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 7. 상태 전이 메서드들 (mark*)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("전체 분석 상태 전이")
	class MarkTotalAnalysis {

		@Nested
		@DisplayName("UPLOADED 전이 (markTotalAnalysisUploaded)")
		class MarkUploaded {

			@Test
			@DisplayName("정상 케이스 → completeUpload() 호출")
			void markTotalAnalysisUploaded_success() {
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				analysisService.markTotalAnalysisUploaded(TOTAL_ANALYSIS_ID);

				verify(mockTotalAnalysis).completeUpload();
			}

			@Test
			@DisplayName("존재하지 않는 id → TOTAL_ANALYSIS_NOT_FOUND")
			void markTotalAnalysisUploaded_notFound() {
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.empty());

				assertThatThrownBy(() ->
					analysisService.markTotalAnalysisUploaded(TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

				verify(mockTotalAnalysis, never()).completeUpload();
			}
		}

		@Nested
		@DisplayName("PROCESSING 전이 (markTotalAnalysisProcessing)")
		class MarkProcessing {

			@Test
			@DisplayName("정상 케이스 → startProcessing() 호출")
			void markTotalAnalysisProcessing_success() {
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				analysisService.markTotalAnalysisProcessing(TOTAL_ANALYSIS_ID);

				verify(mockTotalAnalysis).startProcessing();
			}

			@Test
			@DisplayName("존재하지 않는 id → TOTAL_ANALYSIS_NOT_FOUND")
			void markTotalAnalysisProcessing_notFound() {
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.empty());

				assertThatThrownBy(() ->
					analysisService.markTotalAnalysisProcessing(TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

				verify(mockTotalAnalysis, never()).startProcessing();
			}
		}
	}

	@Nested
	@DisplayName("클립 분석 상태 전이")
	class MarkSubAnalysis {

		@Nested
		@DisplayName("UPLOADED 전이 (markSubAnalysisUploaded)")
		class MarkUploaded {

			@Test
			@DisplayName("정상 케이스 → completeUpload() 호출")
			void markSubAnalysisUploaded_success() {
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				analysisService.markSubAnalysisUploaded(SUB_ANALYSIS_ID);

				verify(mockSubAnalysis).completeUpload();
			}

			@Test
			@DisplayName("존재하지 않는 id → SUB_ANALYSIS_NOT_FOUND")
			void markSubAnalysisUploaded_notFound() {
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.empty());

				assertThatThrownBy(() ->
					analysisService.markSubAnalysisUploaded(SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

				verify(mockSubAnalysis, never()).completeUpload();
			}
		}

		@Nested
		@DisplayName("PROCESSING 전이 (markSubAnalysisProcessing)")
		class MarkProcessing {

			@Test
			@DisplayName("정상 케이스 → startProcessing() 호출")
			void markSubAnalysisProcessing_success() {
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				analysisService.markSubAnalysisProcessing(SUB_ANALYSIS_ID);

				verify(mockSubAnalysis).startProcessing();
			}

			@Test
			@DisplayName("존재하지 않는 id → SUB_ANALYSIS_NOT_FOUND")
			void markSubAnalysisProcessing_notFound() {
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.empty());

				assertThatThrownBy(() ->
					analysisService.markSubAnalysisProcessing(SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

				verify(mockSubAnalysis, never()).startProcessing();
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 8. s3Key 기반 취소 (cancelByS3Key)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("s3Key 기반 취소 (cancelByS3Key)")
	class CancelByS3Key {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("TotalAnalyses s3Key 매칭 → totalAnalysis.cancel() 호출")
			void cancelByS3Key_totalAnalysis() {
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				analysisService.cancelByS3Key(TOTAL_S3_KEY);

				verify(mockTotalAnalysis).cancel();
				then(subAnalysisRepository).shouldHaveNoInteractions();
			}

			@Test
			@DisplayName("TotalAnalyses 없으면 SubAnalyses 조회 후 subAnalysis.cancel() 호출")
			void cancelByS3Key_subAnalysis() {
				given(totalAnalysisRepository.findByS3KeyWithWannabe(SUB_S3_KEY))
					.willReturn(Optional.empty());
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				analysisService.cancelByS3Key(SUB_S3_KEY);

				verify(mockSubAnalysis).cancel();
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("TotalAnalyses도 SubAnalyses도 없으면 SUB_ANALYSIS_NOT_FOUND")
			void cancelByS3Key_notFound() {
				given(totalAnalysisRepository.findByS3KeyWithWannabe(SUB_S3_KEY))
					.willReturn(Optional.empty());
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.empty());

				assertThatThrownBy(() -> analysisService.cancelByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 9. best/worst 순위 할당 테스트 (assignBestWorstRankings - completeTotalAnalysis 내부)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("best/worst 순위 할당 (completeTotalAnalysis SUCCEEDED 시)")
	class AssignBestWorstRankings {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("8개 sub 분석 → 상위 3개 BEST, 하위 3개 WORST, 중간 2개 미할당")
			void assignBestWorstRankings_8subAnalyses() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesList(
					95.5, 88.3, 82.1, 75.0, 68.5, 55.2, 42.8, 31.1);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);   // 95.5
				verify(subList.get(1)).updateBestWorst(BestWorst.BEST2);   // 88.3
				verify(subList.get(2)).updateBestWorst(BestWorst.BEST3);   // 82.1
				verify(subList.get(3), never()).updateBestWorst(any());    // 75.0 (중간)
				verify(subList.get(4), never()).updateBestWorst(any());    // 68.5 (중간)
				verify(subList.get(5)).updateBestWorst(BestWorst.WORST3);  // 55.2
				verify(subList.get(6)).updateBestWorst(BestWorst.WORST2);  // 42.8
				verify(subList.get(7)).updateBestWorst(BestWorst.WORST1);  // 31.1
			}

			@Test
			@DisplayName("6개 sub 분석 → 상위 3개 BEST, 하위 3개 WORST (중복 없음)")
			void assignBestWorstRankings_6subAnalyses() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesList(
					95.5, 88.3, 82.1, 55.2, 42.8, 31.1);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);
				verify(subList.get(1)).updateBestWorst(BestWorst.BEST2);
				verify(subList.get(2)).updateBestWorst(BestWorst.BEST3);
				verify(subList.get(3)).updateBestWorst(BestWorst.WORST3);
				verify(subList.get(4)).updateBestWorst(BestWorst.WORST2);
				verify(subList.get(5)).updateBestWorst(BestWorst.WORST1);
			}

			@Test
			@DisplayName("5개 sub 분석 → 상위 3개 BEST, 하위 2개만 WORST (중복 방지)")
			void assignBestWorstRankings_5subAnalyses_noOverlap() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesList(
					95.5, 88.3, 82.1, 42.8, 31.1);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);
				verify(subList.get(1)).updateBestWorst(BestWorst.BEST2);
				verify(subList.get(2)).updateBestWorst(BestWorst.BEST3);
				verify(subList.get(3)).updateBestWorst(BestWorst.WORST2);
				verify(subList.get(4)).updateBestWorst(BestWorst.WORST1);
			}

			@Test
			@DisplayName("3개 sub 분석 → 상위 3개 BEST만, WORST 없음")
			void assignBestWorstRankings_3subAnalyses_bestOnly() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesList(95.5, 88.3, 82.1);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);
				verify(subList.get(1)).updateBestWorst(BestWorst.BEST2);
				verify(subList.get(2)).updateBestWorst(BestWorst.BEST3);
			}

			@Test
			@DisplayName("2개 sub 분석 → BEST1, BEST2만 할당")
			void assignBestWorstRankings_2subAnalyses() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesList(95.5, 88.3);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);
				verify(subList.get(1)).updateBestWorst(BestWorst.BEST2);
			}

			@Test
			@DisplayName("1개 sub 분석 → BEST1만 할당")
			void assignBestWorstRankings_1subAnalysis() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesList(95.5);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);
			}
		}

		@Nested
		@DisplayName("필터링 케이스")
		class Filtering {

			@Test
			@DisplayName("FAILED 상태의 sub 분석은 순위 할당에서 제외")
			void assignBestWorstRankings_excludesFailed() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesListWithStatus(
					new double[]{95.5, 88.3, 82.1, 75.0, 68.5, 55.2, 42.8, 31.1},
					new AnalysisStatus[]{
						AnalysisStatus.SUCCEEDED, AnalysisStatus.SUCCEEDED,
						AnalysisStatus.SUCCEEDED, AnalysisStatus.SUCCEEDED,
						AnalysisStatus.SUCCEEDED, AnalysisStatus.SUCCEEDED,
						AnalysisStatus.FAILED,
						AnalysisStatus.FAILED
					}
				);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);
				verify(subList.get(1)).updateBestWorst(BestWorst.BEST2);
				verify(subList.get(2)).updateBestWorst(BestWorst.BEST3);
				verify(subList.get(3)).updateBestWorst(BestWorst.WORST3);
				verify(subList.get(4)).updateBestWorst(BestWorst.WORST2);
				verify(subList.get(5)).updateBestWorst(BestWorst.WORST1);
				verify(subList.get(6), never()).updateBestWorst(any()); // FAILED
				verify(subList.get(7), never()).updateBestWorst(any()); // FAILED
			}

			@Test
			@DisplayName("totalScore가 null인 sub 분석은 순위 할당에서 제외")
			void assignBestWorstRankings_excludesNullScore() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesListWithNullScores(
					new Double[]{95.5, null, 82.1, null, 68.5, 55.2});
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(subList.get(0)).updateBestWorst(BestWorst.BEST1);   // 95.5
				verify(subList.get(1), never()).updateBestWorst(any());    // null
				verify(subList.get(2)).updateBestWorst(BestWorst.BEST2);   // 82.1
				verify(subList.get(3), never()).updateBestWorst(any());    // null
				verify(subList.get(4)).updateBestWorst(BestWorst.BEST3);   // 68.5
				verify(subList.get(5)).updateBestWorst(BestWorst.WORST1);  // 55.2
			}

			@Test
			@DisplayName("유효한 sub 분석이 없으면 순위 할당 없이 정상 완료")
			void assignBestWorstRankings_noValidSubAnalyses() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				List<SubAnalyses> subList = createMockSubAnalysesListWithStatus(
					new double[]{95.5, 88.3},
					new AnalysisStatus[]{AnalysisStatus.FAILED, AnalysisStatus.FAILED}
				);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(subList);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(mockTotalAnalysis).succeed();
				verify(subList.get(0), never()).updateBestWorst(any());
				verify(subList.get(1), never()).updateBestWorst(any());
			}

			@Test
			@DisplayName("빈 sub 분석 목록이면 순위 할당 없이 정상 완료")
			void assignBestWorstRankings_emptyList() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(List.of());

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.SUCCEEDED, 100, null));

				verify(mockTotalAnalysis).succeed();
			}
		}

		@Nested
		@DisplayName("FAILED 요청 시")
		class FailedRequest {

			@Test
			@DisplayName("FAILED 요청 → best/worst 순위 할당 수행 안 함")
			void assignBestWorstRankings_notCalledOnFailed() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID,
					new TotalAnalysisCompleteRequest(AnalysisCallbackStatus.FAILED, null, "AI 서버 오류"));

				verify(subAnalysisRepository, never()).findAllByTotalAnalysisId(any());
				verify(mockTotalAnalysis).fail("AI 서버 오류");
			}
		}

		// ════════════════════════════════════════════════════════════════════════
		// 헬퍼 메서드
		// ════════════════════════════════════════════════════════════════════════

		/** 주어진 점수 배열로 mock SubAnalyses 리스트 생성 (모두 SUCCEEDED 상태) */
		private List<SubAnalyses> createMockSubAnalysesList(double... scores) {
			List<SubAnalyses> list = new java.util.ArrayList<>();
			for (double score : scores) {
				SubAnalyses sub = mock(SubAnalyses.class);
				given(sub.getId()).willReturn(UUID.randomUUID());
				given(sub.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(sub.getTotalScore()).willReturn(score);
				list.add(sub);
			}
			return list;
		}

		/** 주어진 점수와 상태 배열로 mock SubAnalyses 리스트 생성 */
		private List<SubAnalyses> createMockSubAnalysesListWithStatus(
			double[] scores, AnalysisStatus[] statuses) {
			List<SubAnalyses> list = new java.util.ArrayList<>();
			for (int i = 0; i < scores.length; i++) {
				SubAnalyses sub = mock(SubAnalyses.class);
				given(sub.getId()).willReturn(UUID.randomUUID());
				given(sub.getStatus()).willReturn(statuses[i]);
				given(sub.getTotalScore()).willReturn(scores[i]);
				list.add(sub);
			}
			return list;
		}

		/** 주어진 점수 배열로 mock SubAnalyses 리스트 생성 (null score 허용, 모두 SUCCEEDED) */
		private List<SubAnalyses> createMockSubAnalysesListWithNullScores(Double[] scores) {
			List<SubAnalyses> list = new java.util.ArrayList<>();
			for (Double score : scores) {
				SubAnalyses sub = mock(SubAnalyses.class);
				given(sub.getId()).willReturn(UUID.randomUUID());
				given(sub.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(sub.getTotalScore()).willReturn(score);
				list.add(sub);
			}
			return list;
		}
	}
}