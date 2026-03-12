package com.ssafy.wannabe.common.service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.model.DeleteObjectRequest;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;
import software.amazon.awssdk.services.s3.presigner.model.GetObjectPresignRequest;
import software.amazon.awssdk.services.s3.presigner.model.PresignedGetObjectRequest;

import java.time.Duration;

/**
 * S3(MinIO) Presigned URL 공통 컴포넌트.
 *
 * <p>GET Presigned URL 생성 로직을 여러 도메인(Video, SubAnalysis 등)에서
 * 공통으로 재사용하기 위해 common 레이어에 위치합니다.</p>
 *
 * <p>DB 접근은 하지 않으며, 순수하게 S3Presigner 만 사용합니다.</p>
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class S3PresignService {

	private static final Duration DEFAULT_GET_DURATION = Duration.ofHours(1);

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
