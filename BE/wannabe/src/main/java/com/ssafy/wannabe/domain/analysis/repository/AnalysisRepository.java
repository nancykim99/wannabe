package com.ssafy.wannabe.domain.analysis.repository;

import com.ssafy.wannabe.domain.analysis.entity.Analyses;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface AnalysisRepository extends JpaRepository<Analyses, UUID> {
	// PK 조회는 JpaRepository 기본 제공 findById() 사용
}