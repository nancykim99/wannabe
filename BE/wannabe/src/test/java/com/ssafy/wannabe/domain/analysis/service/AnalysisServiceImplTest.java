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

	private static final UUID USER_ID = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");
	private static final UUID WANNABE_ID = UUID.fromString("bbbbbbbb-0000-0000-0000-000000000001");
	private static final UUID TOTAL_ANALYSIS_ID = UUID.fromString("cccccccc-0000-0000-0000-000000000001");
	private static final UUID SUB_ANALYSIS_ID = UUID.fromString("dddddddd-0000-0000-0000-000000000001");
	private static final String TOTAL_S3_KEY = TOTAL_ANALYSIS_ID + "/serve.mp4";
	private static final String SUB_S3_KEY = SUB_ANALYSIS_ID + "/clip_best1.mp4";

	private static final ObjectMapper objectMapper = new ObjectMapper();

	private User mockUser;
	private Wannabe mockWannabe;
	private TotalAnalyses mockTotalAnalysis;
	private SubAnalyses mockSubAnalysis;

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
	}

	// ════════════════════════════════════════════════════════════════════════
	// 1. 전체 분석 목록 조회 (getTotalAnalyses)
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
			given(totalAnalysisRepository.findAllByUserIdAndStatus(eq(USER_ID), eq(AnalysisStatus.PROCESSING),
				any(Pageable.class)))
				.willReturn(page);
			willDoNothing().given(userService).validateUserExists(USER_ID);

			analysisService.getTotalAnalyses(USER_ID, 1, 10, AnalysisStatus.PROCESSING);

			then(userService).should().validateUserExists(USER_ID);
			then(totalAnalysisRepository).should().findAllByUserIdAndStatus(
				eq(USER_ID), eq(AnalysisStatus.PROCESSING), any(Pageable.class));
			then(totalAnalysisRepository).should(never()).findAllByUserId(eq(USER_ID), any(Pageable.class));
		}

		@Test
		@DisplayName("page 또는 size가 잘못되면 INVALID_INPUT 예외를 던진다")
		void getTotalAnalyses_invalidPageOrSize() {
			assertThatThrownBy(() -> analysisService.getTotalAnalyses(USER_ID, -1, 20, null))
				.isInstanceOf(BusinessException.class)
				.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
					.isEqualTo(ErrorCode.INVALID_INPUT));

			assertThatThrownBy(() -> analysisService.getTotalAnalyses(USER_ID, 0, 0, null))
				.isInstanceOf(BusinessException.class)
				.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
					.isEqualTo(ErrorCode.INVALID_INPUT));

			then(userService).shouldHaveNoInteractions();
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. 클립 목록 조회 (getSubAnalysesList)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 목록 조회 (BEST/WORST)")
	class GetSubAnalysesList {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("BEST/WORST 클립이 있으면 목록 반환")
			void getSubAnalysesList_withClips() {
				// given
				SubAnalyses bestClip = mock(SubAnalyses.class);
				given(bestClip.getId()).willReturn(SUB_ANALYSIS_ID);
				given(bestClip.getBestWorst()).willReturn(BestWorst.BEST1);
				given(bestClip.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);

				UUID worstClipId = UUID.fromString("dddddddd-0000-0000-0000-000000000002");
				SubAnalyses worstClip = mock(SubAnalyses.class);
				given(worstClip.getId()).willReturn(worstClipId);
				given(worstClip.getBestWorst()).willReturn(BestWorst.WORST1);
				given(worstClip.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);

				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(
					subAnalysisRepository.findAllByTotalAnalysisIdAndBestWorstNot(TOTAL_ANALYSIS_ID, BestWorst.NORMAL))
					.willReturn(List.of(bestClip, worstClip));

				// when
				SubAnalysisListResponse response = analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID);

				// then
				assertThat(response.totalAnalysisId()).isEqualTo(TOTAL_ANALYSIS_ID);
				assertThat(response.wannabeName()).isEqualTo("Carlos Alcaraz");
				assertThat(response.subAnalyses()).hasSize(2);
				assertThat(response.subAnalyses().get(0).subAnalysisId()).isEqualTo(SUB_ANALYSIS_ID);
				assertThat(response.subAnalyses().get(0).bestWorst()).isEqualTo(BestWorst.BEST1);
				assertThat(response.subAnalyses().get(1).bestWorst()).isEqualTo(BestWorst.WORST1);
			}

			@Test
			@DisplayName("BEST/WORST 클립이 없으면 빈 목록 반환")
			void getSubAnalysesList_empty() {
				// given
				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(
					subAnalysisRepository.findAllByTotalAnalysisIdAndBestWorstNot(TOTAL_ANALYSIS_ID, BestWorst.NORMAL))
					.willReturn(List.of());

				// when
				SubAnalysisListResponse response = analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID);

				// then
				assertThat(response.totalAnalysisId()).isEqualTo(TOTAL_ANALYSIS_ID);
				assertThat(response.subAnalyses()).isEmpty();
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 totalAnalysisId → TOTAL_ANALYSIS_NOT_FOUND")
			void getSubAnalysesList_notFound() {
				// given
				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.empty());

				// when & then
				assertThatThrownBy(() -> analysisService.getSubAnalysesList(USER_ID, TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

				then(subAnalysisRepository).shouldHaveNoInteractions();
			}

			@Test
			@DisplayName("다른 유저의 분석 조회 → TOTAL_ANALYSIS_FORBIDDEN")
			void getSubAnalysesList_forbidden() {
				// given
				UUID otherUserId = UUID.randomUUID();
				given(totalAnalysisRepository.findByIdWithUserAndWannabe(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				// when & then
				assertThatThrownBy(() -> analysisService.getSubAnalysesList(otherUserId, TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_FORBIDDEN));

				then(subAnalysisRepository).shouldHaveNoInteractions();
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 3. 클립 분석 상세 조회 (getSubAnalysisDetail)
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
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 4. 전체 분석 완료 처리 (completeTotalAnalysis)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("전체 분석 완료 처리")
	class CompleteTotalAnalysis {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			/**
			 * 서비스가 tryCompleteTotalAnalysis() 흐름으로 동작하므로
			 * markAiCallbackReceived() → tryCompleteTotalAnalysis() 흐름으로 바뀌었으므로
			 * tryCompleteTotalAnalysis 내부 조건(aiCallbackReceived, totalClipCount,
			 * completedCount, assignBestWorst)을 모두 stubbing하여 succeed()까지 검증한다.
			 */
			@Test
			@DisplayName("SUCCEEDED 요청 → markAiCallbackReceived() 호출, 전체 완료 조건 충족 시 succeed() 및 S3 삭제")
			void completeTotalAnalysis_succeeded() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				// tryCompleteTotalAnalysis 내부 조건 설정
				given(totalAnalysisRepository.findAiCallbackReceivedById(TOTAL_ANALYSIS_ID)).willReturn(true);
				given(totalAnalysisRepository.findTotalClipCountById(TOTAL_ANALYSIS_ID)).willReturn(1);
				given(subAnalysisRepository.countCompletedByTotalAnalysisId(TOTAL_ANALYSIS_ID)).willReturn(1L);

				// assignBestWorstRankings 내부 조건 설정
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(mockSubAnalysis.getTotalScore()).willReturn(85.0);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(List.of(mockSubAnalysis));

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				verify(mockTotalAnalysis).markAiCallbackReceived();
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
					AnalysisCallbackStatus.FAILED, null, "AI 서버 내부 오류"
				);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				verify(mockTotalAnalysis).fail("AI 서버 내부 오류");
				verify(mockTotalAnalysis, never()).markAiCallbackReceived();
				verify(mockTotalAnalysis, never()).succeed();
				verify(s3PresignService, never()).deleteObjectSilently(any(), any());
			}

			/**
			 * deleteObjectSilently는 void이므로 기본적으로 아무것도 안 하지만
			 * 명시적으로 선언. tryCompleteTotalAnalysis 조건도 동일하게 stubbing.
			 */
			@Test
			@DisplayName("MinIO 삭제 실패해도 정상 완료 처리 — deleteObjectSilently 는 예외를 던지지 않음")
			void completeTotalAnalysis_minioDeleteFails_doesNotThrow() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));

				given(totalAnalysisRepository.findAiCallbackReceivedById(TOTAL_ANALYSIS_ID)).willReturn(true);
				given(totalAnalysisRepository.findTotalClipCountById(TOTAL_ANALYSIS_ID)).willReturn(1);
				given(subAnalysisRepository.countCompletedByTotalAnalysisId(TOTAL_ANALYSIS_ID)).willReturn(1L);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(mockSubAnalysis.getTotalScore()).willReturn(85.0);
				given(subAnalysisRepository.findAllByTotalAnalysisId(TOTAL_ANALYSIS_ID))
					.willReturn(List.of(mockSubAnalysis));

				doNothing().when(s3PresignService).deleteObjectSilently(any(), any());

				TotalAnalysisCompleteRequest request = new TotalAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request);

				verify(mockTotalAnalysis).markAiCallbackReceived();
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
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				assertThatThrownBy(() -> analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

				verify(mockTotalAnalysis, never()).markAiCallbackReceived();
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
					AnalysisCallbackStatus.SUCCEEDED, 100, null
				);

				assertThatThrownBy(() -> analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));

				verify(mockTotalAnalysis, never()).markAiCallbackReceived();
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
					AnalysisCallbackStatus.FAILED, null, "재시도"
				);

				assertThatThrownBy(() -> analysisService.completeTotalAnalysis(TOTAL_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.ANALYSIS_ALREADY_COMPLETED));

				verify(mockTotalAnalysis, never()).markAiCallbackReceived();
				verify(mockTotalAnalysis, never()).fail(any());
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 5. 클립 분석 완료 처리 (completeSubAnalysis)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("클립 분석 완료 처리")
	class CompleteSubAnalysis {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			/**
			 * completeSubAnalysis 내부에서 tryCompleteTotalAnalysis()가 호출되므로
			 * findById(TOTAL_ANALYSIS_ID)와 findAiCallbackReceivedById를 stubbing.
			 * findAiCallbackReceivedById → false 로 early-return 유도하여
			 * 이 테스트의 관심사(succeed(resultJson) 호출 여부)에만 집중한다.
			 */
			@Test
			@DisplayName("SUCCEEDED 요청 → succeed(resultJson) 호출")
			void completeSubAnalysis_succeeded() throws Exception {
				JsonNode resultJson = objectMapper.readTree("{\"phase_scores\":{\"trophy\":82}}");
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null, null
				);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				// tryCompleteTotalAnalysis early-return 유도
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(totalAnalysisRepository.findAiCallbackReceivedById(TOTAL_ANALYSIS_ID)).willReturn(false);

				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

				verify(mockSubAnalysis).succeed(resultJson);
				verify(mockSubAnalysis, never()).fail(any());
			}

			/**
			 * tryCompleteTotalAnalysis early-return 유도를 위한 stubbing 추가.
			 * FAILED 분기도 updateTotalProgress/tryCompleteTotalAnalysis를 거치므로 필수.
			 */
			@Test
			@DisplayName("FAILED 요청 → fail(errorMessage) 호출")
			void completeSubAnalysis_failed() {
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.FAILED, null, "AI 처리 중 오류", null
				);
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.of(mockSubAnalysis));

				// tryCompleteTotalAnalysis early-return 유도
				given(totalAnalysisRepository.findById(TOTAL_ANALYSIS_ID))
					.willReturn(Optional.of(mockTotalAnalysis));
				given(totalAnalysisRepository.findAiCallbackReceivedById(TOTAL_ANALYSIS_ID)).willReturn(false);

				analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request);

				verify(mockSubAnalysis).fail("AI 처리 중 오류");
				verify(mockSubAnalysis, never()).succeed(any());
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			// 예외 케이스들은 updateTotalProgress/tryCompleteTotalAnalysis 도달 전에 throw하므로
			// 추가 stubbing 불필요.

			@Test
			@DisplayName("존재하지 않는 subAnalysisId → SUB_ANALYSIS_NOT_FOUND")
			void completeSubAnalysis_notFound() {
				given(subAnalysisRepository.findById(SUB_ANALYSIS_ID))
					.willReturn(Optional.empty());
				SubAnalysisCompleteRequest request = new SubAnalysisCompleteRequest(
					AnalysisCallbackStatus.SUCCEEDED, null, null, null
				);

				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null, null
				);

				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					AnalysisCallbackStatus.FAILED, null, "재시도", null
				);

				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					AnalysisCallbackStatus.SUCCEEDED, resultJson, null, null
				);

				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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
					AnalysisCallbackStatus.SUCCEEDED, null, null, null
				);

				assertThatThrownBy(() -> analysisService.completeSubAnalysis(SUB_ANALYSIS_ID, request))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_RESULT_REQUIRED));
				verify(mockSubAnalysis, never()).succeed(any());
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 6. s3Key 기반 전체 분석 조회 (getTotalAnalysisByS3Key)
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

				assertThatThrownBy(() -> analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("PROCESSING 상태 → UPLOAD_ALREADY_PROCESSING (중복 요청 거부)")
			void getTotalAnalysisByS3Key_processing() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() -> analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("SUCCEEDED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getTotalAnalysisByS3Key_succeeded() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() -> analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("FAILED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getTotalAnalysisByS3Key_failed() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() -> analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("CANCELLED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getTotalAnalysisByS3Key_cancelled() {
				given(mockTotalAnalysis.getStatus()).willReturn(AnalysisStatus.CANCELLED);
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				assertThatThrownBy(() -> analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 7. s3Key 기반 클립 분석 조회 (getSubAnalysisByS3Key)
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

				assertThatThrownBy(() -> analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
			}

			@Test
			@DisplayName("PROCESSING 상태 → UPLOAD_ALREADY_PROCESSING (중복 요청 거부)")
			void getSubAnalysisByS3Key_processing() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.PROCESSING);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("SUCCEEDED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getSubAnalysisByS3Key_succeeded() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.SUCCEEDED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("FAILED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getSubAnalysisByS3Key_failed() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.FAILED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}

			@Test
			@DisplayName("CANCELLED 상태 → UPLOAD_ALREADY_PROCESSING")
			void getSubAnalysisByS3Key_cancelled() {
				given(mockSubAnalysis.getStatus()).willReturn(AnalysisStatus.CANCELLED);
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				assertThatThrownBy(() -> analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 8. 상태 전이 메서드들 (mark*)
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

				assertThatThrownBy(() -> analysisService.markTotalAnalysisUploaded(TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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

				assertThatThrownBy(() -> analysisService.markTotalAnalysisProcessing(TOTAL_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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

				assertThatThrownBy(() -> analysisService.markSubAnalysisUploaded(SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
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

				assertThatThrownBy(() -> analysisService.markSubAnalysisProcessing(SUB_ANALYSIS_ID))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

				verify(mockSubAnalysis, never()).startProcessing();
			}
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 9. s3Key 기반 취소 처리 (cancelByS3Key)
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("s3Key 기반 취소 처리")
	class CancelByS3Key {

		@Nested
		@DisplayName("정상 케이스")
		class Success {

			@Test
			@DisplayName("TotalAnalyses s3Key로 취소 → cancel() 호출")
			void cancelByS3Key_totalAnalysis() {
				// given
				given(totalAnalysisRepository.findByS3KeyWithWannabe(TOTAL_S3_KEY))
					.willReturn(Optional.of(mockTotalAnalysis));

				// when
				analysisService.cancelByS3Key(TOTAL_S3_KEY);

				// then
				verify(mockTotalAnalysis).cancel();
				then(subAnalysisRepository).should(never()).findByS3KeyWithTotalAndWannabe(any());
			}

			@Test
			@DisplayName("SubAnalyses s3Key로 취소 → cancel() 호출")
			void cancelByS3Key_subAnalysis() {
				// given
				given(totalAnalysisRepository.findByS3KeyWithWannabe(SUB_S3_KEY))
					.willReturn(Optional.empty());
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(SUB_S3_KEY))
					.willReturn(Optional.of(mockSubAnalysis));

				// when
				analysisService.cancelByS3Key(SUB_S3_KEY);

				// then
				verify(mockSubAnalysis).cancel();
				verify(mockTotalAnalysis, never()).cancel();
			}
		}

		@Nested
		@DisplayName("예외 케이스")
		class Failure {

			@Test
			@DisplayName("존재하지 않는 s3Key → SUB_ANALYSIS_NOT_FOUND")
			void cancelByS3Key_notFound() {
				// given
				String unknownKey = "unknown/key.mp4";
				given(totalAnalysisRepository.findByS3KeyWithWannabe(unknownKey))
					.willReturn(Optional.empty());
				given(subAnalysisRepository.findByS3KeyWithTotalAndWannabe(unknownKey))
					.willReturn(Optional.empty());

				// when & then
				assertThatThrownBy(() -> analysisService.cancelByS3Key(unknownKey))
					.isInstanceOf(BusinessException.class)
					.satisfies(ex -> assertThat(((BusinessException)ex).getErrorCode())
						.isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

				verify(mockTotalAnalysis, never()).cancel();
				verify(mockSubAnalysis, never()).cancel();
			}
		}
	}
}
