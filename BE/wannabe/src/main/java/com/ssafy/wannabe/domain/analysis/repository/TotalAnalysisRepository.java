package com.ssafy.wannabe.domain.analysis.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;

public interface TotalAnalysisRepository extends JpaRepository<TotalAnalyses, UUID> {

	List<TotalAnalyses> findAllByUserId(UUID userId);

	// 앱 킬 후 재진입 시 중단된 업로드 복구용
	List<TotalAnalyses> findAllByUserIdAndStatus(UUID userId, AnalysisStatus status);

	// GET /analyses 목록 조회용 (페이징)
	// wannabe_name 매핑 시 N+1을 피하기 위해 wannabe 연관 엔티티를 함께 로딩
	@EntityGraph(attributePaths = "wannabe")
	Page<TotalAnalyses> findAllByUserId(UUID userId, Pageable pageable);

	// GET /analyses 목록 조회용 (페이징 + 상태 필터)
	// wannabe_name 매핑 시 N+1을 피하기 위해 wannabe 연관 엔티티를 함께 로딩
	@EntityGraph(attributePaths = "wannabe")
	Page<TotalAnalyses> findAllByUserIdAndStatus(UUID userId, AnalysisStatus status, Pageable pageable);

	// upload-complete 통보 시 s3_key 기준 레코드 조회 (wannabe 정보까지 한 번에 FETCH JOIN)
	@Query("""
		SELECT ta FROM TotalAnalyses ta
		JOIN FETCH ta.wannabe w
		WHERE ta.s3Key = :s3Key
		""")
	Optional<TotalAnalyses> findByS3KeyWithWannabe(@Param("s3Key") String s3Key);

	// GET /api/v1/analyses/{total_analysis_id}/sub-analyses
	// 소유권 검증 + wannabe_name 조회를 위해 User, Wannabe까지 FETCH JOIN
	@Query("""
		SELECT ta FROM TotalAnalyses ta
		JOIN FETCH ta.user u
		JOIN FETCH ta.wannabe w
		WHERE ta.id = :id
		""")
	Optional<TotalAnalyses> findByIdWithUserAndWannabe(@Param("id") UUID id);

	// findById 는 JpaRepository 상속으로 제공 (completeTotalAnalysis 에서 사용)
}
