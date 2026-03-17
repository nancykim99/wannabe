package com.ssafy.wannabe.domain.video.entity;

import java.util.UUID;

import org.hibernate.annotations.SQLRestriction;

import com.ssafy.wannabe.common.BaseEntity;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.video.entity.enums.VideoKind;
import com.ssafy.wannabe.domain.video.entity.enums.VideoStatus;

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
@Table(name = "videos")
@SQLRestriction("deleted_at IS NULL")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Video extends BaseEntity {

	@Id
	@GeneratedValue(strategy = GenerationType.UUID)
	@Column(columnDefinition = "uuid", updatable = false)
	private UUID id;

	@ManyToOne(fetch = FetchType.LAZY)
	@JoinColumn(name = "user_id")
	private User user;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false)
	private VideoKind kind;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false)
	private VideoStatus status = VideoStatus.READY;

	@Column(nullable = false)
	private String fileName;

	@Column(nullable = false)
	private String s3Bucket;

	@Column(nullable = false)
	private String s3Key;

	@Column(nullable = false)
	private String contentType;

	private Long sizeBytes;

	private Integer durationSec;

	@Builder
	public Video(User user, VideoKind kind, String fileName,
		String s3Bucket, String s3Key, String contentType,
		Long sizeBytes, Integer durationSec) {
		this.user = user;
		this.kind = kind;
		this.status = VideoStatus.READY;
		this.fileName = fileName;
		this.s3Bucket = s3Bucket;
		this.s3Key = s3Key;
		this.contentType = contentType;
		this.sizeBytes = sizeBytes;
		this.durationSec = durationSec;
	}

	public void updateStatus(VideoStatus status) {
		this.status = status;
	}

	public void updateS3Key(String s3Key) {
		this.s3Key = s3Key;
	}
}
