package com.ssafy.wannabe.domain.video.service;

import java.time.Duration;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.ssafy.wannabe.common.client.AiClient;
import com.ssafy.wannabe.common.client.dto.AiSubStartRequest;
import com.ssafy.wannabe.common.client.dto.AiTotalStartRequest;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.video.dto.request.VideoMultipartAbortRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoMultipartCompleteRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest.UploadType;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoMultipartCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import com.ssafy.wannabe.domain.wannabe.repository.WannabeRepository;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.AbortMultipartUploadRequest;
import software.amazon.awssdk.services.s3.model.CompleteMultipartUploadRequest;
import software.amazon.awssdk.services.s3.model.CompletedMultipartUpload;
import software.amazon.awssdk.services.s3.model.CompletedPart;
import software.amazon.awssdk.services.s3.model.CreateMultipartUploadRequest;
import software.amazon.awssdk.services.s3.model.CreateMultipartUploadResponse;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.UploadPartRequest;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedGetObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedUploadPartRequest;
import software.amazon.awssdk.services.s3.presigner.model.UploadPartPresignRequest;

@Slf4j
@Service
@RequiredArgsConstructor
public class VideoServiceImpl implements VideoService {

	private static final String CONTENT_TYPE = "video/mp4";
	private static final Duration PRESIGN_DURATION = Duration.ofSeconds(3600);

	private final UserRepository userRepository;
	private final WannabeRepository wannabeRepository;
	private final TotalAnalysisRepository totalAnalysisRepository;
	private final SubAnalysisRepository subAnalysisRepository;
	private final AnalysisService analysisService;

	private final S3Client s3Client;
	private final S3Presigner s3Presigner;
	private final S3PresignService s3PresignService;
	private final AiClient aiClient;

	@Value("${cloud.aws.s3.bucket.total}")
	private String totalBucket;

	@Value("${cloud.aws.s3.bucket.sub}")
	private String subBucket;

	@Value("${server.callback-base-url}")
	private String callbackBaseUrl;

	// ── Multipart 업로드 시작 (FE) ────────────────────────────────────

