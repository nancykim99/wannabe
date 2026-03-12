package com.ssafy.wannabe.domain.analysis.repository;

import com.ssafy.wannabe.domain.analysis.entity.TotalAnalyses;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface TotalAnalysisRepository extends JpaRepository<TotalAnalyses, UUID> {

	List<TotalAnalyses> findAllByUserId(UUID userId);

	// 앱 킬 후 재진입 시 중단된 업로드 복구용
	List<TotalAnalyses> findAllByUserIdAndStatus(UUID userId, AnalysisStatus status);

	// findById 는 JpaRepository 상속으로 제공 (completeTotalAnalysis 에서 사용)
}