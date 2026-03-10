package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.entity.Video;
import com.ssafy.wannabe.domain.video.entity.enums.VideoStatus;
import com.ssafy.wannabe.domain.video.repository.VideoRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedGetObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedPutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PutObjectPresignRequest;

import java.time.Duration;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class VideoServiceImpl implements VideoService {

    private static final String CONTENT_TYPE = "video/mp4";
    private static final Duration PRESIGN_DURATION = Duration.ofMinutes(15);

    private final VideoRepository videoRepository;
    private final UserRepository userRepository;
    private final S3Presigner s3Presigner;

    @Value("${cloud.aws.s3.bucket.target}")
    private String targetBucket;

    @Value("${cloud.aws.s3.bucket.wannabes}")
    private String wannabesBucket;

    private String resolveBucket(VideoUploadRequest.VideoKindRequest kind) {
        return kind == VideoUploadRequest.VideoKindRequest.TARGET ? targetBucket : wannabesBucket;
    }

    @Override
    @Transactional
    public VideoUploadResponse createUploadPresignedUrl(UUID userId, VideoUploadRequest request) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));

        String bucket = resolveBucket(request.kind());

        // 1. Video 레코드 생성 (상태: UPLOADING) - s3Key는 ID 확정 후 업데이트
        Video video = Video.builder()
                .user(user)
                .kind(request.kind().toVideoKind())
                .fileName(request.fileName())
                .s3Bucket(bucket)
                .s3Key("pending")           // ID 생성 전 임시값; 아래서 즉시 교체
                .contentType(CONTENT_TYPE)
                .build();

        video.updateStatus(VideoStatus.UPLOADING);
        videoRepository.save(video);    // Hibernate가 UUID를 생성하여 video.getId() 확정

        // 2. S3 Key 확정: {videoId}/{fileName}
        String s3Key = video.getId() + "/" + request.fileName();
        video.updateS3Key(s3Key);       // dirty-checking으로 트랜잭션 커밋 시 반영

        // 3. Presigned PUT URL 생성
        PutObjectRequest putObjectRequest = PutObjectRequest.builder()
                .bucket(bucket)
                .key(s3Key)
                .contentType(CONTENT_TYPE)
                .build();

        PutObjectPresignRequest presignRequest = PutObjectPresignRequest.builder()
                .signatureDuration(PRESIGN_DURATION)
                .putObjectRequest(putObjectRequest)
                .build();

        PresignedPutObjectRequest presigned;
        try {
            presigned = s3Presigner.presignPutObject(presignRequest);
        } catch (Exception e) {
            throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
        }

        return new VideoUploadResponse(
                video.getId(),
                presigned.url().toString(),
                presigned.expiration()
        );
    }

    @Override
    @Transactional(readOnly = true)
    public VideoDownloadResponse getDownloadPresignedUrl(UUID videoId) {
        Video video = videoRepository.findById(videoId)
                .orElseThrow(() -> new BusinessException(ErrorCode.VIDEO_NOT_FOUND));

        GetObjectRequest getObjectRequest = GetObjectRequest.builder()
                .bucket(video.getS3Bucket())
                .key(video.getS3Key())
                .build();

        GetObjectPresignRequest presignRequest = GetObjectPresignRequest.builder()
                .signatureDuration(Duration.ofHours(1))
                .getObjectRequest(getObjectRequest)
                .build();

        PresignedGetObjectRequest presigned;
        try {
            presigned = s3Presigner.presignGetObject(presignRequest);
        } catch (Exception e) {
            throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
        }

        Map<String, String> requiredHeaders = presigned.signedHeaders().entrySet().stream()
                .collect(Collectors.toMap(Map.Entry::getKey, e -> String.join(", ", e.getValue())));

        return new VideoDownloadResponse(
                video.getId(),
                presigned.url().toString(),
                requiredHeaders,
                presigned.expiration().atOffset(ZoneOffset.UTC)
        );
    }
}
