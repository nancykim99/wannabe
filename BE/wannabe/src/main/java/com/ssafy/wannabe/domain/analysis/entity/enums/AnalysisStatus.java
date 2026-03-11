package com.ssafy.wannabe.domain.analysis.entity.enums;

public enum AnalysisStatus {
    QUEUED,      // Presigned URL 발급 완료, 업로드 대기
    UPLOADING,   // MinIO 업로드 진행 중
    UPLOADED,    // 업로드 완료 확인
    PROCESSING,  // AI 분석 진행 중
    SUCCEEDED,   // 분석 완료
    FAILED,      // 업로드 또는 분석 실패
    CANCELLED    // 작업 취소
}
