package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.common.client.AiClient;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.entity.Video;
import com.ssafy.wannabe.domain.video.repository.VideoRepository;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import com.ssafy.wannabe.domain.wannabe.repository.WannabeRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import lombok.extern.slf4j.Slf4j;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedGetObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedPutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PutObjectPresignRequest;
import com.ssafy.wannabe.common.client.dto.AiSubStartRequest;
import com.ssafy.wannabe.common.client.dto.AiTotalStartRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisUploadInfo;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest.UploadType;

import java.time.Duration;
import java.time.ZoneOffset;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class VideoServiceImpl implements VideoService {

    private static final String CONTENT_TYPE = "video/mp4";
    private static final Duration PRESIGN_DURATION = Duration.ofSeconds(300);

    private final VideoRepository videoRepository;
    private final UserRepository userRepository;
    private final WannabeRepository wannabeRepository;
    private final TotalAnalysisRepository totalAnalysisRepository;
    private final SubAnalysisRepository subAnalysisRepository;

    private final AnalysisService analysisService;

    // ── 공통 컴포넌트 ──────────────────────────────────────────────────
    private final S3Presigner s3Presigner;
    private final S3PresignService s3PresignService;
    private final AiClient aiClient;

    @Value("${cloud.aws.s3.bucket.total}")
    private String totalBucket;

    @Value("${cloud.aws.s3.bucket.sub}")
    private String subBucket;

    @Value("${server.callback-base-url}")
    private String callbackBaseUrl;

    @Override
    @Transactional
    public VideoUploadResponse createFeUploadPresignedUrl(UUID userId, VideoUploadFeRequest request) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));

        Wannabe wannabe = wannabeRepository.findById(request.wannabeId())
                .orElseThrow(() -> new BusinessException(ErrorCode.WANNABE_NOT_FOUND));

        // 1. TotalAnalyses 레코드 생성 (s3Key는 ID 확정 후 업데이트)
        TotalAnalyses totalAnalyses = TotalAnalyses.builder()
                .user(user)
                .wannabe(wannabe)
                .fileName(request.fileName())
                .s3Bucket(totalBucket)
                .s3Key("pending")
                .contentType(CONTENT_TYPE)
                .build();

        totalAnalysisRepository.save(totalAnalyses);

        // 2. S3 Key 확정: {totalAnalysisId}/{fileName}
        String s3Key = totalAnalyses.getId() + "/" + request.fileName();
        totalAnalyses.updateS3Key(s3Key);

        // 3. player_info 저장
        if (request.playerInfo() != null) {
            totalAnalyses.updatePlayerInfo(request.playerInfo());
        }

        // 4. Presigned PUT URL 생성
        PresignedPutObjectRequest presigned = generatePutPresignedUrl(totalBucket, s3Key);

        return new VideoUploadResponse(
                totalAnalyses.getId(),
                totalBucket,
                s3Key,
                presigned.url().toString(),
                Map.of("Content-Type", CONTENT_TYPE),
                presigned.expiration()
        );
    }

    @Override
    @Transactional
    public VideoUploadResponse createAiUploadPresignedUrl(VideoUploadAiRequest request) {
        TotalAnalyses totalAnalyses = totalAnalysisRepository.findById(request.totalAnalysisId())
                .orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

        // 1. SubAnalyses 레코드 생성 (s3Key는 ID 확정 후 업데이트)
        SubAnalyses subAnalyses = SubAnalyses.builder()
                .totalAnalysis(totalAnalyses)
                .fileName(request.fileName())
                .s3Bucket(subBucket)
                .s3Key("pending")
                .contentType(CONTENT_TYPE)
                .bestWorst(request.bestWorst())
                .build();

        subAnalysisRepository.save(subAnalyses);

        // 2. S3 Key 확정: {subAnalysisId}/{fileName}
        String s3Key = subAnalyses.getId() + "/" + request.fileName();
        subAnalyses.updateS3Key(s3Key);

        // 3. Presigned PUT URL 생성
        PresignedPutObjectRequest presigned = generatePutPresignedUrl(subBucket, s3Key);

        return new VideoUploadResponse(
                subAnalyses.getId(),
                subBucket,
                s3Key,
                presigned.url().toString(),
                Map.of("Content-Type", CONTENT_TYPE),
                presigned.expiration()
        );
    }

    private PresignedPutObjectRequest generatePutPresignedUrl(String bucket, String s3Key) {
        PutObjectRequest putObjectRequest = PutObjectRequest.builder()
                .bucket(bucket)
                .key(s3Key)
                .contentType(CONTENT_TYPE)
                .build();

        PutObjectPresignRequest presignRequest = PutObjectPresignRequest.builder()
                .signatureDuration(PRESIGN_DURATION)
                .putObjectRequest(putObjectRequest)
                .build();

        try {
            return s3Presigner.presignPutObject(presignRequest);
        } catch (Exception e) {
            throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
        }
    }

    @Override
    public VideoDownloadResponse getDownloadPresignedUrl(UUID videoId, UUID userId, String aiKey) {
        if (userId != null) {
            return generateUserDownloadPresignedUrl(videoId);
        }
        return generateAiDownloadPresignedUrl(videoId);
    }

    private VideoDownloadResponse generateUserDownloadPresignedUrl(UUID videoId) {
        SubAnalyses subAnalyses = subAnalysisRepository
                .findFirstByTotalAnalysisIdAndBestWorst(videoId, BestWorst.BEST1)
                .orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

        PresignedGetObjectRequest presigned = generateGetPresignedUrl(subBucket, subAnalyses.getS3Key());

        return buildDownloadResponse(subAnalyses.getId(), presigned);
    }

    private VideoDownloadResponse generateAiDownloadPresignedUrl(UUID videoId) {
        TotalAnalyses totalAnalyses = totalAnalysisRepository.findById(videoId)
                .orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

        PresignedGetObjectRequest presigned = generateGetPresignedUrl(totalBucket, totalAnalyses.getS3Key());

        return buildDownloadResponse(totalAnalyses.getId(), presigned);
    }

    private PresignedGetObjectRequest generateGetPresignedUrl(String bucket, String s3Key) {
        GetObjectRequest getObjectRequest = GetObjectRequest.builder()
                .bucket(bucket)
                .key(s3Key)
                .build();

        GetObjectPresignRequest presignRequest = GetObjectPresignRequest.builder()
                .signatureDuration(Duration.ofSeconds(3600))
                .getObjectRequest(getObjectRequest)
                .build();

        try {
            return s3Presigner.presignGetObject(presignRequest);
        } catch (Exception e) {
            throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
        }
    }

    private VideoDownloadResponse buildDownloadResponse(UUID id, PresignedGetObjectRequest presigned) {
        Map<String, String> requiredHeaders = presigned.signedHeaders().entrySet().stream()
                .collect(Collectors.toMap(Map.Entry::getKey, e -> String.join(", ", e.getValue())));

        return new VideoDownloadResponse(
                id,
                presigned.url().toString(),
                requiredHeaders,
                presigned.expiration().atOffset(ZoneOffset.UTC)
        );
    }

    // ── 업로드 완료 통보 (FE / AI 공통) ───────────────────────────────

    /**
     * FE 또는 AI 가 MinIO 업로드를 마친 뒤 BE 에 완료를 통보한다.
     * 처리 흐름:
     * ① s3Key 로 분석 레코드 조회 + 중복 요청(PROCESSING 이상) 검증
     * ② MinIO headObject 로 파일 실재 확인 → 없으면 404
     * ③ status → UPLOADED
     * ④ Presigned GET URL 생성 (AI 다운로드용)
     * ⑤ AI 서버에 분석 시작 동기 호출 (202 응답 확인)
     * ⑥ status → PROCESSING
     */
    @Override
    @Transactional
    public VideoUploadCompleteResponse notifyUploadComplete(UUID userId, VideoUploadCompleteRequest request) {
        if (request.uploadType() == UploadType.TOTAL) {
            return handleTotalUploadComplete(request.s3Key());
        } else {
            return handleSubUploadComplete(request.s3Key());
        }
    }

    private VideoUploadCompleteResponse handleTotalUploadComplete(String s3Key) {
        // ① 레코드 조회 + 상태 검증
        TotalAnalysisUploadInfo info = analysisService.getTotalAnalysisByS3Key(s3Key);

        // ② MinIO 파일 실재 확인
        if (!s3PresignService.exists(info.s3Bucket(), info.s3Key())) {
            log.warn("[VideoService] MinIO 파일 미존재 bucket={}, key={}", info.s3Bucket(), info.s3Key());
            throw new BusinessException(ErrorCode.FILE_NOT_UPLOADED);
        }

        // ③ status → UPLOADED
        analysisService.markTotalAnalysisUploaded(info.id());

        // ④ Presigned GET URL 생성
        String presignedGetUrl = s3PresignService.generateGetPresignedUrl(info.s3Bucket(), info.s3Key());

        // ⑤ AI 서버 동기 호출
        aiClient.startTotalAnalysis(new AiTotalStartRequest(
            info.id(),
            info.s3Bucket(),
            info.s3Key(),
            presignedGetUrl,
            info.playerInfo(),
            info.wannabeId(),
            info.wannabeName(),
            info.wannabeHandedness(),
            callbackBaseUrl
        ));

        // ⑥ status → PROCESSING
        analysisService.markTotalAnalysisProcessing(info.id());

        log.info("[VideoService] 전체 분석 시작 완료 totalAnalysisId={}", info.id());
        return VideoUploadCompleteResponse.of(info.id(), UploadType.TOTAL);
    }

    private VideoUploadCompleteResponse handleSubUploadComplete(String s3Key) {
        // ① 레코드 조회 + 상태 검증
        SubAnalysisUploadInfo info = analysisService.getSubAnalysisByS3Key(s3Key);

        // ② MinIO 파일 실재 확인
        if (!s3PresignService.exists(info.s3Bucket(), info.s3Key())) {
            log.warn("[VideoService] MinIO 파일 미존재 bucket={}, key={}", info.s3Bucket(), info.s3Key());
            throw new BusinessException(ErrorCode.FILE_NOT_UPLOADED);
        }

        // ③ status → UPLOADED
        analysisService.markSubAnalysisUploaded(info.id());

        // ④ Presigned GET URL 생성
        String presignedGetUrl = s3PresignService.generateGetPresignedUrl(info.s3Bucket(), info.s3Key());

        // ⑤ AI 서버 동기 호출
        aiClient.startSubAnalysis(info.id(), new AiSubStartRequest(
            info.id(),
            info.totalAnalysisId(),
            info.s3Bucket(),
            info.s3Key(),
            presignedGetUrl,
            info.bestWorst(),
            info.wannabeId(),
            info.wannabeName(),
            info.wannabeHandedness(),
            callbackBaseUrl
        ));

        // ⑥ status → PROCESSING
        analysisService.markSubAnalysisProcessing(info.id());

        log.info("[VideoService] 클립 분석 시작 완료 subAnalysisId={}", info.id());
        return VideoUploadCompleteResponse.of(info.id(), UploadType.SUB);
    }
}