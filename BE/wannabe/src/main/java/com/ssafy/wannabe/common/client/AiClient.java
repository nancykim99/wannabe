package com.ssafy.wannabe.common.client;

import com.ssafy.wannabe.common.client.dto.AiSubStartRequest;
import com.ssafy.wannabe.common.client.dto.AiTotalStartRequest;

import java.util.UUID;

/**
 * BE → AI 서버 HTTP 클라이언트 인터페이스.
 *
 * <p>현재는 동기 RestTemplate 구현체를 사용하며, 추후 RabbitMQ 비동기로 교체할 경우
 * 이 인터페이스만 다른 구현체로 바꾸면 됩니다.</p>
 */
public interface AiClient {

    /**
     * ⑧ POST {AI_HOST}/analyses/total/start — 전체 분석 시작 요청.
     *
     * <p>AI 는 요청 접수 즉시 202 를 반환하고, 분석 완료 후 콜백으로 결과를 전달한다.</p>
     *
     * @param request AI 전달 body
     * @throws com.ssafy.wannabe.common.exception.BusinessException AI_SERVER_ERROR — AI 서버가 202 외 응답 또는 타임아웃
     */
    void startTotalAnalysis(AiTotalStartRequest request);

    /**
     * ⑨ POST {AI_HOST}/analyses/sub/{sub_analysis_id}/start — 클립 분석 시작 요청.
     *
     * <p>AI 는 요청 접수 즉시 202 를 반환하고, 분석 완료 후 콜백으로 결과를 전달한다.</p>
     *
     * @param subAnalysisId path variable (sub_analyses.id)
     * @param request       AI 전달 body
     * @throws com.ssafy.wannabe.common.exception.BusinessException AI_SERVER_ERROR — AI 서버가 202 외 응답 또는 타임아웃
     */
    void startSubAnalysis(UUID subAnalysisId, AiSubStartRequest request);
}
