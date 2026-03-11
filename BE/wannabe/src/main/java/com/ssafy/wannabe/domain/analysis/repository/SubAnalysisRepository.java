package com.ssafy.wannabe.domain.analysis.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

import com.ssafy.wannabe.domain.analysis.entity.SubAnalyses;

public interface SubAnalysisRepository extends JpaRepository<SubAnalyses, UUID> {

	List<com.ssafy.wannabe.domain.analysis.entity.SubAnalyses> findAllByTotalAnalysisId(UUID totalAnalysisId);
}