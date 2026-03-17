package com.ssafy.wannabe.domain.analysis.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;

public interface TotalAnalysisRepository extends JpaRepository<TotalAnalyses, UUID> {

	List<TotalAnalyses> findAllByUserId(UUID userId);

	// 앱 킬 후 재진입 시 중단된 업로드 복구용
	List<TotalAnalyses> findAllByUserIdAndStatus(UUID userId, AnalysisStatus status);

	// upload-complete 통보 시 s3_key 기준 레코드 조회 (wannabe 정보까지 한 번에 FETCH JOIN)
	@Query("""
		SELECT ta FROM TotalAnalyses ta
		JOIN FETCH ta.wannabe w
		WHERE ta.s3Key = :s3Key
		""")
	Optional<TotalAnalyses> findByS3KeyWithWannabe(@Param("s3Key") String s3Key);

	// findById 는 JpaRepository 상속으로 제공 (completeTotalAnalysis 에서 사용)
}
