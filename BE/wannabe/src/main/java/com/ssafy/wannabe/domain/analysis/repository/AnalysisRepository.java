package com.ssafy.wannabe.domain.analysis.repository;

import com.ssafy.wannabe.domain.analysis.entity.Analyses;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface AnalysisRepository extends JpaRepository<Analyses, UUID> {

}
