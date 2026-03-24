package com.ssafy.wannabe.domain.analysis.entity;

import java.util.UUID;

import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.annotations.SQLRestriction;
import org.hibernate.type.SqlTypes;

import com.fasterxml.jackson.databind.JsonNode;
import com.ssafy.wannabe.common.BaseEntity;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.analysis.entity.enums.BestWorst;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Entity
@Table(name = "sub_analyses")
@SQLRestriction("deleted_at IS NULL")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class SubAnalyses extends BaseEntity {

	@Id
	@GeneratedValue(strategy = GenerationType.UUID)
	@Column(columnDefinition = "uuid", updatable = false)
	private UUID id;

	@ManyToOne(fetch = FetchType.LAZY)
	@JoinColumn(name = "total_analyses_id", nullable = false)
	private TotalAnalyses totalAnalysis;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false)
	private AnalysisStatus status = AnalysisStatus.QUEUED;

	@Column(nullable = false)
	private String fileName;

	@Column(nullable = false)
	private String s3Bucket;

	@Column(nullable = false)
	private String s3Key;

	@Column(nullable = false)
	private String contentType;

	private String errorMsg;

	// AI 분석 결과 JSON
	@JdbcTypeCode(SqlTypes.JSON)
	@Column(columnDefinition = "jsonb")
	private JsonNode resultJson;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false)
	private BestWorst bestWorst;

	@Builder
	public SubAnalyses(TotalAnalyses totalAnalysis,
		String fileName, String s3Bucket, String s3Key, String contentType,
		BestWorst bestWorst) {
		this.totalAnalysis = totalAnalysis;
		this.status = AnalysisStatus.QUEUED;
		this.fileName = fileName;
		this.s3Bucket = s3Bucket;
		this.s3Key = s3Key;
		this.contentType = contentType;
		this.bestWorst = bestWorst;
	}

	public void startUpload() {
		this.status = AnalysisStatus.UPLOADING;
	}

	public void completeUpload() {
		this.status = AnalysisStatus.UPLOADED;
	}

	public void startProcessing() {
		this.status = AnalysisStatus.PROCESSING;
	}

	public void succeed(JsonNode resultJson) {
		this.status = AnalysisStatus.SUCCEEDED;
		this.resultJson = resultJson;
	}

	public void fail(String errorMsg) {
		this.status = AnalysisStatus.FAILED;
		this.errorMsg = errorMsg;
	}

	public void cancel() {
		this.status = AnalysisStatus.CANCELLED;
	}

	public void updateS3Key(String s3Key) {
		this.s3Key = s3Key;
	}
}
