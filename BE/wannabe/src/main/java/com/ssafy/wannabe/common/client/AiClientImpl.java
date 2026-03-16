package com.ssafy.wannabe.common.client;

import com.ssafy.wannabe.common.client.dto.AiSubStartRequest;
import com.ssafy.wannabe.common.client.dto.AiTotalStartRequest;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

import java.util.UUID;

/**
 * AI 서버 동기 HTTP 클라이언트 (RestTemplate 구현체).
 *
 * <p>AI 는 요청을 받으면 즉시 202 Accepted 를 반환한다.
 * 202 외의 응답 코드가 오거나 타임아웃이 발생하면 AI_SERVER_ERROR 로 변환한다.</p>
 *
 * <p>추후 RabbitMQ 비동기 방식으로 전환 시 이 구현체만 교체하면 된다.</p>
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class AiClientImpl implements AiClient {

    private final RestTemplate restTemplate;

    @Value("${ai.base-url}")
    private String aiBaseUrl;

    // ── 전체 분석 시작 ────────────────────────────────────────────────────────

    @Override
    public void startTotalAnalysis(AiTotalStartRequest request) {
        String url = aiBaseUrl + "/analyses/total/start";
        log.info("[AiClient] 전체 분석 시작 요청 → {} | totalAnalysisId={}", url, request.totalAnalysisId());

        try {
            ResponseEntity<Void> response = restTemplate.postForEntity(url, request, Void.class);
            validateAiResponse(response.getStatusCode(), "전체 분석 시작", request.totalAnalysisId().toString());
        } catch (BusinessException e) {
            throw e;
        } catch (Exception e) {
            log.error("[AiClient] 전체 분석 시작 호출 실패 totalAnalysisId={}: {}", request.totalAnalysisId(), e.getMessage());
            throw new BusinessException(ErrorCode.AI_SERVER_ERROR);
        }
    }

    // ── 클립 분석 시작 ────────────────────────────────────────────────────────

    @Override
    public void startSubAnalysis(UUID subAnalysisId, AiSubStartRequest request) {
        String url = aiBaseUrl + "/analyses/sub/" + subAnalysisId + "/start";
        log.info("[AiClient] 클립 분석 시작 요청 → {} | subAnalysisId={}", url, subAnalysisId);

        try {
            ResponseEntity<Void> response = restTemplate.postForEntity(url, request, Void.class);
            validateAiResponse(response.getStatusCode(), "클립 분석 시작", subAnalysisId.toString());
        } catch (BusinessException e) {
            throw e;
        } catch (Exception e) {
            log.error("[AiClient] 클립 분석 시작 호출 실패 subAnalysisId={}: {}", subAnalysisId, e.getMessage());
            throw new BusinessException(ErrorCode.AI_SERVER_ERROR);
        }
    }

    // ── 공통 응답 검증 ────────────────────────────────────────────────────────

    private void validateAiResponse(HttpStatusCode statusCode, String action, String id) {
        if (!statusCode.isSameCodeAs(HttpStatus.ACCEPTED)) {
            log.error("[AiClient] {} 실패 id={} | 예상: 202, 실제: {}", action, id, statusCode);
            throw new BusinessException(ErrorCode.AI_SERVER_ERROR);
        }
        log.info("[AiClient] {} 성공 id={} | 응답: 202", action, id);
    }
}