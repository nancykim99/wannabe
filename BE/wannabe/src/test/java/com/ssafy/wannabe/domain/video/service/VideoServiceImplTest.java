package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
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
import org.springframework.test.util.ReflectionTestUtils;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedGetObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedPutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PutObjectPresignRequest;

import java.net.MalformedURLException;
import java.net.URL;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("VideoServiceImpl 단위 테스트")
class VideoServiceImplTest {

    @Mock private VideoRepository videoRepository;
    @Mock private UserRepository userRepository;
    @Mock private WannabeRepository wannabeRepository;
    @Mock private TotalAnalysisRepository totalAnalysisRepository;
    @Mock private SubAnalysisRepository subAnalysisRepository;
    @Mock private S3Presigner s3Presigner;

    @InjectMocks
    private VideoServiceImpl videoService;

    private static final String TOTAL_BUCKET = "total";
    private static final String SUB_BUCKET = "sub";
    private static final UUID USER_ID = UUID.fromString("3fa85f64-5717-4562-b3fc-2c963f66afa6");
    private static final UUID WANNABE_ID = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    private static final UUID TOTAL_ID = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
    private static final UUID SUB_ID = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
    private static final String FILE_NAME = "serve.mp4";

    @BeforeEach
    void setUp() {
        ReflectionTestUtils.setField(videoService, "totalBucket", TOTAL_BUCKET);
        ReflectionTestUtils.setField(videoService, "subBucket", SUB_BUCKET);
    }

    // ─── FE 업로드 ────────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("createFeUploadPresignedUrl 성공")
    class FeSuccess {

