package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.entity.Video;
import com.ssafy.wannabe.domain.video.entity.enums.VideoKind;
import com.ssafy.wannabe.domain.video.entity.enums.VideoStatus;
import com.ssafy.wannabe.domain.video.repository.VideoRepository;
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
import software.amazon.awssdk.services.s3.presigner.model.PresignedPutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PutObjectPresignRequest;

import java.net.MalformedURLException;
import java.net.URL;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("VideoServiceImpl 단위 테스트")
class VideoServiceImplTest {

    @Mock
    private VideoRepository videoRepository;

    @Mock
    private UserRepository userRepository;

    @Mock
    private S3Presigner s3Presigner;

    @InjectMocks
    private VideoServiceImpl videoService;

    private static final String TARGET_BUCKET = "target";
    private static final String WANNABES_BUCKET = "wannabes";
    private static final UUID USER_ID = UUID.fromString("3fa85f64-5717-4562-b3fc-2c963f66afa6");
    private static final UUID VIDEO_ID = UUID.randomUUID();
    private static final String FILE_NAME = "swing.mp4";

    @BeforeEach
    void setUp() {
        // @Value 필드 주입 대체
        ReflectionTestUtils.setField(videoService, "targetBucket", TARGET_BUCKET);
        ReflectionTestUtils.setField(videoService, "wannabesBucket", WANNABES_BUCKET);
    }

    @Nested
    @DisplayName("createUploadPresignedUrl 성공")
    class Success {

        @Test
        @DisplayName("Video 레코드가 UPLOADING 상태로 저장되고 Presigned URL이 반환된다")
        void shouldSaveVideoWithUploadingStatusAndReturnPresignedUrl() throws MalformedURLException {
            // given
            User mockUser = User.builder().build();
            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));

            // save() 시 Hibernate의 UUID 생성을 시뮬레이션
            doAnswer(invocation -> {
                Video video = invocation.getArgument(0);
                ReflectionTestUtils.setField(video, "id", VIDEO_ID);
                return video;
            }).when(videoRepository).save(any(Video.class));

            String expectedS3Key = VIDEO_ID + "/" + FILE_NAME;
            URL mockUrl = new URL("http://localhost:9000/" + TARGET_BUCKET + "/" + expectedS3Key
                    + "?X-Amz-Signature=mocksig");
            Instant mockExpiry = Instant.now().plusSeconds(900);

