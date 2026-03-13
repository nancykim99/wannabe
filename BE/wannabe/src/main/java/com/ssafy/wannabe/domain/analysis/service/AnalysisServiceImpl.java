package com.ssafy.wannabe.domain.analysis.service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.dto.request.SubAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.request.TotalAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class AnalysisServiceImpl implements AnalysisService {

	// ── 같은 도메인(analysis) 의 Repository 만 직접 주입 ─────────────────────
	private final SubAnalysisRepository subAnalysisRepository;
	private final TotalAnalysisRepository totalAnalysisRepository;

	// ── 다른 도메인 데이터가 필요하면 해당 도메인 Service 를 주입 ─────────────
	// (현재는 S3 공통 유틸만 사용)
	private final S3PresignService s3PresignService;
	// ── 클립 분석 상세 조회 ───────────────────────────────────────────────────

	@Override
	public SubAnalysisDetailResponse getSubAnalysisDetail(UUID requestUserId, UUID subAnalysisId) {

		// 1. 클립 분석 조회 (TotalAnalyses → User 까지 JOIN FETCH)
		SubAnalyses subAnalysis = subAnalysisRepository.findByIdWithUser(subAnalysisId)
			.orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

		// 2. 요청자 본인 소유 검증 (TotalAnalyses.user.id 비교)
		UUID ownerId = subAnalysis.getTotalAnalysis().getUser().getId();
		if (!ownerId.equals(requestUserId)) {
			throw new BusinessException(ErrorCode.SUB_ANALYSIS_FORBIDDEN);
		}

		// 3. SUCCEEDED 상태 검증 — 분석이 완료된 클립만 조회 가능
		if (subAnalysis.getStatus() != AnalysisStatus.SUCCEEDED) {
			throw new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_SUCCEEDED);
		}

		// 4. 클립 영상 GET Presigned URL 생성 (common S3PresignService 위임)
		String presignedUrl = s3PresignService.generateGetPresignedUrl(
			subAnalysis.getS3Bucket(), subAnalysis.getS3Key()
		);

		return SubAnalysisDetailResponse.of(subAnalysis, presignedUrl);
	}

	// ── 클립 분석 완료 처리 (AI 서버 콜백) ────────────────────────────────────

	@Override
	@Transactional
	public void completeSubAnalysis(UUID subAnalysisId, SubAnalysisCompleteRequest request) {

		// 1. 클립 분석 조회
		SubAnalyses subAnalysis = subAnalysisRepository.findById(subAnalysisId)
			.orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

		// 2. 이미 완료된 분석이면 중복 처리 방지
		AnalysisStatus currentStatus = subAnalysis.getStatus();
		if (currentStatus == AnalysisStatus.SUCCEEDED || currentStatus == AnalysisStatus.FAILED) {
			throw new BusinessException(ErrorCode.SUB_ANALYSIS_ALREADY_COMPLETED);
		}

		// 3. PROCESSING 상태가 아니면 잘못된 호출
		if (currentStatus != AnalysisStatus.PROCESSING) {
			throw new BusinessException(ErrorCode.SUB_ANALYSIS_INVALID_STATE);
		}

		// 4. status 분기
		if (request.status() == AnalysisCallbackStatus.SUCCEEDED) {
			// SUCCEEDED 시 result_json 필수
			if (request.resultJson() == null) {
				throw new BusinessException(ErrorCode.SUB_ANALYSIS_RESULT_REQUIRED);
			}
			subAnalysis.succeed(request.resultJson());
		} else {
			// AnalysisCallbackStatus.FAILED
			subAnalysis.fail(request.errorMessage());
		}

		log.info("[AnalysisService] 클립 분석 완료 처리 subAnalysisId={}, status={}",
			subAnalysisId, request.status());
	}

	// ── 전체 분석 완료 처리 (AI 서버 콜백) ────────────────────────────────────

	@Override
	@Transactional
	public void completeTotalAnalysis(UUID totalAnalysisId, TotalAnalysisCompleteRequest request) {

		// 1. 전체 분석 조회
		TotalAnalyses totalAnalysis = totalAnalysisRepository.findById(totalAnalysisId)
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

		// 2. 이미 완료된 분석이면 중복 처리 방지
		AnalysisStatus currentStatus = totalAnalysis.getStatus();
		if (currentStatus == AnalysisStatus.SUCCEEDED || currentStatus == AnalysisStatus.FAILED) {
			throw new BusinessException(ErrorCode.ANALYSIS_ALREADY_COMPLETED);
		}

		// 3. status 분기
		if (request.status() == AnalysisCallbackStatus.SUCCEEDED) {
			totalAnalysis.succeed();

			// 4. SUCCEEDED 시 MinIO total 버킷 원본 영상 삭제
			//    실패해도 예외를 던지지 않음 → 분석 완료 상태는 항상 보장
			//    미삭제 오브젝트는 별도 배치로 정리
			s3PresignService.deleteObjectSilently(
				totalAnalysis.getS3Bucket(),
				totalAnalysis.getS3Key()
			);
		} else {
			// AnalysisCallbackStatus.FAILED
			totalAnalysis.fail(request.errorMessage());
		}

		log.info("[AnalysisService] 전체 분석 완료 처리 totalAnalysisId={}, status={}",
			totalAnalysisId, request.status());
	}
}