	@Override
	@Transactional
	public VideoUploadResponse startFeMultipartUpload(UUID userId, VideoUploadFeRequest request) {
		User user = userRepository.findById(userId)
			.orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));

		Wannabe wannabe = wannabeRepository.findById(request.wannabeId())
			.orElseThrow(() -> new BusinessException(ErrorCode.WANNABE_NOT_FOUND));

		// 1. TotalAnalyses 레코드 생성
		TotalAnalyses totalAnalyses = TotalAnalyses.builder()
			.user(user)
			.wannabe(wannabe)
			.fileName(request.fileName())
			.analysisName(request.analysisName())
			.recordedAt(request.recordedAt())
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

		// 4. Multipart 업로드 시작 → uploadId 발급
		String uploadId = initiateMultipartUpload(totalBucket, s3Key);

		// 5. Part별 Presigned URL 생성
		List<VideoUploadResponse.PartPresignedUrl> parts =
			generatePartPresignedUrls(totalBucket, s3Key, uploadId, request.partCount());

		// 6. status → UPLOADING
		totalAnalyses.startUpload();

		return new VideoUploadResponse(
			totalAnalyses.getId(),
			totalBucket,
			s3Key,
			uploadId,
			parts
		);
	}

	// ── Multipart 업로드 시작 (AI) ────────────────────────────────────

	@Override
	@Transactional
	public VideoUploadResponse startAiMultipartUpload(VideoUploadAiRequest request) {
		log.info("[multipart-start] service start - thread={}, fileName={}",
			Thread.currentThread().getName(), request.fileName());
		TotalAnalyses totalAnalyses = totalAnalysisRepository.findById(request.totalAnalysisId())
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

		// 1. SubAnalyses 레코드 생성
		SubAnalyses subAnalyses = SubAnalyses.builder()
			.totalAnalysis(totalAnalyses)
			.fileName(request.fileName())
			.s3Bucket(subBucket)
			.s3Key("pending")
			.contentType(CONTENT_TYPE)
			.bestWorst(BestWorst.NORMAL)
			.build();

		subAnalysisRepository.save(subAnalyses);

		// 2. S3 Key 확정: {subAnalysisId}/{fileName}
		String s3Key = subAnalyses.getId() + "/" + request.fileName();
		subAnalyses.updateS3Key(s3Key);

		// 3. Multipart 업로드 시작 → uploadId 발급
		String uploadId = initiateMultipartUpload(subBucket, s3Key);

		// 4. Part별 Presigned URL 생성
		List<VideoUploadResponse.PartPresignedUrl> parts =
			generatePartPresignedUrls(subBucket, s3Key, uploadId, request.partCount());

		// 5. status → UPLOADING
		subAnalyses.startUpload();

		log.info("[multipart-start] service end - thread={}, fileName={}",
			Thread.currentThread().getName(), request.fileName());

		return new VideoUploadResponse(
			subAnalyses.getId(),
			subBucket,
			s3Key,
			uploadId,
			parts
		);
	}

	// ── Multipart 공통 헬퍼 ───────────────────────────────────────────

	private String initiateMultipartUpload(String bucket, String s3Key) {
		try {
			CreateMultipartUploadRequest createRequest = CreateMultipartUploadRequest.builder()
				.bucket(bucket)
				.key(s3Key)
				.contentType(CONTENT_TYPE)
				.build();

			CreateMultipartUploadResponse response = s3Client.createMultipartUpload(createRequest);
			return response.uploadId();
		} catch (Exception e) {
			log.error("[VideoService] Multipart 업로드 시작 실패 bucket={}, key={}", bucket, s3Key, e);
			throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
		}
	}

	private List<VideoUploadResponse.PartPresignedUrl> generatePartPresignedUrls(
		String bucket, String s3Key, String uploadId, int partCount) {

		List<VideoUploadResponse.PartPresignedUrl> parts = new ArrayList<>();

		for (int partNumber = 1; partNumber <= partCount; partNumber++) {
			UploadPartRequest uploadPartRequest = UploadPartRequest.builder()
				.bucket(bucket)
				.key(s3Key)
				.uploadId(uploadId)
				.partNumber(partNumber)
				.build();

			UploadPartPresignRequest presignRequest = UploadPartPresignRequest.builder()
				.signatureDuration(PRESIGN_DURATION)
				.uploadPartRequest(uploadPartRequest)
				.build();

			try {
				PresignedUploadPartRequest presigned = s3Presigner.presignUploadPart(presignRequest);
				parts.add(new VideoUploadResponse.PartPresignedUrl(
					partNumber,
					presigned.url().toString()
				));
			} catch (Exception e) {
				log.error("[VideoService] Part Presigned URL 생성 실패 partNumber={}", partNumber, e);
				throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
			}
		}

		return parts;
	}

	// ── Multipart 업로드 완료 ─────────────────────────────────────────

	@Override
	public VideoMultipartCompleteResponse completeMultipartUpload(VideoMultipartCompleteRequest request) {
		List<CompletedPart> completedParts = request.parts().stream()
			.map(part -> CompletedPart.builder()
				.partNumber(part.partNumber())
				.eTag(part.eTag())
				.build())
			.toList();

		CompleteMultipartUploadRequest completeRequest = CompleteMultipartUploadRequest.builder()
			.bucket(request.bucket())
			.key(request.objectKey())
			.uploadId(request.uploadId())
			.multipartUpload(CompletedMultipartUpload.builder()
				.parts(completedParts)
				.build())
			.build();

		try {
			s3Client.completeMultipartUpload(completeRequest);
			log.info("[VideoService] Multipart 업로드 완료 bucket={}, key={}",
				request.bucket(), request.objectKey());

			// UPLOADED 전이 추가
			analysisService.markUploadedByS3Key(request.objectKey());  // ← 추가

			return new VideoMultipartCompleteResponse(request.objectKey(), true);
		} catch (Exception e) {
			log.error("[VideoService] Multipart 업로드 완료 실패 bucket={}, key={}",
				request.bucket(), request.objectKey(), e);
			throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
		}
	}

	// ── Multipart 업로드 중단 ─────────────────────────────────────────
	@Override
	@Transactional
	public void abortMultipartUpload(VideoMultipartAbortRequest request) {
		AbortMultipartUploadRequest abortRequest = AbortMultipartUploadRequest.builder()
			.bucket(request.bucket())
			.key(request.objectKey())
			.uploadId(request.uploadId())
			.build();

		try {
			s3Client.abortMultipartUpload(abortRequest);
			log.info("[VideoService] Multipart 업로드 중단 bucket={}, key={}",
				request.bucket(), request.objectKey());
		} catch (Exception e) {
			log.error("[VideoService] Multipart 업로드 중단 실패 bucket={}, key={}",
				request.bucket(), request.objectKey(), e);
			throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
		}

		// DB status → CANCELLED
		analysisService.cancelByS3Key(request.objectKey());
	}

	// ── 다운로드 Presigned URL ────────────────────────────────────────

	@Override
	@Transactional(readOnly = true)
	public VideoDownloadResponse getDownloadPresignedUrl(UUID videoId, UUID userId, String aiKey) {
		if (userId != null) {
			return generateUserDownloadPresignedUrl(videoId);
		}
		return generateAiDownloadPresignedUrl(videoId);
	}

	private VideoDownloadResponse generateUserDownloadPresignedUrl(UUID videoId) {
		SubAnalyses subAnalyses = subAnalysisRepository
			.findById(videoId)  // videoId = subAnalysisId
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

	// ── 업로드 완료 통보 (FE / AI 공통) ──────────────────────────────

	/**
	 * FE 또는 AI 가 MinIO 업로드를 마친 뒤 BE 에 완료를 통보한다.
	 * 처리 흐름:
	 * ① s3Key 로 분석 레코드 조회 + 중복 요청(PROCESSING 이상) 검증
	 * ② MinIO headObject 로 파일 실재 확인 → 없으면 404
	 * ③ status → UPLOADED
	 * ④ Presigned GET URL 생성 (AI 다운로드용)
	 * ⑤ status → PROCESSING
	 * ⑥ AI 서버에 분석 시작 동기 호출 (202 응답 확인)
	 */
	@Override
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
		// ④ Presigned GET URL 생성
		String presignedGetUrl = s3PresignService.generateGetPresignedUrl(info.s3Bucket(), info.s3Key());

		// ⑤ status → PROCESSING
		analysisService.markTotalAnalysisProcessing(info.id());

		// ⑥ AI 서버 동기 호출
		try {
			aiClient.startTotalAnalysis(new AiTotalStartRequest(
				info.id(), info.s3Bucket(), info.s3Key(), presignedGetUrl,
				info.playerInfo(), info.wannabeId(), info.wannabeName(),
				info.wannabeHandedness(), callbackBaseUrl
			));
		} catch (Exception e) {
			analysisService.markTotalAnalysisFailed(info.id(), "AI 서버 호출 실패: " + e.getMessage());
			throw e;
		}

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

		// ④ Presigned GET URL 생성
		String presignedGetUrl = s3PresignService.generateGetPresignedUrl(info.s3Bucket(), info.s3Key());

		// ⑤ AI 호출 전에 PROCESSING 커밋
		analysisService.markSubAnalysisProcessing(info.id());

		// ⑥ AI 서버 동기 호출
		try {
			aiClient.startSubAnalysis(info.id(), new AiSubStartRequest(
				info.id(), info.totalAnalysisId(), info.s3Bucket(), info.s3Key(),
				presignedGetUrl, info.bestWorst(), info.wannabeId(),
				info.wannabeName(), info.wannabeHandedness(), callbackBaseUrl
			));
		} catch (Exception e) {
			analysisService.markSubAnalysisFailed(info.id(), "AI 서버 호출 실패: " + e.getMessage());
			throw e;
		}

		log.info("[VideoService] 클립 분석 시작 완료 subAnalysisId={}", info.id());
		return VideoUploadCompleteResponse.of(info.id(), UploadType.SUB);
	}
}
