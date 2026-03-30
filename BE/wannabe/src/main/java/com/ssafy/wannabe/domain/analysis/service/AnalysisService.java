package com.ssafy.wannabe.domain.analysis.service;

import java.util.UUID;

import com.ssafy.wannabe.domain.analysis.dto.request.SubAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.request.TotalAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;

public interface AnalysisService {

	/**
	 * 전체 분석 목록 조회
	 *
	 * @param requestUserId 요청 사용자 ID
	 * @param page          페이지 번호 (0-base)
	 * @param size          페이지 크기
	 * @param status        상태 필터 (PROCESSING | SUCCEEDED | FAILED), null 허용
	 * @return 분석 목록 응답
	 */
	TotalAnalysisListResponse getTotalAnalyses(UUID requestUserId, int page, int size, AnalysisStatus status);

	/**
	 * 클립 목록 조회 (BEST/WORST만)
	 *
	 * <p>total_analysis_id에 속한 sub_analyses 중 bestWorst가 NORMAL이 아닌 것만 조회합니다.
	 * 요청자가 해당 분석의 소유자인지 검증합니다.</p>
	 *
	 * @param requestUserId   요청자 ID (X-User-Id 헤더)
	 * @param totalAnalysisId 전체 분석 ID (total_analyses.id)
	 * @return BEST1/2/3, WORST1/2/3 클립 목록
	 */
	SubAnalysisListResponse getSubAnalysesList(UUID requestUserId, UUID totalAnalysisId);

	/**
	 * 클립 분석 상세 조회
	 *
	 * <p>sub_analyses 테이블에서 id 로 단건 조회합니다.
	 * 요청자가 해당 클립의 소유자인지 검증합니다.</p>
	 *
	 * @param requestUserId 요청자 ID (X-User-Id 헤더)
	 * @param subAnalysisId 조회할 클립 분석 ID (sub_analyses.id)
	 * @return 클립 분석 상세 정보
	 */
	SubAnalysisDetailResponse getSubAnalysisDetail(UUID requestUserId, UUID subAnalysisId);

	/**
	 * 클립 분석 완료 처리 (AI 서버 콜백)
	 *
	 * <p>sub_analyses.status 를 SUCCEEDED / FAILED 로 전이한다.
	 * SUCCEEDED 시 result_json 을 저장한다.</p>
	 *
	 * @param subAnalysisId 클립 분석 ID (sub_analyses.id)
	 * @param request       완료 통보 요청 (status, result_json, error_message)
	 */
	void completeSubAnalysis(UUID subAnalysisId, SubAnalysisCompleteRequest request);

	/**
	 * 전체 분석 완료 처리 (AI 서버 콜백)
	 *
	 * <p>total_analyses.status 를 SUCCEEDED / FAILED 로 전이한다.
	 * SUCCEEDED 시 MinIO total 버킷의 원본 영상을 삭제한다.</p>
	 *
	 * @param totalAnalysisId 전체 분석 ID (total_analyses.id)
	 * @param request         완료 통보 요청 (status, progress_pct, error_message)
	 */
	void completeTotalAnalysis(UUID totalAnalysisId, TotalAnalysisCompleteRequest request);

	// ── upload-complete 흐름 상태 전이 ──────────────────────────────────────

	/**
	 * s3Key 로 전체 분석 레코드를 조회한다 (wannabe FETCH JOIN 포함).
	 * 상태가 PROCESSING 이상이면 409 를 던진다.
	 */
	TotalAnalysisUploadInfo getTotalAnalysisByS3Key(String s3Key);

	/**
	 * s3Key 로 클립 분석 레코드를 조회한다 (totalAnalysis → wannabe FETCH JOIN 포함).
	 * 상태가 PROCESSING 이상이면 409 를 던진다.
	 */
	SubAnalysisUploadInfo getSubAnalysisByS3Key(String s3Key);

	/** 전체 분석 상태를 UPLOADED 로 전이한다. */
	void markTotalAnalysisUploaded(UUID id);

	/** 클립 분석 상태를 UPLOADED 로 전이한다. */
	void markSubAnalysisUploaded(UUID id);

	/** 전체 분석 상태를 PROCESSING 으로 전이한다. */
	void markTotalAnalysisProcessing(UUID id);

	/** 클립 분석 상태를 PROCESSING 으로 전이한다. */
	void markSubAnalysisProcessing(UUID id);

	/** s3Key 로 분석 레코드를 조회하여 status 를 CANCELLED 로 전이한다. */
	void cancelByS3Key(String s3Key);

	void markUploadedByS3Key(String s3Key);

	void markSubAnalysisFailed(UUID id, String errorMsg);

	void markTotalAnalysisFailed(UUID id, String errorMsg);
}


