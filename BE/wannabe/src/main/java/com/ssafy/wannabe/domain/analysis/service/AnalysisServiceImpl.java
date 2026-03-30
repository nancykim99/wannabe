package com.ssafy.wannabe.domain.analysis.service;

import java.util.Comparator;
import java.util.List;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.service.S3PresignService;
import com.ssafy.wannabe.domain.analysis.dto.request.SubAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.request.TotalAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisListItemResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisListItemResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisUploadInfo;
import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisCallbackStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;
import com.ssafy.wannabe.domain.analysis.repository.SubAnalysisRepository;
import com.ssafy.wannabe.domain.analysis.repository.TotalAnalysisRepository;
import com.ssafy.wannabe.domain.user.service.UserService;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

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
	private final UserService userService;
	// ── 클립 분석 상세 조회 ───────────────────────────────────────────────────

	@Override
	public TotalAnalysisListResponse getTotalAnalyses(UUID requestUserId, int page, int size, AnalysisStatus status) {
		// 1) page/size 기본 유효성 검증
		//    - page: 0 이상
		//    - size: 1 이상
		if (page < 0 || size < 1) {
			throw new BusinessException(ErrorCode.INVALID_INPUT);
		}

		// 2) 요청 사용자 존재 여부를 user 도메인 service를 통해 확인
		userService.validateUserExists(requestUserId);

		// 3) createdAt 내림차순으로 페이징 조건 구성
		PageRequest pageRequest = PageRequest.of(page, size, Sort.by(Sort.Direction.DESC, "createdAt"));

		// 4) status가 없으면 전체, 있으면 상태 필터를 적용해 조회
		Page<TotalAnalyses> totalAnalysisPage = (status == null)
			? totalAnalysisRepository.findAllByUserId(requestUserId, pageRequest)
			: totalAnalysisRepository.findAllByUserIdAndStatus(requestUserId, status, pageRequest);

		// 5) 엔티티 목록을 API 응답 DTO로 변환
		List<TotalAnalysisListItemResponse> content = totalAnalysisPage.getContent().stream()
			.map(TotalAnalysisListItemResponse::from)
			.toList();

		// 6) content + totalElements 형태로 최종 응답 생성
		return TotalAnalysisListResponse.of(content, totalAnalysisPage.getTotalElements());
	}

	// ── 클립 목록 조회 (BEST/WORST) ─────────────────────────────────────────

	@Override
	public SubAnalysisListResponse getSubAnalysesList(UUID requestUserId, UUID totalAnalysisId) {

		// 1. TotalAnalyses 조회 (User, Wannabe FETCH JOIN)
		TotalAnalyses totalAnalysis = totalAnalysisRepository.findByIdWithUserAndWannabe(totalAnalysisId)
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

		// 2. 소유권 검증 (TotalAnalyses.user.id == requestUserId)
		UUID ownerId = totalAnalysis.getUser().getId();
		if (!ownerId.equals(requestUserId)) {
			throw new BusinessException(ErrorCode.TOTAL_ANALYSIS_FORBIDDEN);
		}

		// 3. SubAnalyses 조회 (bestWorst != NORMAL)
		List<SubAnalyses> subAnalysesList = subAnalysisRepository
			.findAllByTotalAnalysisIdAndBestWorstNot(totalAnalysisId, BestWorst.NORMAL);

		// 4. DTO 변환
		List<SubAnalysisListItemResponse> items = subAnalysesList.stream()
			.map(SubAnalysisListItemResponse::from)
			.toList();

		return SubAnalysisListResponse.of(totalAnalysis, items);
	}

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
    log.info("===== SubAnalysisCompleteRequest =====");
		log.info("status = {}", request.status());
		log.info("totalClipCount = {}", request.totalClipCount());
		log.info("errorMessage = {}", request.errorMessage());
		log.info("resultJson = {}", request.resultJson());
		log.info("=====================================");
		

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
			// totalScore 로그 출력 (디버깅용)
			log.info("[AnalysisService] 클립 분석 완료 처리 subAnalysisId={}, status={}, totalScore={}",
				subAnalysisId, request.status(), subAnalysis.getTotalScore());
		} else {
			// AnalysisCallbackStatus.FAILED
			subAnalysis.fail(request.errorMessage());
			log.info("[AnalysisService] 클립 분석 실패 처리 subAnalysisId={}, status={}, errorMessage={}",
				subAnalysisId, request.status(), request.errorMessage());
		}

		// 5. 전체 분석 진행률 업데이트
		UUID totalAnalysisId = subAnalysis.getTotalAnalysis().getId();
		updateTotalProgress(totalAnalysisId, request.totalClipCount());

		// 6. 마지막 sub이고 total 콜백도 왔으면 전체 완료 처리
		tryCompleteTotalAnalysis(totalAnalysisId);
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
			// AI total 콜백 수신만 표시 — 실제 완료 처리는 tryCompleteTotalAnalysis에서
			totalAnalysis.markAiCallbackReceived();
			log.info("[AnalysisService] 전체 분석 AI 콜백 수신 totalAnalysisId={}", totalAnalysisId);
		} else {
			// AnalysisCallbackStatus.FAILED
			totalAnalysis.fail(request.errorMessage());
			log.info("[AnalysisService] 전체 분석 실패 처리 totalAnalysisId={}, errorMessage={}",
				totalAnalysisId, request.errorMessage());
			return;
		}
		// 4. 모든 sub도 이미 완료됐으면 바로 완료 처리
		tryCompleteTotalAnalysis(totalAnalysisId);
	}

	// ============================================================
	// 진행률 업데이트
	// ============================================================

	/**
	 * sub complete 콜백이 올 때마다 total 분석의 진행률을 업데이트한다.
	 *
	 * 진행률 구간:
	 *   0%  → 분석 요청 전
	 *   50% → FE multipart/complete 완료 (completeUpload()에서 세팅)
	 *   60~99% → 클립 분석 진행 중 (60 + 완료수 / 총수 * 40, 마지막은 99%까지만)
	 *   100% → 전체 분석 SUCCEEDED (succeed()에서 세팅)
	 *
	 * @param totalAnalysisId 전체 분석 ID
	 * @param requestTotalClipCount AI가 보내온 총 클립 수
	 */
	private void updateTotalProgress(UUID totalAnalysisId, Integer requestTotalClipCount) {

		// totalClipCount: DB에서 직접 조회 (L1 캐시 우회)
		int currentClipCount = totalAnalysisRepository.findTotalClipCountById(totalAnalysisId);

		int totalClipCount = currentClipCount;
		if (currentClipCount == 0 && requestTotalClipCount != null && requestTotalClipCount > 0) {
			totalClipCount = requestTotalClipCount;
			log.info("[AnalysisService] 총 클립 수 저장 totalAnalysisId={}, totalClipCount={}",
				totalAnalysisId, totalClipCount);
		}

		if (totalClipCount == 0) {
			log.warn("[AnalysisService] totalClipCount 미수신 → 진행률 업데이트 스킵 totalAnalysisId={}", totalAnalysisId);
			return;
		}

		long completedCount = subAnalysisRepository.countCompletedByTotalAnalysisId(totalAnalysisId);
		int progress = (int)Math.min(60 + Math.round(completedCount * 40.0 / totalClipCount), 99);

		// ✅ 엔티티 전체 flush 대신 필요한 컬럼만 UPDATE
		totalAnalysisRepository.updateProgressAndClipCount(
			totalAnalysisId, progress, totalClipCount, java.time.LocalDateTime.now()
		);

		log.info("[AnalysisService] 진행률 업데이트 totalAnalysisId={}, completedCount={}, totalClipCount={}, progress={}%",
			totalAnalysisId, completedCount, totalClipCount, progress);
	}

	// ============================================================
	// sub_analyses의 best_worst 순위 할당 로직
	// ============================================================

	/**
	 * totalAnalysisId에 속한 sub_analyses 중 SUCCEEDED 상태이고 totalScore가 있는 것들을
	 * 점수 기준으로 정렬하여 상위 3개는 BEST1/2/3, 하위 3개는 WORST1/2/3으로 업데이트한다.
	 *
	 * @param totalAnalysisId 전체 분석 ID
	 */
	private void assignBestWorstRankings(UUID totalAnalysisId) {
		// 1. 해당 total_analysis에 속한 모든 sub_analyses 조회
		List<SubAnalyses> allSubAnalyses = subAnalysisRepository.findAllByTotalAnalysisId(totalAnalysisId);

		// 2. SUCCEEDED 상태이고 totalScore가 null이 아닌 것만 필터링
		List<SubAnalyses> validSubAnalyses = allSubAnalyses.stream()
			.filter(sub -> sub.getStatus() == AnalysisStatus.SUCCEEDED)
			.filter(sub -> sub.getTotalScore() != null)
			.toList();

		if (validSubAnalyses.isEmpty()) {
			log.warn("[AnalysisService] best/worst 할당 대상 sub_analyses가 없습니다. totalAnalysisId={}", totalAnalysisId);
			return;
		}

		// 3. totalScore 기준 내림차순 정렬 (높은 점수가 앞에)
		List<SubAnalyses> sortedByScoreDesc = validSubAnalyses.stream()
			.sorted(Comparator.comparingDouble(SubAnalyses::getTotalScore).reversed())
			.toList();

		int size = sortedByScoreDesc.size();
		log.info("[AnalysisService] best/worst 할당 시작. totalAnalysisId={}, 유효 sub 개수={}", totalAnalysisId, size);

		// 4. 상위 2개 → BEST1, BEST2 (점수 높은 순)
	    	BestWorst[] bestRanks = {BestWorst.BEST1, BestWorst.BEST2};
    		for (int i = 0; i < Math.min(2, size); i++) {
        		SubAnalyses sub = sortedByScoreDesc.get(i);
        		sub.updateBestWorst(bestRanks[i]);
        		log.info("[AnalysisService] BEST 할당: subAnalysisId={}, rank={}, totalScore={}",
            			sub.getId(), bestRanks[i], sub.getTotalScore());
    		}		
    		// 5. 하위 2개 → WORST1, WORST2 (점수 낮은 순)
    		//    단, 상위 2개와 중복되지 않도록 처리 (4개 미만인 경우)
    		BestWorst[] worstRanks = {BestWorst.WORST1, BestWorst.WORST2};
    		int worstStartIndex = Math.max(size - 2, 2);  // 최소 인덱스 2부터 (상위 2개와 중복 방지)
    		for (int i = 0; i < 2 && (size - 1 - i) >= worstStartIndex; i++) {
        	int index = size - 1 - i;  // 끝에서부터
        	SubAnalyses sub = sortedByScoreDesc.get(index);
        	sub.updateBestWorst(worstRanks[i]);
        	log.info("[AnalysisService] WORST 할당: subAnalysisId={}, rank={}, totalScore={}",
            		sub.getId(), worstRanks[i], sub.getTotalScore());
    		}
	}

	// ── upload-complete 흐름 헬퍼 ────────────────────────────────────────────

	@Override
	@Transactional(readOnly = true)
	public TotalAnalysisUploadInfo getTotalAnalysisByS3Key(String s3Key) {
		TotalAnalyses totalAnalysis = totalAnalysisRepository.findByS3KeyWithWannabe(s3Key)
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

		AnalysisStatus status = totalAnalysis.getStatus();
		if (status == AnalysisStatus.PROCESSING
			|| status == AnalysisStatus.SUCCEEDED
			|| status == AnalysisStatus.FAILED
			|| status == AnalysisStatus.CANCELLED) {
			throw new BusinessException(ErrorCode.UPLOAD_ALREADY_PROCESSING);
		}

		return TotalAnalysisUploadInfo.from(totalAnalysis);
	}

	@Override
	@Transactional(readOnly = true)
	public SubAnalysisUploadInfo getSubAnalysisByS3Key(String s3Key) {
		SubAnalyses subAnalysis = subAnalysisRepository.findByS3KeyWithTotalAndWannabe(s3Key)
			.orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

		AnalysisStatus status = subAnalysis.getStatus();
		if (status == AnalysisStatus.PROCESSING
			|| status == AnalysisStatus.SUCCEEDED
			|| status == AnalysisStatus.FAILED
			|| status == AnalysisStatus.CANCELLED) {
			throw new BusinessException(ErrorCode.UPLOAD_ALREADY_PROCESSING);
		}

		return SubAnalysisUploadInfo.from(subAnalysis);
	}

	@Override
	@Transactional
	public void markTotalAnalysisUploaded(UUID id) {
		TotalAnalyses totalAnalysis = totalAnalysisRepository.findById(id)
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));
		totalAnalysis.completeUpload();
		log.info("[AnalysisService] 전체 분석 UPLOADED 전이 id={}", id);
	}

	@Override
	@Transactional
	public void markSubAnalysisUploaded(UUID id) {
		SubAnalyses subAnalysis = subAnalysisRepository.findById(id)
			.orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
		subAnalysis.completeUpload();
		log.info("[AnalysisService] 클립 분석 UPLOADED 전이 id={}", id);
	}

	@Override
	@Transactional
	public void cancelByS3Key(String s3Key) {
		// 1. TotalAnalyses 먼저 조회 시도
		if (totalAnalysisRepository.findByS3KeyWithWannabe(s3Key).isPresent()) {
			TotalAnalyses totalAnalysis = totalAnalysisRepository.findByS3KeyWithWannabe(s3Key)
				.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));
			totalAnalysis.cancel();
			log.info("[AnalysisService] 전체 분석 CANCELLED 전이 s3Key={}", s3Key);
			return;
		}

		// 2. SubAnalyses 조회 시도
		SubAnalyses subAnalysis = subAnalysisRepository.findByS3KeyWithTotalAndWannabe(s3Key)
			.orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
		subAnalysis.cancel();
		log.info("[AnalysisService] 클립 분석 CANCELLED 전이 s3Key={}", s3Key);
	}

	@Override
	@Transactional
	public void markTotalAnalysisProcessing(UUID id) {
		TotalAnalyses totalAnalysis = totalAnalysisRepository.findById(id)
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

		totalAnalysis.startProcessing();
		log.info("[AnalysisService] 전체 분석 PROCESSING 전이 id={}", id);
	}

	@Override
	@Transactional
	public void markSubAnalysisProcessing(UUID id) {
		SubAnalyses subAnalysis = subAnalysisRepository.findById(id)
			.orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
		subAnalysis.startProcessing();
		log.info("[AnalysisService] 클립 분석 PROCESSING 전이 id={}", id);
	}

	@Override
	@Transactional
	public void markUploadedByS3Key(String s3Key) {
		// total 먼저 시도
		totalAnalysisRepository.findByS3KeyWithWannabe(s3Key).ifPresentOrElse(
			total -> {
				total.completeUpload();
				log.info("[AnalysisService] 전체 분석 UPLOADED 전이 s3Key={}", s3Key);
			},
			() -> subAnalysisRepository.findByS3KeyWithTotalAndWannabe(s3Key).ifPresent(sub -> {
				sub.completeUpload();
				log.info("[AnalysisService] 클립 분석 UPLOADED 전이 s3Key={}", s3Key);
			})
		);
	}

	@Override
	@Transactional
	public void markSubAnalysisFailed(UUID id, String errorMsg) {
		SubAnalyses subAnalysis = subAnalysisRepository.findById(id)
			.orElseThrow(() -> new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));
		subAnalysis.fail(errorMsg);
		log.info("[AnalysisService] 클립 분석 FAILED 전이 id={}, errorMsg={}", id, errorMsg);
	}

	@Override
	@Transactional
	public void markTotalAnalysisFailed(UUID id, String errorMsg) {
		TotalAnalyses totalAnalysis = totalAnalysisRepository.findById(id)
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));
		totalAnalysis.fail(errorMsg);
		log.info("[AnalysisService] 전체 분석 FAILED 전이 id={}, errorMsg={}", id, errorMsg);
	}

	/**
	 * 전체 분석 완료 시도.
	 * 세 조건이 모두 충족됐을 때만 완료 처리한다.
	 *   1. AI total 콜백이 수신됐는지 (aiCallbackReceived = true)
	 *   2. totalClipCount가 0이 아닌지 (AI total 콜백에서 함께 수신)
	 *   3. 완료된 sub 수가 총 클립 수와 같은지 (completedCount >= totalClipCount)
	 * completeSubAnalysis, completeTotalAnalysis 양쪽에서 호출되므로
	 * 어느 쪽이 먼저 오든 세 조건이 충족된 시점에 정확히 한 번 실행된다.
	 */
	private void tryCompleteTotalAnalysis(UUID totalAnalysisId) {
		TotalAnalyses totalAnalysis = totalAnalysisRepository.findById(totalAnalysisId)
			.orElseThrow(() -> new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

		// 조건 1: AI total 콜백 수신 여부 확인 (L1 캐시 우회, DB 직접 조회)
		if (!totalAnalysisRepository.findAiCallbackReceivedById(totalAnalysisId)) {
			log.info("[AnalysisService] total 콜백 아직 미수신 → 완료 처리 대기 totalAnalysisId={}", totalAnalysisId);
			return;
		}

		// 조건 2: totalClipCount 수신 여부 확인 (L1 캐시 우회, DB 직접 조회)
		int totalClipCount = totalAnalysisRepository.findTotalClipCountById(totalAnalysisId);
		if (totalClipCount == 0) {
			log.info("[AnalysisService] totalClipCount 미수신 → 완료 처리 대기 totalAnalysisId={}", totalAnalysisId);
			return;
		}

		// 조건 3: 완료된 sub 수가 총 클립 수와 일치하는지 확인 (COUNT 쿼리, 엔티티 로딩 없음)
		long completedCount = subAnalysisRepository.countCompletedByTotalAnalysisId(totalAnalysisId);
		if (completedCount < totalClipCount) {
			log.info(
				"[AnalysisService] 아직 처리 중인 sub 존재 → 완료 처리 대기 totalAnalysisId={}, completedCount={}, totalClipCount={}",
				totalAnalysisId, completedCount, totalClipCount);
			return;
		}

		// 세 조건 모두 충족 → 완료 처리
		// 이 시점에 모든 sub가 SUCCEEDED/FAILED 확정 상태이므로 best/worst 산정 가능
		assignBestWorstRankings(totalAnalysisId);
		totalAnalysis.succeed(); // progressPct = 100

		// 분석에 사용된 원본 영상 S3에서 삭제
		s3PresignService.deleteObjectSilently(
			totalAnalysis.getS3Bucket(),
			totalAnalysis.getS3Key()
		);

		log.info("[AnalysisService] 전체 분석 완료 처리 totalAnalysisId={}", totalAnalysisId);
	}
}
