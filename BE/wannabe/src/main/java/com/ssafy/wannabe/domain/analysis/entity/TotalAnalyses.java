package com.ssafy.wannabe.domain.analysis.entity;

import java.time.LocalDateTime;
import java.util.UUID;

import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.annotations.SQLRestriction;
import org.hibernate.type.SqlTypes;

import com.fasterxml.jackson.databind.JsonNode;
import com.ssafy.wannabe.common.BaseEntity;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;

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
@Table(name = "total_analyses")
@SQLRestriction("deleted_at IS NULL")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class TotalAnalyses extends BaseEntity {

	@Id
	@GeneratedValue(strategy = GenerationType.UUID)
	@Column(columnDefinition = "uuid", updatable = false)
	private UUID id;

	@ManyToOne(fetch = FetchType.LAZY)
	@JoinColumn(name = "user_id", nullable = false)
	private User user;

	@ManyToOne(fetch = FetchType.LAZY)
	@JoinColumn(name = "wannabe_id", nullable = false)
	private Wannabe wannabe;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false)
	private AnalysisStatus status = AnalysisStatus.QUEUED;

	@Column(nullable = false)
	private int progressPct = 0;

	@Column(nullable = false)
	private int retryCount = 0;

	private String errorMessage;

	@Column(nullable = false)
	private String fileName;

	@Column(nullable = false)
	private String analysisName;

	@Column(nullable = false)
	private String s3Bucket;

	@Column(nullable = false)
	private String s3Key;

	@Column(nullable = false)
	private String contentType;

	// FE ONNX 추론 결과 (서브 시작 시점 + 선택한 사람 좌표)
	// AI 서버에 분석 요청 시 그대로 전달
	@JdbcTypeCode(SqlTypes.JSON)
	@Column(columnDefinition = "jsonb")
	private JsonNode playerInfo;

	@Column(nullable = false)
	private LocalDateTime recordedAt;

	// AI total 콜백 수신 여부
	// — sub가 모두 완료됐더라도 total 콜백이 오지 않으면 완료 처리하지 않음
	@Column(nullable = false)
	private boolean aiCallbackReceived = false;

	// AI가 감지한 총 클립 수
	// — 첫 번째 sub complete 콜백에서 수신하여 저장
	// — 진행률 계산 및 tryCompleteTotalAnalysis의 allDone 조건에 사용
	// — 0이면 아직 수신 전
	@Column(nullable = false)
	private int totalClipCount = 0;

	@Builder
	public TotalAnalyses(User user, Wannabe wannabe,
		String fileName, String analysisName, LocalDateTime recordedAt,
		String s3Bucket, String s3Key, String contentType) {
		this.user = user;
		this.wannabe = wannabe;
		this.status = AnalysisStatus.QUEUED;
		this.progressPct = 0;
		this.retryCount = 0;
		this.fileName = fileName;
		this.analysisName = analysisName;
		this.s3Bucket = s3Bucket;
		this.s3Key = s3Key;
		this.contentType = contentType;
		this.recordedAt = recordedAt;
	}

	public void startUpload() {
		this.status = AnalysisStatus.UPLOADING;
	}

	public void completeUpload() {
		this.status = AnalysisStatus.UPLOADED;
		// FE multipart/complete 완료 시점 → 진행률 50%
		this.progressPct = 50;
	}

	public void startProcessing() {
		this.status = AnalysisStatus.PROCESSING;
	}

	public void updateProgress(int progressPct) {
		this.progressPct = progressPct;
	}

	public void succeed() {
		this.status = AnalysisStatus.SUCCEEDED;
		this.progressPct = 100;
	}

	public void fail(String errorMessage) {
		this.status = AnalysisStatus.FAILED;
		this.errorMessage = errorMessage;
		this.retryCount++;
	}

	public void cancel() {
		this.status = AnalysisStatus.CANCELLED;
	}

	public void updateS3Key(String s3Key) {
		this.s3Key = s3Key;
	}

	public void updatePlayerInfo(JsonNode playerInfo) {
		this.playerInfo = playerInfo;
	}

	// AI total 콜백 수신 표시
	public void markAiCallbackReceived() {
		this.aiCallbackReceived = true;
	}

	// 총 클립 수 저장 — 첫 번째 sub complete 콜백에서 호출
	public void updateTotalClipCount(int totalClipCount) {
		this.totalClipCount = totalClipCount;
	}
}
