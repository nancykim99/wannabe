package com.ssafy.wannabe.domain.video.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.client.AiClient;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest.UploadType;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.repository.VideoRepository;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import com.ssafy.wannabe.domain.wannabe.repository.WannabeRepository;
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
import org.springframework.test.util.ReflectionTestUtils;

import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.*;

public
@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
@DisplayName("VideoServiceImpl 단위 테스트")
class VideoServiceImplTest {

    @Mock private VideoRepository videoRepository;
    @Mock private UserRepository userRepository;
    @Mock private WannabeRepository wannabeRepository;
    @Mock private TotalAnalysisRepository totalAnalysisRepository;
    @Mock private SubAnalysisRepository subAnalysisRepository;
    @Mock private S3PresignService s3PresignService;
    @Mock private AnalysisService analysisService;
    @Mock private AiClient aiClient;

    @InjectMocks
    private VideoServiceImpl videoService;

    private static final String TOTAL_BUCKET    = "total";
    private static final String SUB_BUCKET      = "sub";
    private static final UUID   USER_ID         = UUID.fromString("3fa85f64-5717-4562-b3fc-2c963f66afa6");
    private static final UUID   WANNABE_ID      = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    private static final UUID   TOTAL_ID        = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
    private static final UUID   SUB_ID          = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
    private static final String FILE_NAME       = "serve.mp4";
    private static final String TOTAL_S3_KEY    = TOTAL_ID + "/" + FILE_NAME;
    private static final String SUB_S3_KEY      = SUB_ID + "/clip_best1.mp4";
    private static final String CALLBACK_URL    = "http://be-server:8080";
    private static final String PRESIGNED_URL   = "http://minio/bucket/key?X-Amz-Signature=mock";

    private static final ObjectMapper objectMapper = new ObjectMapper();

    @BeforeEach
    void setUp() {
        ReflectionTestUtils.setField(videoService, "totalBucket", TOTAL_BUCKET);
        ReflectionTestUtils.setField(videoService, "subBucket", SUB_BUCKET);
        ReflectionTestUtils.setField(videoService, "callbackBaseUrl", CALLBACK_URL);
    }

    // ════════════════════════════════════════════════════════════════════════
    // 1. Presigned URL 발급 - FE (createFeUploadPresignedUrl)
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("FE Presigned URL 발급")
    class FeUpload {

        @Nested
        @DisplayName("정상 케이스")
        class Success {

            @Test
            @DisplayName("TotalAnalyses QUEUED 상태로 저장되고 Presigned URL 반환")
            void feUpload_success() throws Exception {
                User mockUser = User.builder().build();
                Wannabe mockWannabe = Wannabe.builder().name("Federer").build();

                given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));
                given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.of(mockWannabe));

                doAnswer(inv -> {
                    TotalAnalyses ta = inv.getArgument(0);
                    ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
                    return ta;
                }).when(totalAnalysisRepository).save(any(TotalAnalyses.class));

                given(s3PresignService.generatePutPresignedUrl(
                    eq(TOTAL_BUCKET), eq(TOTAL_ID + "/" + FILE_NAME), eq("video/mp4")
                )).willReturn(PRESIGNED_URL);

                VideoUploadResponse response = videoService.createFeUploadPresignedUrl(
                    USER_ID, new VideoUploadFeRequest(FILE_NAME, WANNABE_ID, null)
                );

