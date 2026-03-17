package com.ssafy.wannabe.common.service;

import java.time.Duration;

import org.springframework.stereotype.Service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.DeleteObjectRequest;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.HeadObjectRequest;
import software.amazon.awssdk.services.s3.model.NoSuchKeyException;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedGetObjectRequest;
import software.amazon.awssdk.services.s3.presigner.model.PutObjectPresignRequest;

/**
 * S3(MinIO) Presigned URL 공통 컴포넌트.
 *
 * <p>GET/PUT Presigned URL 생성 로직을 여러 도메인(Video, SubAnalysis 등)에서
 * 공통으로 재사용하기 위해 common 레이어에 위치합니다.</p>
 *
 * <p>DB 접근은 하지 않으며, 순수하게 S3Presigner 만 사용합니다.</p>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class S3PresignService {

	private static final Duration DEFAULT_GET_DURATION = Duration.ofHours(1);
	private static final Duration DEFAULT_PUT_DURATION = Duration.ofMinutes(15);

	private final S3Presigner s3Presigner;
	private final S3Client s3Client;

	/**
	 * S3(MinIO) GET Presigned URL 생성.
	 *
	 * @param bucket S3 버킷명
	 * @param key    S3 오브젝트 키
	 * @return Presigned GET URL (문자열)
	 * @throws BusinessException S3_PRESIGN_FAILED — URL 생성 실패 시
	 */
	public String generateGetPresignedUrl(String bucket, String key) {
		return generateGetPresignedUrl(bucket, key, DEFAULT_GET_DURATION);
	}

	/**
	 * S3(MinIO) GET Presigned URL 생성 (유효 기간 지정).
	 *
	 * @param bucket   S3 버킷명
	 * @param key      S3 오브젝트 키
	 * @param duration Presigned URL 유효 기간
	 * @return Presigned GET URL (문자열)
	 * @throws BusinessException S3_PRESIGN_FAILED — URL 생성 실패 시
	 */
	public String generateGetPresignedUrl(String bucket, String key, Duration duration) {
		GetObjectRequest getObjectRequest = GetObjectRequest.builder()
			.bucket(bucket)
			.key(key)
			.build();

		GetObjectPresignRequest presignRequest = GetObjectPresignRequest.builder()
			.signatureDuration(duration)
			.getObjectRequest(getObjectRequest)
			.build();

		try {
			PresignedGetObjectRequest presigned = s3Presigner.presignGetObject(presignRequest);
			return presigned.url().toString();
		} catch (Exception e) {
			log.error("[S3PresignService] GET presigned URL 생성 실패 bucket={}, key={}: {}", bucket, key, e.getMessage());
			throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
		}
	}

	/**
	 * S3(MinIO) PUT Presigned URL 생성.
	 *
	 * <p>클라이언트(FE/AI)가 MinIO 에 직접 업로드할 수 있도록 PUT presigned URL 을 발급합니다.</p>
	 *
	 * @param bucket      S3 버킷명
	 * @param key         S3 오브젝트 키
	 * @param contentType 업로드할 파일의 Content-Type (예: "video/mp4")
	 * @return Presigned PUT URL (문자열)
	 * @throws BusinessException S3_PRESIGN_FAILED — URL 생성 실패 시
	 */
	public String generatePutPresignedUrl(String bucket, String key, String contentType) {
		PutObjectRequest putObjectRequest = PutObjectRequest.builder()
			.bucket(bucket)
			.key(key)
			.contentType(contentType)
			.build();

		PutObjectPresignRequest presignRequest = PutObjectPresignRequest.builder()
			.signatureDuration(DEFAULT_PUT_DURATION)
			.putObjectRequest(putObjectRequest)
			.build();

		try {
			return s3Presigner.presignPutObject(presignRequest).url().toString();
		} catch (Exception e) {
			log.error("[S3PresignService] PUT presigned URL 생성 실패 bucket={}, key={}: {}", bucket, key, e.getMessage());
			throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
		}
	}

	/**
	 * S3(MinIO) 오브젝트 실재 여부 확인.
	 *
	 * <p>upload-complete 통보 시 실제로 파일이 업로드됐는지 검증하는 용도로 사용합니다.
	 * NoSuchKeyException 이면 false, 그 외 예외는 S3_PRESIGN_FAILED 로 변환합니다.</p>
	 *
	 * @param bucket S3 버킷명
	 * @param key    S3 오브젝트 키
	 * @return 오브젝트가 존재하면 true, 없으면 false
	 * @throws BusinessException S3_PRESIGN_FAILED — headObject 호출 자체가 실패한 경우
	 */
	public boolean exists(String bucket, String key) {
		try {
			s3Client.headObject(HeadObjectRequest.builder()
				.bucket(bucket)
				.key(key)
				.build());
			return true;
		} catch (NoSuchKeyException e) {
			return false;
		} catch (Exception e) {
			log.error("[S3PresignService] headObject 실패 bucket={}, key={}: {}", bucket, key, e.getMessage());
			throw new BusinessException(ErrorCode.S3_PRESIGN_FAILED);
		}
	}

	/**
	 * S3(MinIO) 오브젝트 삭제 — 실패해도 예외를 던지지 않고 로그만 남긴다.
	 *
	 * <p>전체 분석 완료 후 total 버킷 원본 영상 삭제처럼,
	 * 삭제 실패가 핵심 트랜잭션을 롤백시켜서는 안 되는 경우에 사용합니다.
	 * 삭제에 실패한 오브젝트는 별도 배치로 정리합니다.</p>
	 *
	 * @param bucket S3 버킷명
	 * @param key    S3 오브젝트 키
	 */
	public void deleteObjectSilently(String bucket, String key) {
		try {
			s3Client.deleteObject(DeleteObjectRequest.builder()
				.bucket(bucket)
				.key(key)
				.build());
			log.info("[S3PresignService] 오브젝트 삭제 성공 bucket={}, key={}", bucket, key);
		} catch (Exception e) {
			log.error("[S3PresignService] 오브젝트 삭제 실패 bucket={}, key={}: {}", bucket, key, e.getMessage());
			// 삭제 실패는 무시 — 호출부 트랜잭션에 영향 없음
		}
	}
}