        @Test
        @DisplayName("TotalAnalyses가 QUEUED 상태로 저장되고 Presigned URL이 반환된다")
        void shouldSaveTotalAnalysesWithQueuedStatusAndReturnPresignedUrl() throws Exception {
            // given
            User mockUser = User.builder().build();
            Wannabe mockWannabe = Wannabe.builder().name("Federer").build();

            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));
            given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.of(mockWannabe));

            doAnswer(invocation -> {
                TotalAnalyses ta = invocation.getArgument(0);
                ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
                return ta;
            }).when(totalAnalysisRepository).save(any(TotalAnalyses.class));

            PresignedPutObjectRequest presigned = mockPresignedRequest(TOTAL_BUCKET);
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class))).willReturn(presigned);

            VideoUploadFeRequest request = new VideoUploadFeRequest(
                    FILE_NAME, WANNABE_ID,
                    null
            );

            // when
            VideoUploadResponse response = videoService.createFeUploadPresignedUrl(USER_ID, request);

            // then
            assertThat(response.analysisId()).isEqualTo(TOTAL_ID);
            assertThat(response.bucket()).isEqualTo(TOTAL_BUCKET);
            assertThat(response.uploadUrl()).contains("X-Amz-Signature");
            assertThat(response.expiresAt()).isNotNull();
        }

        @Test
        @DisplayName("s3Key가 '{totalAnalysisId}/{fileName}' 형식으로 저장된다")
        void shouldSaveS3KeyInCorrectFormat() throws Exception {
            // given
            User mockUser = User.builder().build();
            Wannabe mockWannabe = Wannabe.builder().name("Federer").build();

            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));
            given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.of(mockWannabe));

            doAnswer(invocation -> {
                TotalAnalyses ta = invocation.getArgument(0);
                ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
                return ta;
            }).when(totalAnalysisRepository).save(any(TotalAnalyses.class));

            PresignedPutObjectRequest presigned1 = mockPresignedRequest(TOTAL_BUCKET);
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class))).willReturn(presigned1);

            VideoUploadFeRequest request = new VideoUploadFeRequest(
                    FILE_NAME, WANNABE_ID,
                    null
            );

            // when
            VideoUploadResponse response = videoService.createFeUploadPresignedUrl(USER_ID, request);

            // then
            String expectedKey = TOTAL_ID + "/" + FILE_NAME;
            assertThat(response.s3Key()).isEqualTo(expectedKey);
        }

        @Test
        @DisplayName("S3Presigner에 total 버킷과 올바른 s3Key가 전달된다")
        void shouldPassCorrectBucketAndKeyToPresigner() throws Exception {
            // given
            User mockUser = User.builder().build();
            Wannabe mockWannabe = Wannabe.builder().name("Federer").build();

            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));
            given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.of(mockWannabe));

            doAnswer(invocation -> {
                TotalAnalyses ta = invocation.getArgument(0);
                ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
                return ta;
            }).when(totalAnalysisRepository).save(any(TotalAnalyses.class));

            PresignedPutObjectRequest presigned2 = mockPresignedRequest(TOTAL_BUCKET);
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class))).willReturn(presigned2);

            VideoUploadFeRequest request = new VideoUploadFeRequest(
                    FILE_NAME, WANNABE_ID,
                    null
            );

            // when
            videoService.createFeUploadPresignedUrl(USER_ID, request);

            // then
            ArgumentCaptor<PutObjectPresignRequest> captor =
                    ArgumentCaptor.forClass(PutObjectPresignRequest.class);
            verify(s3Presigner).presignPutObject(captor.capture());

            assertThat(captor.getValue().putObjectRequest().bucket()).isEqualTo(TOTAL_BUCKET);
            assertThat(captor.getValue().putObjectRequest().key())
                    .isEqualTo(TOTAL_ID + "/" + FILE_NAME);
            assertThat(captor.getValue().putObjectRequest().contentType()).isEqualTo("video/mp4");
        }
    }

    @Nested
    @DisplayName("createFeUploadPresignedUrl 실패")
    class FeFailure {

        @Test
        @DisplayName("존재하지 않는 userId면 USER_NOT_FOUND 예외가 발생한다")
        void shouldThrowUserNotFoundWhenUserDoesNotExist() {
            // given
            given(userRepository.findById(USER_ID)).willReturn(Optional.empty());

            VideoUploadFeRequest request = new VideoUploadFeRequest(
                    FILE_NAME, WANNABE_ID,
                    null
            );

            // when & then
            assertThatThrownBy(() -> videoService.createFeUploadPresignedUrl(USER_ID, request))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.USER_NOT_FOUND));

            verify(totalAnalysisRepository, never()).save(any());
        }

        @Test
        @DisplayName("존재하지 않는 wannabeId면 WANNABE_NOT_FOUND 예외가 발생한다")
        void shouldThrowWannabeNotFoundWhenWannabeDoesNotExist() {
            // given
            User mockUser = User.builder().build();
            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));
            given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.empty());

            VideoUploadFeRequest request = new VideoUploadFeRequest(
                    FILE_NAME, WANNABE_ID,
                    null
            );

            // when & then
            assertThatThrownBy(() -> videoService.createFeUploadPresignedUrl(USER_ID, request))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.WANNABE_NOT_FOUND));

            verify(totalAnalysisRepository, never()).save(any());
        }

        @Test
        @DisplayName("S3Presigner가 예외를 던지면 S3_PRESIGN_FAILED 예외가 발생한다")
        void shouldThrowS3PresignFailedWhenPresignerFails() throws Exception {
            // given
            User mockUser = User.builder().build();
            Wannabe mockWannabe = Wannabe.builder().name("Federer").build();

            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));
            given(wannabeRepository.findById(WANNABE_ID)).willReturn(Optional.of(mockWannabe));

            doAnswer(invocation -> {
                TotalAnalyses ta = invocation.getArgument(0);
                ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
                return ta;
            }).when(totalAnalysisRepository).save(any(TotalAnalyses.class));

            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class)))
                    .willThrow(new RuntimeException("S3 error"));

            VideoUploadFeRequest request = new VideoUploadFeRequest(
                    FILE_NAME, WANNABE_ID,
                    null
            );

            // when & then
            assertThatThrownBy(() -> videoService.createFeUploadPresignedUrl(USER_ID, request))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.S3_PRESIGN_FAILED));
        }
    }

    // ─── AI 업로드 ────────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("createAiUploadPresignedUrl 성공")
    class AiSuccess {

        @Test
        @DisplayName("SubAnalyses가 QUEUED 상태로 저장되고 Presigned URL이 반환된다")
        void shouldSaveSubAnalysesWithQueuedStatusAndReturnPresignedUrl() {
            // given
            TotalAnalyses mockTotal = buildTotalAnalyses();
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.of(mockTotal));

            doAnswer(invocation -> {
                SubAnalyses sa = invocation.getArgument(0);
                ReflectionTestUtils.setField(sa, "id", SUB_ID);
                return sa;
            }).when(subAnalysisRepository).save(any(SubAnalyses.class));

            PresignedPutObjectRequest presigned1 = mockPresignedRequest(SUB_BUCKET);
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class))).willReturn(presigned1);

            VideoUploadAiRequest request = new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST1);

            // when
            VideoUploadResponse response = videoService.createAiUploadPresignedUrl(request);

            // then
            assertThat(response.analysisId()).isEqualTo(SUB_ID);
            assertThat(response.bucket()).isEqualTo(SUB_BUCKET);
            assertThat(response.uploadUrl()).contains("X-Amz-Signature");
        }

        @Test
        @DisplayName("s3Key가 '{subAnalysisId}/{fileName}' 형식으로 저장된다")
        void shouldSaveS3KeyInCorrectFormat() {
            // given
            TotalAnalyses mockTotal = buildTotalAnalyses();
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.of(mockTotal));

            doAnswer(invocation -> {
                SubAnalyses sa = invocation.getArgument(0);
                ReflectionTestUtils.setField(sa, "id", SUB_ID);
                return sa;
            }).when(subAnalysisRepository).save(any(SubAnalyses.class));

            PresignedPutObjectRequest presigned2 = mockPresignedRequest(SUB_BUCKET);
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class))).willReturn(presigned2);

            VideoUploadAiRequest request = new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.WORST1);

            // when
            VideoUploadResponse response = videoService.createAiUploadPresignedUrl(request);

            // then
            String expectedKey = SUB_ID + "/" + FILE_NAME;
            assertThat(response.s3Key()).isEqualTo(expectedKey);
        }

        @Test
        @DisplayName("SubAnalyses에 bestWorst 값이 올바르게 저장된다")
        void shouldSaveCorrectBestWorst() {
            // given
            TotalAnalyses mockTotal = buildTotalAnalyses();
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.of(mockTotal));

            doAnswer(invocation -> {
                SubAnalyses sa = invocation.getArgument(0);
                ReflectionTestUtils.setField(sa, "id", SUB_ID);
                return sa;
            }).when(subAnalysisRepository).save(any(SubAnalyses.class));

            PresignedPutObjectRequest presigned3 = mockPresignedRequest(SUB_BUCKET);
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class))).willReturn(presigned3);

            VideoUploadAiRequest request = new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST2);

            // when
            videoService.createAiUploadPresignedUrl(request);

            // then
            ArgumentCaptor<SubAnalyses> captor = ArgumentCaptor.forClass(SubAnalyses.class);
            verify(subAnalysisRepository).save(captor.capture());
            assertThat(captor.getValue().getBestWorst()).isEqualTo(BestWorst.BEST2);
            assertThat(captor.getValue().getStatus()).isEqualTo(AnalysisStatus.QUEUED);
        }
    }

    @Nested
    @DisplayName("createAiUploadPresignedUrl 실패")
    class AiFailure {

        @Test
        @DisplayName("존재하지 않는 totalAnalysisId면 TOTAL_ANALYSIS_NOT_FOUND 예외가 발생한다")
        void shouldThrowTotalAnalysisNotFoundWhenTotalDoesNotExist() {
            // given
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.empty());

            VideoUploadAiRequest request = new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST1);

            // when & then
            assertThatThrownBy(() -> videoService.createAiUploadPresignedUrl(request))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

            verify(subAnalysisRepository, never()).save(any());
        }

        @Test
        @DisplayName("S3Presigner가 예외를 던지면 S3_PRESIGN_FAILED 예외가 발생한다")
        void shouldThrowS3PresignFailedWhenPresignerFails() {
            // given
            TotalAnalyses mockTotal = buildTotalAnalyses();
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.of(mockTotal));

            doAnswer(invocation -> {
                SubAnalyses sa = invocation.getArgument(0);
                ReflectionTestUtils.setField(sa, "id", SUB_ID);
                return sa;
            }).when(subAnalysisRepository).save(any(SubAnalyses.class));

            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class)))
                    .willThrow(new RuntimeException("S3 error"));

            VideoUploadAiRequest request = new VideoUploadAiRequest(FILE_NAME, TOTAL_ID, BestWorst.BEST1);

            // when & then
            assertThatThrownBy(() -> videoService.createAiUploadPresignedUrl(request))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.S3_PRESIGN_FAILED));
        }
    }

    // ─── USER 다운로드 ───────────────────────────────────────────────────────────

    @Nested
    @DisplayName("getDownloadPresignedUrl - USER 요청 성공")
    class UserDownloadSuccess {

        @Test
        @DisplayName("BEST1 SubAnalyses 조회 후 sub 버킷 Presigned URL이 반환된다")
        void shouldReturnSubBucketPresignedUrlForUser() throws Exception {
            // given
            SubAnalyses mockSub = buildSubAnalyses();
            given(subAnalysisRepository.findFirstByTotalAnalysisIdAndBestWorst(TOTAL_ID, BestWorst.BEST1))
                    .willReturn(Optional.of(mockSub));

            PresignedGetObjectRequest presigned = mockGetPresignedRequest(SUB_BUCKET);
            given(s3Presigner.presignGetObject(any(GetObjectPresignRequest.class))).willReturn(presigned);

            // when
            var response = videoService.getDownloadPresignedUrl(TOTAL_ID, USER_ID, null);

            // then
            assertThat(response.videoId()).isEqualTo(SUB_ID);
            assertThat(response.presignedUrl()).contains("X-Amz-Signature");
            assertThat(response.expiresAt()).isNotNull();
        }

        @Test
        @DisplayName("S3Presigner에 sub 버킷과 올바른 s3Key가 전달된다")
        void shouldPassSubBucketAndKeyToPresigner() throws Exception {
            // given
            SubAnalyses mockSub = buildSubAnalyses();
            given(subAnalysisRepository.findFirstByTotalAnalysisIdAndBestWorst(TOTAL_ID, BestWorst.BEST1))
                    .willReturn(Optional.of(mockSub));

            PresignedGetObjectRequest presigned = mockGetPresignedRequest(SUB_BUCKET);
            given(s3Presigner.presignGetObject(any(GetObjectPresignRequest.class))).willReturn(presigned);

            // when
            videoService.getDownloadPresignedUrl(TOTAL_ID, USER_ID, null);

            // then
            ArgumentCaptor<GetObjectPresignRequest> captor =
                    ArgumentCaptor.forClass(GetObjectPresignRequest.class);
            verify(s3Presigner).presignGetObject(captor.capture());

            assertThat(captor.getValue().getObjectRequest().bucket()).isEqualTo(SUB_BUCKET);
            assertThat(captor.getValue().getObjectRequest().key()).isEqualTo(SUB_ID + "/" + FILE_NAME);
        }
    }

    @Nested
    @DisplayName("getDownloadPresignedUrl - USER 요청 실패")
    class UserDownloadFailure {

        @Test
        @DisplayName("BEST1 SubAnalyses가 없으면 SUB_ANALYSIS_NOT_FOUND 예외가 발생한다")
        void shouldThrowSubAnalysisNotFoundWhenBest1DoesNotExist() {
            // given
            given(subAnalysisRepository.findFirstByTotalAnalysisIdAndBestWorst(TOTAL_ID, BestWorst.BEST1))
                    .willReturn(Optional.empty());

            // when & then
            assertThatThrownBy(() -> videoService.getDownloadPresignedUrl(TOTAL_ID, USER_ID, null))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
        }

        @Test
        @DisplayName("S3Presigner가 예외를 던지면 S3_PRESIGN_FAILED 예외가 발생한다")
        void shouldThrowS3PresignFailedWhenPresignerFails() {
            // given
            SubAnalyses mockSub = buildSubAnalyses();
            given(subAnalysisRepository.findFirstByTotalAnalysisIdAndBestWorst(TOTAL_ID, BestWorst.BEST1))
                    .willReturn(Optional.of(mockSub));
            given(s3Presigner.presignGetObject(any(GetObjectPresignRequest.class)))
                    .willThrow(new RuntimeException("S3 error"));

            // when & then
            assertThatThrownBy(() -> videoService.getDownloadPresignedUrl(TOTAL_ID, USER_ID, null))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.S3_PRESIGN_FAILED));
        }
    }

    // ─── AI 다운로드 ─────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("getDownloadPresignedUrl - AI 요청 성공")
    class AiDownloadSuccess {

        @Test
        @DisplayName("TotalAnalyses 조회 후 total 버킷 Presigned URL이 반환된다")
        void shouldReturnTotalBucketPresignedUrlForAi() throws Exception {
            // given
            TotalAnalyses mockTotal = buildTotalAnalyses();
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.of(mockTotal));

            PresignedGetObjectRequest presigned = mockGetPresignedRequest(TOTAL_BUCKET);
            given(s3Presigner.presignGetObject(any(GetObjectPresignRequest.class))).willReturn(presigned);

            // when
            var response = videoService.getDownloadPresignedUrl(TOTAL_ID, null, "test-ai-key");

            // then
            assertThat(response.videoId()).isEqualTo(TOTAL_ID);
            assertThat(response.presignedUrl()).contains("X-Amz-Signature");
            assertThat(response.expiresAt()).isNotNull();
        }

        @Test
        @DisplayName("S3Presigner에 total 버킷과 올바른 s3Key가 전달된다")
        void shouldPassTotalBucketAndKeyToPresigner() throws Exception {
            // given
            TotalAnalyses mockTotal = buildTotalAnalyses();
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.of(mockTotal));

            PresignedGetObjectRequest presigned = mockGetPresignedRequest(TOTAL_BUCKET);
            given(s3Presigner.presignGetObject(any(GetObjectPresignRequest.class))).willReturn(presigned);

            // when
            videoService.getDownloadPresignedUrl(TOTAL_ID, null, "test-ai-key");

            // then
            ArgumentCaptor<GetObjectPresignRequest> captor =
                    ArgumentCaptor.forClass(GetObjectPresignRequest.class);
            verify(s3Presigner).presignGetObject(captor.capture());

            assertThat(captor.getValue().getObjectRequest().bucket()).isEqualTo(TOTAL_BUCKET);
            assertThat(captor.getValue().getObjectRequest().key()).isEqualTo(TOTAL_ID + "/" + FILE_NAME);
        }
    }

    @Nested
    @DisplayName("getDownloadPresignedUrl - AI 요청 실패")
    class AiDownloadFailure {

        @Test
        @DisplayName("TotalAnalyses가 없으면 TOTAL_ANALYSIS_NOT_FOUND 예외가 발생한다")
        void shouldThrowTotalAnalysisNotFoundWhenTotalDoesNotExist() {
            // given
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.empty());

            // when & then
            assertThatThrownBy(() -> videoService.getDownloadPresignedUrl(TOTAL_ID, null, "test-ai-key"))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));
        }

        @Test
        @DisplayName("S3Presigner가 예외를 던지면 S3_PRESIGN_FAILED 예외가 발생한다")
        void shouldThrowS3PresignFailedWhenPresignerFails() {
            // given
            TotalAnalyses mockTotal = buildTotalAnalyses();
            given(totalAnalysisRepository.findById(TOTAL_ID)).willReturn(Optional.of(mockTotal));
            given(s3Presigner.presignGetObject(any(GetObjectPresignRequest.class)))
                    .willThrow(new RuntimeException("S3 error"));

            // when & then
            assertThatThrownBy(() -> videoService.getDownloadPresignedUrl(TOTAL_ID, null, "test-ai-key"))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.S3_PRESIGN_FAILED));
        }
    }

    // ─── 헬퍼 메서드 ─────────────────────────────────────────────────────────────

    private TotalAnalyses buildTotalAnalyses() {
        TotalAnalyses ta = TotalAnalyses.builder()
                .user(User.builder().build())
                .wannabe(Wannabe.builder().name("Federer").build())
                .fileName(FILE_NAME)
                .s3Bucket(TOTAL_BUCKET)
                .s3Key(TOTAL_ID + "/" + FILE_NAME)
                .contentType("video/mp4")
                .build();
        ReflectionTestUtils.setField(ta, "id", TOTAL_ID);
        return ta;
    }

    private SubAnalyses buildSubAnalyses() {
        TotalAnalyses mockTotal = buildTotalAnalyses();
        SubAnalyses sa = SubAnalyses.builder()
                .totalAnalysis(mockTotal)
                .fileName(FILE_NAME)
                .s3Bucket(SUB_BUCKET)
                .s3Key(SUB_ID + "/" + FILE_NAME)
                .contentType("video/mp4")
                .bestWorst(BestWorst.BEST1)
                .build();
        ReflectionTestUtils.setField(sa, "id", SUB_ID);
        return sa;
    }

    private PresignedPutObjectRequest mockPresignedRequest(String bucket) {
        try {
            URL url = new URL("http://localhost:9000/" + bucket + "/mock-key?X-Amz-Signature=mocksig");
            PresignedPutObjectRequest mock = mock(PresignedPutObjectRequest.class);
            given(mock.url()).willReturn(url);
            given(mock.expiration()).willReturn(Instant.now().plusSeconds(300));
            return mock;
        } catch (MalformedURLException e) {
            throw new RuntimeException(e);
        }
    }

    private PresignedGetObjectRequest mockGetPresignedRequest(String bucket) {
        try {
            URL url = new URL("http://localhost:9000/" + bucket + "/mock-key?X-Amz-Signature=mocksig");
            PresignedGetObjectRequest mock = mock(PresignedGetObjectRequest.class);
            given(mock.url()).willReturn(url);
            given(mock.expiration()).willReturn(Instant.now().plusSeconds(3600));
            given(mock.signedHeaders()).willReturn(Map.of());
            return mock;
        } catch (MalformedURLException e) {
            throw new RuntimeException(e);
        }
    }
}
