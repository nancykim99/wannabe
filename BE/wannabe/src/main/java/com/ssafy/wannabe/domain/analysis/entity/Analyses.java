package com.ssafy.wannabe.domain.analysis.entity;

import com.ssafy.wannabe.common.BaseEntity;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.video.entity.Video;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.annotations.SQLRestriction;
import org.hibernate.type.SqlTypes;

import java.util.UUID;

@Entity
@Table(name = "analyses")
@SQLRestriction("deleted_at IS NULL")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Analyses extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    @Column(columnDefinition = "uuid", updatable = false)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", nullable = false)
    private User user;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "wannabe_id")
    private Wannabe wannabe;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "video_id", nullable = false)
    private Video video;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private AnalysisStatus status = AnalysisStatus.QUEUED;

    private Integer progressPct;

    @Column(nullable = false)
    private int retryCount = 0;

    private String errorMessage;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private String resultJson;

    @Builder
    public Analyses(User user, Wannabe wannabe, Video video) {
        this.user = user;
        this.wannabe = wannabe;
        this.video = video;
        this.status = AnalysisStatus.QUEUED;
        this.retryCount = 0;
    }

    public void updateProgress(AnalysisStatus status, Integer progressPct) {
        this.status = status;
        this.progressPct = progressPct;
    }

    public void succeed(String resultJson) {
        this.status = AnalysisStatus.SUCCEEDED;
        this.progressPct = 100;
        this.resultJson = resultJson;
    }

    public void fail(String errorMessage) {
        this.status = AnalysisStatus.FAILED;
        this.errorMessage = errorMessage;
        this.retryCount++;
    }
}
