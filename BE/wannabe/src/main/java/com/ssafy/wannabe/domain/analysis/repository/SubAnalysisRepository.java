package com.ssafy.wannabe.domain.analysis.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;

public interface SubAnalysisRepository extends JpaRepository<SubAnalyses, UUID> {

	List<SubAnalyses> findAllByTotalAnalysisId(UUID totalAnalysisId);

	Optional<SubAnalyses> findFirstByTotalAnalysisIdAndBestWorst(UUID totalAnalysisId, BestWorst bestWorst);

	/**
	 * id 로 SubAnalyses 를 조회할 때 TotalAnalyses → User 까지 한 번에 FETCH JOIN.
	 * 소유권 검증(userId 비교) 시 N+1 을 방지합니다.
	 */
	@Query("""
		SELECT sa FROM SubAnalyses sa
		JOIN FETCH sa.totalAnalysis ta
		JOIN FETCH ta.user u
		WHERE sa.id = :id
		""")
	Optional<SubAnalyses> findByIdWithUser(@Param("id") UUID id);

	/**
	 * s3Key 로 SubAnalyses 를 조회할 때 TotalAnalyses → Wannabe 까지 한 번에 FETCH JOIN.
	 * upload-complete 통보 시 AI 요청 body 구성에 필요한 wannabe 정보를 한 번에 로드합니다.
	 */
	@Query("""
		SELECT sa FROM SubAnalyses sa
		JOIN FETCH sa.totalAnalysis ta
		JOIN FETCH ta.wannabe w
		WHERE sa.s3Key = :s3Key
		""")
	Optional<SubAnalyses> findByS3KeyWithTotalAndWannabe(@Param("s3Key") String s3Key);

	// GET /api/v1/analyses/{total_analysis_id}/sub-analyses
	// bestWorst가 NORMAL이 아닌 클립만 조회 (BEST1/2/3, WORST1/2/3)
	List<SubAnalyses> findAllByTotalAnalysisIdAndBestWorstNot(UUID totalAnalysisId, BestWorst bestWorst);

	/**
	 * totalAnalysisId에 속한 sub 중 SUCCEEDED 또는 FAILED 상태인 개수를 반환.
	 * 진행률 계산 및 tryCompleteTotalAnalysis의 allDone 조건 판단에 사용.
	 * 전체 엔티티를 로딩하지 않고 COUNT만 조회하여 성능을 최적화.
	 */
	@Query("""
		SELECT COUNT(s) FROM SubAnalyses s
		WHERE s.totalAnalysis.id = :totalAnalysisId
		AND (s.status = 'SUCCEEDED' OR s.status = 'FAILED')
		""")
	long countCompletedByTotalAnalysisId(@Param("totalAnalysisId") UUID totalAnalysisId);
}
