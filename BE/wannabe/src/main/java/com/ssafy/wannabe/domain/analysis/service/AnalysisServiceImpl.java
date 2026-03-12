package com.ssafy.wannabe.domain.analysis.service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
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

	private final SubAnalysisRepository subAnalysisRepository;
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
}