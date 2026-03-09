package com.ssafy.wannabe.domain.analysis.entity.enums;

public enum AnalysisStatus {
    QUEUED,      // 대기 중
    PROCESSING,  // 분석 중
    SUCCEEDED,   // 성공
    FAILED,      // 실패
    CANCELLED    // 취소
}