            PresignedPutObjectRequest presignedRequest = mock(PresignedPutObjectRequest.class);
            given(presignedRequest.url()).willReturn(mockUrl);
            given(presignedRequest.expiration()).willReturn(mockExpiry);
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class)))
                    .willReturn(presignedRequest);

            VideoUploadRequest request = buildRequest(FILE_NAME,
                    VideoUploadRequest.VideoKindRequest.TARGET);

            // when
            VideoUploadResponse response = videoService.createUploadPresignedUrl(USER_ID, request);

            // then
            assertThat(response.videoId()).isEqualTo(VIDEO_ID);
            assertThat(response.uploadUrl()).isEqualTo(mockUrl.toString());
            assertThat(response.expiresAt()).isEqualTo(mockExpiry);
        }

        @Test
        @DisplayName("Video는 UPLOADING 상태로, s3Key는 'videos/{videoId}/{fileName}' 형식으로 저장된다")
        void shouldSaveVideoWithCorrectStatusAndS3Key() {
            // given
            User mockUser = User.builder().build();
            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));

            doAnswer(invocation -> {
                Video video = invocation.getArgument(0);
                ReflectionTestUtils.setField(video, "id", VIDEO_ID);
                return video;
            }).when(videoRepository).save(any(Video.class));

            PresignedPutObjectRequest presignedRequest = mockPresignedRequest();
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class)))
                    .willReturn(presignedRequest);

            VideoUploadRequest request = buildRequest(FILE_NAME,
                    VideoUploadRequest.VideoKindRequest.TARGET);

            // when
            videoService.createUploadPresignedUrl(USER_ID, request);

            // then: ArgumentCaptor로 save()에 전달된 Video 엔티티의 최종 상태 검증
            ArgumentCaptor<Video> videoCaptor = ArgumentCaptor.forClass(Video.class);
            verify(videoRepository).save(videoCaptor.capture());

            Video savedVideo = videoCaptor.getValue();
            assertThat(savedVideo.getStatus()).isEqualTo(VideoStatus.UPLOADING);
            assertThat(savedVideo.getS3Key()).isEqualTo(VIDEO_ID + "/" + FILE_NAME);
            assertThat(savedVideo.getS3Bucket()).isEqualTo(TARGET_BUCKET);
            assertThat(savedVideo.getContentType()).isEqualTo("video/mp4");
            assertThat(savedVideo.getKind()).isEqualTo(VideoKind.ANALYSIS_TARGET);
        }

        @Test
        @DisplayName("kind=WANNABES 는 VideoKind.REFERENCE 로 매핑된다")
        void shouldMapWannabesKindToReference() {
            // given
            User mockUser = User.builder().build();
            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));

            doAnswer(invocation -> {
                Video video = invocation.getArgument(0);
                ReflectionTestUtils.setField(video, "id", VIDEO_ID);
                return video;
            }).when(videoRepository).save(any(Video.class));

            PresignedPutObjectRequest presignedReq = mockPresignedRequest();
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class)))
                    .willReturn(presignedReq);

            VideoUploadRequest request = buildRequest(FILE_NAME,
                    VideoUploadRequest.VideoKindRequest.WANNABES);

            // when
            videoService.createUploadPresignedUrl(USER_ID, request);

            // then
            ArgumentCaptor<Video> captor = ArgumentCaptor.forClass(Video.class);
            verify(videoRepository).save(captor.capture());
            assertThat(captor.getValue().getKind()).isEqualTo(VideoKind.REFERENCE);
        }

        @Test
        @DisplayName("S3Presigner에 전달되는 PutObjectRequest에 bucket, key, content-type이 올바르게 설정된다")
        void shouldPassCorrectPutObjectRequestToPresigner() {
            // given
            User mockUser = User.builder().build();
            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));

            doAnswer(invocation -> {
                Video video = invocation.getArgument(0);
                ReflectionTestUtils.setField(video, "id", VIDEO_ID);
                return video;
            }).when(videoRepository).save(any(Video.class));

            PresignedPutObjectRequest presignedReq = mockPresignedRequest();
            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class)))
                    .willReturn(presignedReq);

            VideoUploadRequest request = buildRequest(FILE_NAME,
                    VideoUploadRequest.VideoKindRequest.TARGET);

            // when
            videoService.createUploadPresignedUrl(USER_ID, request);

            // then: presignPutObject 호출 시 PutObjectPresignRequest 내용 검증
            ArgumentCaptor<PutObjectPresignRequest> presignCaptor =
                    ArgumentCaptor.forClass(PutObjectPresignRequest.class);
            verify(s3Presigner).presignPutObject(presignCaptor.capture());

            PutObjectPresignRequest capturedPresignReq = presignCaptor.getValue();
            assertThat(capturedPresignReq.putObjectRequest().bucket()).isEqualTo(TARGET_BUCKET);
            assertThat(capturedPresignReq.putObjectRequest().key())
                    .isEqualTo(VIDEO_ID + "/" + FILE_NAME);
            assertThat(capturedPresignReq.putObjectRequest().contentType()).isEqualTo("video/mp4");
        }
    }

    @Nested
    @DisplayName("createUploadPresignedUrl 실패")
    class Failure {

        @Test
        @DisplayName("존재하지 않는 userId면 USER_NOT_FOUND 예외가 발생한다")
        void shouldThrowUserNotFoundWhenUserDoesNotExist() {
            // given
            given(userRepository.findById(USER_ID)).willReturn(Optional.empty());

            VideoUploadRequest request = buildRequest(FILE_NAME,
                    VideoUploadRequest.VideoKindRequest.TARGET);

            // when & then
            assertThatThrownBy(() -> videoService.createUploadPresignedUrl(USER_ID, request))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.USER_NOT_FOUND));

            verify(videoRepository, never()).save(any());
            verify(s3Presigner, never()).presignPutObject(any(PutObjectPresignRequest.class));
        }

        @Test
        @DisplayName("S3Presigner가 예외를 던지면 S3_PRESIGN_FAILED 예외가 발생한다")
        void shouldThrowS3PresignFailedWhenPresignerFails() {
            // given
            User mockUser = User.builder().build();
            given(userRepository.findById(USER_ID)).willReturn(Optional.of(mockUser));

            doAnswer(invocation -> {
                Video video = invocation.getArgument(0);
                ReflectionTestUtils.setField(video, "id", VIDEO_ID);
                return video;
            }).when(videoRepository).save(any(Video.class));

            given(s3Presigner.presignPutObject(any(PutObjectPresignRequest.class)))
                    .willThrow(new RuntimeException("S3 connection error"));

            VideoUploadRequest request = buildRequest(FILE_NAME,
                    VideoUploadRequest.VideoKindRequest.TARGET);

            // when & then
            assertThatThrownBy(() -> videoService.createUploadPresignedUrl(USER_ID, request))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(ex -> assertThat(((BusinessException) ex).getErrorCode())
                            .isEqualTo(ErrorCode.S3_PRESIGN_FAILED));
        }
    }

    // ─── 헬퍼 메서드 ─────────────────────────────────────────────────────────────

    private VideoUploadRequest buildRequest(String fileName,
                                            VideoUploadRequest.VideoKindRequest kind) {
        // record는 정규 생성자로 직접 생성
        return new VideoUploadRequest(fileName, kind);
    }

    private PresignedPutObjectRequest mockPresignedRequest() {
        try {
            URL url = new URL("http://localhost:9000/videos/mock-key?X-Amz-Signature=mocksig");
            PresignedPutObjectRequest mock = mock(PresignedPutObjectRequest.class);
            given(mock.url()).willReturn(url);
            given(mock.expiration()).willReturn(Instant.now().plusSeconds(900));
            return mock;
        } catch (MalformedURLException e) {
            throw new RuntimeException(e);
        }
    }
}