                assertThat(response.analysisId()).isEqualTo(TOTAL_ID);
                assertThat(response.bucket()).isEqualTo(TOTAL_BUCKET);
                assertThat(response.s3Key()).isEqualTo(TOTAL_ID + "/" + FILE_NAME);
                assertThat(response.uploadUrl()).contains("X-Amz-Signature");
            }

            @Test
            @DisplayName("S3PresignService 에 total 버킷과 올바른 s3Key 가 전달된다")
            void feUpload_correctBucketAndKey() throws Exception {
                User mockUser = User.builder().build();
                Wannabe mockWannabe = Wannabe.builder().name("Federer").build();

                given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));
                given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.of(mockWannabe));

                doAnswer(inv -> {
                    TotalAnalyses ta = inv.getArgument(0);
                    ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
                    return ta;
                }).when(totalAnalysisRepository).save(any(TotalAnalyses.class));

                given(s3PresignService.generatePutPresignedUrl(any(), any(), any()))
                    .willReturn(PRESIGNED_URL);

                videoService.createFeUploadPresignedUrl(
                    USER_ID, new VideoUploadFeRequest(FILE_NAME, WANNABE_ID, null)
                );

                ArgumentCaptor<String> bucketCaptor = ArgumentCaptor.forClass(String.class);
                ArgumentCaptor<String> keyCaptor    = ArgumentCaptor.forClass(String.class);
                ArgumentCaptor<String> ctCaptor     = ArgumentCaptor.forClass(String.class);
                verify(s3PresignService).generatePutPresignedUrl(
                    bucketCaptor.capture(), keyCaptor.capture(), ctCaptor.capture()
                );
                assertThat(bucketCaptor.getValue()).isEqualTo(TOTAL_BUCKET);
                assertThat(keyCaptor.getValue()).isEqualTo(TOTAL_ID + "/" + FILE_NAME);
                assertThat(ctCaptor.getValue()).isEqualTo("video/mp4");
            }
        }

        @Nested
        @DisplayName("예외 케이스")
        class Failure {

            @Test
            @DisplayName("존재하지 않는 userId → USER_NOT_FOUND")
            void feUpload_userNotFound() {
                given(userRepository.findById(USER_ID)).willReturn(Optional.empty());

                assertThatThrownBy(() -> videoService.createFeUploadPresignedUrl(
                    USER_ID, new VideoUploadFeRequest(FILE_NAME, WANNABE_ID, null)))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.USER_NOT_FOUND));

                verify(totalAnalysisRepository, never()).save(any());
            }

            @Test
            @DisplayName("존재하지 않는 wannabeId → WANNABE_NOT_FOUND")
            void feUpload_wannabeNotFound() {
                given(userRepository.findById(USER_ID)).willReturn(Optional.of(User.builder().build()));
                given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.empty());

                assertThatThrownBy(() -> videoService.createFeUploadPresignedUrl(
                    USER_ID, new VideoUploadFeRequest(FILE_NAME, WANNABE_ID, null)))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.WANNABE_NOT_FOUND));

                verify(totalAnalysisRepository, never()).save(any());
            }

            @Test
            @DisplayName("S3 presign 예외 → S3_PRESIGN_FAILED")
            void feUpload_s3PresignFailed() {
                given(userRepository.findById(USER_ID)).willReturn(Optional.of(User.builder().build()));
                given(wannabeRepository.findById(WANNABE_ID))
                    .willReturn(Optional.of(Wannabe.builder().name("Federer").build()));

                doAnswer(inv -> {
                    TotalAnalyses ta = inv.getArgument(0);
                    ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
                    return ta;
                }).when(totalAnalysisRepository).save(any(TotalAnalyses.class));

                given(s3PresignService.generatePutPresignedUrl(any(), any(), any()))
                    .willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

                assertThatThrownBy(() -> videoService.createFeUploadPresignedUrl(
                    USER_ID, new VideoUploadFeRequest(FILE_NAME, WANNABE_ID, null)))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.S3_PRESIGN_FAILED));
            }
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 2. Presigned URL 발급 - AI (createAiUploadPresignedUrl)
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("AI Presigned URL 발급")
    class AiUpload {

        @Nested
        @DisplayName("정상 케이스")
        class Success {

            @Test
            @DisplayName("SubAnalyses QUEUED 상태로 저장되고 Presigned URL 반환")
            void aiUpload_success() {
                given(totalAnalysisRepository.findById(TOTAL_ID))
                    .willReturn(Optional.of(buildTotalAnalyses()));

                doAnswer(inv -> {
                    SubAnalyses sa = inv.getArgument(0);
                    ReflectionTestUtils.setField(sa, "id", SUB_ID);
                    return sa;
                }).when(subAnalysisRepository).save(any(SubAnalyses.class));

                given(s3PresignService.generatePutPresignedUrl(eq(SUB_BUCKET), anyString(), anyString()))
                    .willReturn(PRESIGNED_URL);

                VideoUploadResponse response = videoService.createAiUploadPresignedUrl(
                    new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST1)
                );

                assertThat(response.analysisId()).isEqualTo(SUB_ID);
                assertThat(response.bucket()).isEqualTo(SUB_BUCKET);
                assertThat(response.s3Key()).isEqualTo(SUB_ID + "/" + FILE_NAME);
                assertThat(response.uploadUrl()).contains("X-Amz-Signature");
            }

            @Test
            @DisplayName("SubAnalyses 에 bestWorst 값이 올바르게 저장된다")
            void aiUpload_correctBestWorst() {
                given(totalAnalysisRepository.findById(TOTAL_ID))
                    .willReturn(Optional.of(buildTotalAnalyses()));

                doAnswer(inv -> {
                    SubAnalyses sa = inv.getArgument(0);
                    ReflectionTestUtils.setField(sa, "id", SUB_ID);
                    return sa;
                }).when(subAnalysisRepository).save(any(SubAnalyses.class));

                given(s3PresignService.generatePutPresignedUrl(eq(SUB_BUCKET), anyString(), anyString()))
                    .willReturn(PRESIGNED_URL);

                videoService.createAiUploadPresignedUrl(
                    new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST2)
                );

                ArgumentCaptor<SubAnalyses> captor = ArgumentCaptor.forClass(SubAnalyses.class);
                verify(subAnalysisRepository).save(captor.capture());
                assertThat(captor.getValue().getBestWorst()).isEqualTo(BestWorst.BEST2);
                assertThat(captor.getValue().getStatus()).isEqualTo(AnalysisStatus.QUEUED);
            }
        }

        @Nested
        @DisplayName("예외 케이스")
        class Failure {

            @Test
            @DisplayName("존재하지 않는 totalAnalysisId → TOTAL_ANALYSIS_NOT_FOUND")
            void aiUpload_totalNotFound() {
                given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.empty());

                assertThatThrownBy(() -> videoService.createAiUploadPresignedUrl(
                    new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST1)))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

                verify(subAnalysisRepository, never()).save(any());
            }

            @Test
            @DisplayName("S3 presign 예외 → S3_PRESIGN_FAILED")
            void aiUpload_s3PresignFailed() {
                given(totalAnalysisRepository.findById(TOTAL_ID))
                    .willReturn(Optional.of(buildTotalAnalyses()));

                doAnswer(inv -> {
                    SubAnalyses sa = inv.getArgument(0);
                    ReflectionTestUtils.setField(sa, "id", SUB_ID);
                    return sa;
                }).when(subAnalysisRepository).save(any(SubAnalyses.class));

                given(s3PresignService.generatePutPresignedUrl(any(), any(), any()))
                    .willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

                assertThatThrownBy(() -> videoService.createAiUploadPresignedUrl(
                    new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST1)))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.S3_PRESIGN_FAILED));
            }
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 3. 업로드 완료 통보 - FE (notifyUploadComplete / TOTAL)
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("업로드 완료 통보 - FE (upload_type: TOTAL)")
    class NotifyUploadCompleteTotal {

        private final VideoUploadCompleteRequest REQUEST = new VideoUploadCompleteRequest(
            TOTAL_S3_KEY, UploadType.TOTAL
        );

        @Nested
        @DisplayName("정상 케이스")
        class Success {

            @Test
            @DisplayName("파일 실재 확인 → UPLOADED 전이 → AI 호출 → PROCESSING 전이 → PROCESSING 반환")
            void totalUploadComplete_success() throws Exception {
                TotalAnalysisUploadInfo info = buildTotalUploadInfo();

                given(analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY)).willReturn(info);
                given(s3PresignService.exists(TOTAL_BUCKET, TOTAL_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(TOTAL_BUCKET, TOTAL_S3_KEY))
                    .willReturn(PRESIGNED_URL);
                doNothing().when(aiClient).startTotalAnalysis(any());
                doNothing().when(analysisService).markTotalAnalysisUploaded(TOTAL_ID);
                doNothing().when(analysisService).markTotalAnalysisProcessing(TOTAL_ID);

                VideoUploadCompleteResponse response = videoService.notifyUploadComplete(USER_ID, REQUEST);

                assertThat(response.analysisId()).isEqualTo(TOTAL_ID);
                assertThat(response.uploadType()).isEqualTo(UploadType.TOTAL);
                assertThat(response.status()).isEqualTo("PROCESSING");
            }

            @Test
            @DisplayName("처리 순서 검증 — UPLOADED 전이 → AI 호출 → PROCESSING 전이 순서 보장")
            void totalUploadComplete_orderVerification() throws Exception {
                TotalAnalysisUploadInfo info = buildTotalUploadInfo();

                given(analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY)).willReturn(info);
                given(s3PresignService.exists(TOTAL_BUCKET, TOTAL_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(TOTAL_BUCKET, TOTAL_S3_KEY))
                    .willReturn(PRESIGNED_URL);

                videoService.notifyUploadComplete(USER_ID, REQUEST);

                var inOrder = inOrder(analysisService, aiClient);
                inOrder.verify(analysisService).markTotalAnalysisUploaded(TOTAL_ID);
                inOrder.verify(aiClient).startTotalAnalysis(any());
                inOrder.verify(analysisService).markTotalAnalysisProcessing(TOTAL_ID);
            }

            @Test
            @DisplayName("AI 에 전달되는 presignedUrl, wannabe 정보가 올바르다")
            void totalUploadComplete_aiRequestBody() throws Exception {
                TotalAnalysisUploadInfo info = buildTotalUploadInfo();

                given(analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY)).willReturn(info);
                given(s3PresignService.exists(TOTAL_BUCKET, TOTAL_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(TOTAL_BUCKET, TOTAL_S3_KEY))
                    .willReturn(PRESIGNED_URL);

                videoService.notifyUploadComplete(USER_ID, REQUEST);

                var aiCaptor = ArgumentCaptor.forClass(
                    com.ssafy.wannabe.common.client.dto.AiTotalStartRequest.class);
                verify(aiClient).startTotalAnalysis(aiCaptor.capture());

                var aiReq = aiCaptor.getValue();
                assertThat(aiReq.totalAnalysisId()).isEqualTo(TOTAL_ID);
                assertThat(aiReq.s3Bucket()).isEqualTo(TOTAL_BUCKET);
                assertThat(aiReq.s3Key()).isEqualTo(TOTAL_S3_KEY);
                assertThat(aiReq.presignedUrl()).isEqualTo(PRESIGNED_URL);
                assertThat(aiReq.wannabeId()).isEqualTo(WANNABE_ID);
                assertThat(aiReq.wannabeName()).isEqualTo("Carlos Alcaraz");
                assertThat(aiReq.wannabeHandedness()).isEqualTo("RIGHT");
                assertThat(aiReq.callbackBaseUrl()).isEqualTo(CALLBACK_URL);
            }
        }

        @Nested
        @DisplayName("예외 케이스")
        class Failure {

            @Test
            @DisplayName("s3Key 로 레코드 없음 → TOTAL_ANALYSIS_NOT_FOUND")
            void totalUploadComplete_recordNotFound() {
                given(analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
                    .willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

                assertThatThrownBy(() -> videoService.notifyUploadComplete(USER_ID, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

                verify(s3PresignService, never()).exists(any(), any());
                verify(aiClient, never()).startTotalAnalysis(any());
            }

            @Test
            @DisplayName("이미 PROCESSING 이상 상태 → UPLOAD_ALREADY_PROCESSING")
            void totalUploadComplete_alreadyProcessing() {
                given(analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
                    .willThrow(new BusinessException(ErrorCode.UPLOAD_ALREADY_PROCESSING));

                assertThatThrownBy(() -> videoService.notifyUploadComplete(USER_ID, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));

                verify(aiClient, never()).startTotalAnalysis(any());
            }

            @Test
            @DisplayName("MinIO 에 파일 없음 → FILE_NOT_UPLOADED")
            void totalUploadComplete_fileNotUploaded() throws Exception {
                given(analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
                    .willReturn(buildTotalUploadInfo());
                given(s3PresignService.exists(TOTAL_BUCKET, TOTAL_S3_KEY)).willReturn(false);

                assertThatThrownBy(() -> videoService.notifyUploadComplete(USER_ID, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.FILE_NOT_UPLOADED));

                verify(analysisService, never()).markTotalAnalysisUploaded(any());
                verify(aiClient, never()).startTotalAnalysis(any());
            }

            @Test
            @DisplayName("AI 호출 실패 → AI_SERVER_ERROR, PROCESSING 전이 미수행")
            void totalUploadComplete_aiServerError() throws Exception {
                given(analysisService.getTotalAnalysisByS3Key(TOTAL_S3_KEY))
                    .willReturn(buildTotalUploadInfo());
                given(s3PresignService.exists(TOTAL_BUCKET, TOTAL_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(TOTAL_BUCKET, TOTAL_S3_KEY))
                    .willReturn(PRESIGNED_URL);
                doThrow(new BusinessException(ErrorCode.AI_SERVER_ERROR))
                    .when(aiClient).startTotalAnalysis(any());

                assertThatThrownBy(() -> videoService.notifyUploadComplete(USER_ID, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.AI_SERVER_ERROR));

                verify(analysisService, never()).markTotalAnalysisProcessing(any());
            }
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 4. 업로드 완료 통보 - AI (notifyUploadComplete / SUB)
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("업로드 완료 통보 - AI (upload_type: SUB)")
    class NotifyUploadCompleteSub {

        private final VideoUploadCompleteRequest REQUEST = new VideoUploadCompleteRequest(
            SUB_S3_KEY, UploadType.SUB
        );

        @Nested
        @DisplayName("정상 케이스")
        class Success {

            @Test
            @DisplayName("파일 실재 확인 → UPLOADED 전이 → AI 호출 → PROCESSING 전이 → PROCESSING 반환")
            void subUploadComplete_success() {
                SubAnalysisUploadInfo info = buildSubUploadInfo();

                given(analysisService.getSubAnalysisByS3Key(SUB_S3_KEY)).willReturn(info);
                given(s3PresignService.exists(SUB_BUCKET, SUB_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(SUB_BUCKET, SUB_S3_KEY))
                    .willReturn(PRESIGNED_URL);
                doNothing().when(aiClient).startSubAnalysis(any(), any());
                doNothing().when(analysisService).markSubAnalysisUploaded(SUB_ID);
                doNothing().when(analysisService).markSubAnalysisProcessing(SUB_ID);

                VideoUploadCompleteResponse response = videoService.notifyUploadComplete(null, REQUEST);

                assertThat(response.analysisId()).isEqualTo(SUB_ID);
                assertThat(response.uploadType()).isEqualTo(UploadType.SUB);
                assertThat(response.status()).isEqualTo("PROCESSING");
            }

            @Test
            @DisplayName("처리 순서 검증 — UPLOADED 전이 → AI 호출 → PROCESSING 전이 순서 보장")
            void subUploadComplete_orderVerification() {
                SubAnalysisUploadInfo info = buildSubUploadInfo();

                given(analysisService.getSubAnalysisByS3Key(SUB_S3_KEY)).willReturn(info);
                given(s3PresignService.exists(SUB_BUCKET, SUB_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(SUB_BUCKET, SUB_S3_KEY))
                    .willReturn(PRESIGNED_URL);

                videoService.notifyUploadComplete(null, REQUEST);

                var inOrder = inOrder(analysisService, aiClient);
                inOrder.verify(analysisService).markSubAnalysisUploaded(SUB_ID);
                inOrder.verify(aiClient).startSubAnalysis(eq(SUB_ID), any());
                inOrder.verify(analysisService).markSubAnalysisProcessing(SUB_ID);
            }

            @Test
            @DisplayName("AI 에 전달되는 sub_analysis_id, best_worst, wannabe 정보가 올바르다")
            void subUploadComplete_aiRequestBody() {
                SubAnalysisUploadInfo info = buildSubUploadInfo();

                given(analysisService.getSubAnalysisByS3Key(SUB_S3_KEY)).willReturn(info);
                given(s3PresignService.exists(SUB_BUCKET, SUB_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(SUB_BUCKET, SUB_S3_KEY))
                    .willReturn(PRESIGNED_URL);

                videoService.notifyUploadComplete(null, REQUEST);

                var aiCaptor = ArgumentCaptor.forClass(
                    com.ssafy.wannabe.common.client.dto.AiSubStartRequest.class);
                verify(aiClient).startSubAnalysis(eq(SUB_ID), aiCaptor.capture());

                var aiReq = aiCaptor.getValue();
                assertThat(aiReq.subAnalysisId()).isEqualTo(SUB_ID);
                assertThat(aiReq.totalAnalysisId()).isEqualTo(TOTAL_ID);
                assertThat(aiReq.s3Bucket()).isEqualTo(SUB_BUCKET);
                assertThat(aiReq.s3Key()).isEqualTo(SUB_S3_KEY);
                assertThat(aiReq.presignedUrl()).isEqualTo(PRESIGNED_URL);
                assertThat(aiReq.bestWorst()).isEqualTo("BEST1");
                assertThat(aiReq.wannabeId()).isEqualTo(WANNABE_ID);
                assertThat(aiReq.wannabeName()).isEqualTo("Carlos Alcaraz");
                assertThat(aiReq.wannabeHandedness()).isEqualTo("RIGHT");
                assertThat(aiReq.callbackBaseUrl()).isEqualTo(CALLBACK_URL);
            }
        }

        @Nested
        @DisplayName("예외 케이스")
        class Failure {

            @Test
            @DisplayName("s3Key 로 레코드 없음 → SUB_ANALYSIS_NOT_FOUND")
            void subUploadComplete_recordNotFound() {
                given(analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
                    .willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

                assertThatThrownBy(() -> videoService.notifyUploadComplete(null, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

                verify(s3PresignService, never()).exists(any(), any());
                verify(aiClient, never()).startSubAnalysis(any(), any());
            }

            @Test
            @DisplayName("이미 PROCESSING 이상 상태 → UPLOAD_ALREADY_PROCESSING")
            void subUploadComplete_alreadyProcessing() {
                given(analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
                    .willThrow(new BusinessException(ErrorCode.UPLOAD_ALREADY_PROCESSING));

                assertThatThrownBy(() -> videoService.notifyUploadComplete(null, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.UPLOAD_ALREADY_PROCESSING));

                verify(aiClient, never()).startSubAnalysis(any(), any());
            }

            @Test
            @DisplayName("MinIO 에 파일 없음 → FILE_NOT_UPLOADED")
            void subUploadComplete_fileNotUploaded() {
                given(analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
                    .willReturn(buildSubUploadInfo());
                given(s3PresignService.exists(SUB_BUCKET, SUB_S3_KEY)).willReturn(false);

                assertThatThrownBy(() -> videoService.notifyUploadComplete(null, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.FILE_NOT_UPLOADED));

                verify(analysisService, never()).markSubAnalysisUploaded(any());
                verify(aiClient, never()).startSubAnalysis(any(), any());
            }

            @Test
            @DisplayName("AI 호출 실패 → AI_SERVER_ERROR, PROCESSING 전이 미수행")
            void subUploadComplete_aiServerError() {
                given(analysisService.getSubAnalysisByS3Key(SUB_S3_KEY))
                    .willReturn(buildSubUploadInfo());
                given(s3PresignService.exists(SUB_BUCKET, SUB_S3_KEY)).willReturn(true);
                given(s3PresignService.generateGetPresignedUrl(SUB_BUCKET, SUB_S3_KEY))
                    .willReturn(PRESIGNED_URL);
                doThrow(new BusinessException(ErrorCode.AI_SERVER_ERROR))
                    .when(aiClient).startSubAnalysis(any(), any());

                assertThatThrownBy(() -> videoService.notifyUploadComplete(null, REQUEST))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.AI_SERVER_ERROR));

                verify(analysisService, never()).markSubAnalysisProcessing(any());
            }
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 헬퍼 메서드
    // ════════════════════════════════════════════════════════════════════════

    private TotalAnalyses buildTotalAnalyses() {
        TotalAnalyses ta = TotalAnalyses.builder()
            .user(User.builder().build())
            .wannabe(Wannabe.builder().name("Federer").build())
            .fileName(FILE_NAME)
            .s3Bucket(TOTAL_BUCKET)
            .s3Key(TOTAL_S3_KEY)
            .contentType("video/mp4")
            .build();
        ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
        return ta;
    }

    private TotalAnalysisUploadInfo buildTotalUploadInfo() throws Exception {
        return new TotalAnalysisUploadInfo(
            TOTAL_ID,
            TOTAL_BUCKET,
            TOTAL_S3_KEY,
            objectMapper.readTree("{\"serve_start_time\":1.23,\"player_index\":0}"),
            WANNABE_ID,
            "Carlos Alcaraz",
            "RIGHT"
        );
    }

    private SubAnalysisUploadInfo buildSubUploadInfo() {
        return new SubAnalysisUploadInfo(
            SUB_ID,
            TOTAL_ID,
            SUB_BUCKET,
            SUB_S3_KEY,
            "BEST1",
            WANNABE_ID,
            "Carlos Alcaraz",
            "RIGHT"
        );
    }
}
